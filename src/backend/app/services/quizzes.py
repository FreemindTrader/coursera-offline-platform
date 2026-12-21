"""Offline quiz parsing, normalization, importing and grading.

dl_coursera writes a quiz as a single HTML page containing ``div.quiz-question`` blocks
with ``div.quiz-prompt`` and optional ``ul.quiz-options`` radio/checkbox inputs. The
downloaded HTML itself never contains official answer keys or feedback. When the
downloader legitimately captures official post-submission feedback from Coursera, it is
stored in a ``.quiz-feedback.json`` sidecar next to that HTML and imported into separate
feedback snapshot tables here. Verified keys are used only where Coursera exposed them;
rejected selections are never treated as proof that another option is correct, and
questions without verified keys stay explicitly ``unknown``. Locally authored answer
metadata still runs through the deterministic local grader and is labelled local, never
official Coursera grading.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote

from bs4 import BeautifulSoup
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import (
    Quiz,
    QuizFeedbackQuestion,
    QuizFeedbackSnapshot,
    QuizOption,
    QuizQuestion,
)
from ..security import UnsafePath, resolve_within

QUIZ_TITLE = 'Offline quiz'
FORMAT_VERSION = 'quiz-v1'
SOURCE_FORMAT = 'dl_coursera-html-v1'
FEEDBACK_SCHEMA_VERSION = 'quiz-feedback-v1'
FEEDBACK_SIDECAR_SUFFIX = '.quiz-feedback.json'
FEEDBACK_SOURCE = 'coursera_attempt_review'
COURSE_PLACEHOLDER = '__COURSE__'
UNGRADED_WARNING = (
    'Official answer key, grading metadata and feedback are not present in downloaded '
    'Coursera quiz files; this quiz runs as ungraded practice.'
)
PARTIAL_OFFICIAL_WARNING = (
    'Official Coursera post-submission feedback is imported, but verified correct answers '
    'are available for only %d of %d questions; the remaining answers are explicitly '
    'unknown and are not invented.'
)
FEEDBACK_UNAVAILABLE_WARNING = (
    'Official Coursera post-submission feedback is not available for this quiz '
    '(status: %s); this quiz runs as ungraded practice and no answers are invented.'
)


class AnswerValidationError(ValueError):
    """Submitted answers do not match the quiz schema."""


@dataclass
class ParsedOption:
    key: str
    text_html: str
    input_type: str = ''


@dataclass
class ParsedQuestion:
    key: str
    source_id: str
    position: int
    question_type: str
    prompt_html: str
    options: list[ParsedOption] = field(default_factory=list)


@dataclass
class ParsedQuiz:
    title: str
    description_html: str
    questions: list[ParsedQuestion]
    warnings: list[str] = field(default_factory=list)


def _asset_url(relative: str) -> str:
    return '/api/library/courses/%s/asset/%s' % (
        COURSE_PLACEHOLDER,
        quote(relative.replace('\\', '/'), safe='/'),
    )


def _relative_to(course_dir: Path, target: Path) -> str | None:
    try:
        resolved = resolve_within(course_dir, target)
    except UnsafePath:
        return None
    if not resolved.is_file():
        return None
    return resolved.relative_to(course_dir.resolve()).as_posix()


def sanitize_fragment(raw: str, course_dir: Path, html_path: Path) -> str:
    """Sanitize a quiz HTML fragment and rewrite local assets to the asset endpoint.

    The course id is intentionally stored as a placeholder; API responses substitute the
    current database course id so imports remain independent of database identity.
    """
    if not raw or not raw.strip():
        return ''
    soup = BeautifulSoup('<div id="__quiz_root__">%s</div>' % raw, 'lxml')
    root = soup.find(id='__quiz_root__')
    if root is None:
        return ''

    for tag in root.find_all(
        ['script', 'style', 'iframe', 'object', 'embed', 'form', 'base', 'noscript',
         'input', 'textarea', 'button', 'select', 'option']
    ):
        tag.decompose()

    for tag in root.find_all(True):
        for attribute in list(tag.attrs):
            if attribute.lower().startswith('on'):
                del tag.attrs[attribute]
        for attribute in ('srcset', 'action', 'formaction', 'srcdoc'):
            tag.attrs.pop(attribute, None)

    for tag in root.find_all(['img', 'source', 'video', 'audio', 'track']):
        source = tag.get('src')
        if not source:
            continue
        if source.startswith('data:'):
            continue
        if re.match(r'^[a-z]+://', source, re.IGNORECASE) or source.startswith('//'):
            del tag['src']
            tag['data-remote'] = 'blocked'
            continue
        if source.startswith('/') or source.startswith('#'):
            del tag['src']
            continue
        target = (html_path.parent / source.split('#', 1)[0]).resolve()
        relative = _relative_to(course_dir, target)
        if relative:
            tag['src'] = _asset_url(relative)
        else:
            del tag['src']

    for tag in root.find_all('a'):
        href = tag.get('href') or ''
        if not href or href.startswith('#'):
            continue
        if href.startswith(('mailto:', 'tel:')):
            continue
        if re.match(r'^[a-z]+://', href, re.IGNORECASE) or href.startswith('//'):
            tag['target'] = '_blank'
            tag['rel'] = 'noreferrer noopener'
            continue
        target = (html_path.parent / href.split('#', 1)[0]).resolve()
        relative = _relative_to(course_dir, target)
        if relative:
            tag['href'] = _asset_url(relative)
        else:
            del tag['href']

    return ''.join(str(child) for child in root.contents).strip()


def detect_quiz(raw: str) -> bool:
    """True when the downloaded HTML looks like a dl_coursera quiz page."""
    if not raw:
        return False
    return BeautifulSoup(raw, 'lxml').select_one('div.quiz-question') is not None


def _clean_title(value: str) -> str:
    return re.sub(r'\s+', ' ', value or '').strip()


def _parse_options(question_el, course_dir: Path, html_path: Path) -> list[ParsedOption]:
    options: list[ParsedOption] = []
    for ul in question_el.find_all('ul', class_='quiz-options'):
        items = ul.find_all('li', recursive=False) or ul.find_all('li')
        for index, item in enumerate(items, start=1):
            input_el = item.find('input')
            input_type = str(input_el.get('type') or '').lower() if input_el else ''
            text_el = item.find('div', class_='quiz-option-text')
            if text_el is not None:
                raw_text = text_el.decode_contents()
            else:
                if input_el is not None:
                    input_el.extract()
                raw_text = item.decode_contents()
            options.append(
                ParsedOption(
                    key='opt-%d' % index,
                    text_html=sanitize_fragment(raw_text, course_dir, html_path),
                    input_type=input_type,
                )
            )
    return options


def parse_quiz_html(
    raw: str,
    *,
    course_dir: Path,
    html_path: Path,
    fallback_title: str = '',
) -> ParsedQuiz:
    """Parse a downloaded quiz page into a normalized representation."""
    soup = BeautifulSoup(raw, 'lxml')
    title_el = soup.find('title')
    title = _clean_title(title_el.get_text() if title_el else '') or _clean_title(fallback_title) or QUIZ_TITLE

    description_html = ''
    overview = soup.select_one('div.quiz-instructions')
    if overview is not None:
        description_html = sanitize_fragment(overview.decode_contents(), course_dir, html_path)

    questions: list[ParsedQuestion] = []
    warnings: list[str] = []
    seen_keys: set[str] = set()
    for position, question_el in enumerate(soup.select('div.quiz-question'), start=1):
        options = _parse_options(question_el, course_dir, html_path)
        prompt_el = question_el.find('div', class_='quiz-prompt')
        if prompt_el is not None:
            raw_prompt = prompt_el.decode_contents()
        else:
            clone = BeautifulSoup(str(question_el), 'lxml')
            for ul in clone.find_all('ul', class_='quiz-options'):
                ul.decompose()
            holder = clone.find('div', class_='quiz-question')
            raw_prompt = holder.decode_contents() if holder is not None else ''
        prompt_html = sanitize_fragment(raw_prompt, course_dir, html_path)
        if not prompt_html:
            warnings.append('Question %d has no prompt text and was skipped.' % position)
            continue

        first_input = question_el.find('input')
        source_name = str(first_input.get('name') or '') if first_input is not None else ''
        input_types = {option.input_type for option in options}
        if options:
            if 'checkbox' in input_types:
                question_type = 'multiple_choice'
            elif 'radio' in input_types:
                question_type = 'single_choice'
            else:
                question_type = 'unknown'
                warnings.append(
                    'Question %d uses an unsupported choice input type and cannot be selected.'
                    % position
                )
        else:
            question_type = 'text'

        base_key = source_name or ('q-%d' % position)
        key = base_key
        suffix = 2
        while key in seen_keys:
            key = '%s-%d' % (base_key, suffix)
            suffix += 1
        seen_keys.add(key)
        questions.append(
            ParsedQuestion(
                key=key,
                source_id=source_name,
                position=len(questions) + 1,
                question_type=question_type,
                prompt_html=prompt_html,
                options=options,
            )
        )

    if not questions:
        warnings.append('No usable questions were found in the quiz page.')
    return ParsedQuiz(
        title=title,
        description_html=description_html,
        questions=questions,
        warnings=warnings,
    )


def import_quiz_for_lesson(
    session: Session,
    lesson_id: int,
    raw_html_path: Path,
    course_dir: Path,
    fallback_title: str = '',
) -> Quiz | None:
    """Parse a downloaded quiz page and create/update the lesson's normalized quiz.

    Idempotent: the quiz row is upserted by lesson, so rescans preserve the quiz id and
    existing attempts. Questions are rebuilt only when the source HTML content changes.
    """
    try:
        raw = raw_html_path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    if not detect_quiz(raw):
        return None
    parsed = parse_quiz_html(
        raw,
        course_dir=course_dir,
        html_path=raw_html_path,
        fallback_title=fallback_title,
    )
    source_hash = hashlib.sha256(raw.encode('utf-8')).hexdigest()
    warnings = list(parsed.warnings)

    quiz = session.scalar(select(Quiz).where(Quiz.lesson_id == lesson_id))
    if quiz is None:
        quiz = Quiz(lesson_id=lesson_id)
        session.add(quiz)
        session.flush()

    quiz.title = parsed.title
    quiz.description_html = parsed.description_html
    quiz.source_path = str(raw_html_path)
    quiz.source_format = SOURCE_FORMAT
    quiz.format_version = FORMAT_VERSION
    quiz.grading_available = False
    quiz.grading_mode = 'ungraded'

    unchanged = (
        quiz.source_hash == source_hash
        and session.scalar(
            select(QuizQuestion.id).where(QuizQuestion.quiz_id == quiz.id).limit(1)
        )
        is not None
    )
    if not unchanged:
        quiz.source_hash = source_hash
        session.execute(delete(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id))
        session.flush()
        for question_data in parsed.questions:
            question = QuizQuestion(
                quiz_id=quiz.id,
                question_key=question_data.key,
                source_id=question_data.source_id,
                position=question_data.position,
                question_type=question_data.question_type,
                prompt_html=question_data.prompt_html,
                points=1.0,
            )
            session.add(question)
            session.flush()
            for option_data in question_data.options:
                session.add(
                    QuizOption(
                        question_id=question.id,
                        option_key=option_data.key,
                        position=int(option_data.key.split('-')[-1]),
                        text_html=option_data.text_html,
                    )
                )
    session.flush()
    # Rebuilt questions must be reloaded before feedback matching; otherwise the
    # session can still hand back deleted QuizQuestion instances from the old HTML.
    session.expire(quiz, ['questions'])

    feedback_path = feedback_path_for_html(raw_html_path)
    snapshot = None
    if feedback_path.is_file():
        snapshot = import_feedback_for_quiz(
            session,
            quiz,
            feedback_path,
            Path(course_dir),
            Path(raw_html_path),
        )
    if snapshot is None:
        deactivate_feedback(session, quiz)
        warnings.append(UNGRADED_WARNING)
    elif snapshot.feedback_status == 'graded':
        verified = int(snapshot.verified_question_count or 0)
        total = len(quiz.questions)
        if total == 0 or verified < total:
            warnings.append(PARTIAL_OFFICIAL_WARNING % (verified, total))
    else:
        warnings.append(FEEDBACK_UNAVAILABLE_WARNING % snapshot.feedback_status)
    quiz.warnings_json = json.dumps(warnings, ensure_ascii=False)
    session.flush()
    session.expire(quiz, ['feedback_snapshots'])
    info = quiz_grading_info(quiz)
    quiz.grading_available = bool(info['grading_available'])
    quiz.grading_mode = info['grading_mode']
    quiz.updated_at = dt.datetime.now(dt.timezone.utc)
    return quiz


def feedback_path_for_html(html_path: Path) -> Path:
    """Sidecar path written by dl_coursera next to a quiz HTML resource."""
    return html_path.with_suffix(FEEDBACK_SIDECAR_SUFFIX)


def current_feedback_snapshot(quiz: Quiz) -> QuizFeedbackSnapshot | None:
    snapshots = [
        snapshot for snapshot in (quiz.feedback_snapshots or []) if snapshot.is_current
    ]
    if not snapshots:
        return None
    return max(snapshots, key=lambda snapshot: snapshot.id or 0)


def feedback_question_map(quiz: Quiz) -> dict[str, QuizFeedbackQuestion]:
    snapshot = current_feedback_snapshot(quiz)
    if snapshot is None:
        return {}
    return {
        question.question_key: question
        for question in snapshot.questions
        if question.question_key
    }


def _plain_text(value: str) -> str:
    return re.sub(r'\s+', ' ', BeautifulSoup(value or '', 'html.parser').get_text(' ')).strip()


def _snapshot_key(document: dict[str, Any], source_hash: str) -> str:
    feedback_id = str(document.get('feedback_id') or '')
    if feedback_id:
        return ('feedback:%s' % feedback_id)[:160]
    submission_id = str(document.get('submission_id') or '')
    if submission_id:
        return ('submission:%s' % submission_id)[:160]
    status = str(document.get('feedback_status') or '')
    if status and status != 'graded':
        return ('status:%s' % status)[:160]
    canonical = {key: value for key, value in document.items() if key != 'fetched_at'}
    digest = hashlib.sha256(
        json.dumps(canonical, ensure_ascii=False, sort_keys=True).encode('utf-8')
    ).hexdigest()
    return ('doc:%s' % digest)[:160]


def _match_sidecar_question(
    sidecar_question: dict[str, Any],
    ordinal: int,
    questions: list[QuizQuestion],
    by_source: dict[str, QuizQuestion],
    used: set[int],
) -> tuple[QuizQuestion | None, bool]:
    """Match a feedback part to its normalized question by id, then by order.

    The boolean reports whether the local question type is compatible with the feedback
    kind; incompatible matches keep verified answers disabled rather than guessing.
    """
    part_id = str(sidecar_question.get('part_id') or '')
    kind = str(sidecar_question.get('kind') or 'unknown')
    candidate = by_source.get(part_id) if part_id else None
    if candidate is not None and candidate.id not in used:
        compatible = _kind_matches(candidate.question_type, kind)
        return candidate, compatible
    # Real AssignmentFeedback partIds wrap the response id, for example
    # ``autoGradableElementId~<element>@4!~SUBMITTER_VIEW_EVALUATION!~<response>``,
    # while quiz HTML names inputs ``autoGradableResponseId~<response>``. Match on
    # that trailing response id only when exactly one unused question carries it.
    if '!~' in part_id:
        response_id = part_id.rsplit('!~', 1)[-1]
        if response_id:
            token_matches = [
                question
                for question in questions
                if question.id not in used
                and _source_response_id(question.source_id or '') == response_id
            ]
            if len(token_matches) == 1:
                candidate = token_matches[0]
                return candidate, _kind_matches(candidate.question_type, kind)
    # Position fallback: part_position is the raw feedback part index (a leading
    # TextBlock may be skipped, so parts can start at 1) while local question
    # positions are 1-based. This keeps ordinal matching aligned when the quiz
    # page contains an extra non-graded question such as an Overview block.
    try:
        local_position = int(sidecar_question.get('part_position')) + 1
    except (TypeError, ValueError):
        local_position = 0
    if local_position > 0:
        for candidate in questions:
            if candidate.id not in used and int(candidate.position or 0) == local_position:
                return candidate, _kind_matches(candidate.question_type, kind)
    # Fallback for text/reflect questions whose HTML input carries no source name.
    index = ordinal - 1
    if 0 <= index < len(questions):
        candidate = questions[index]
        if candidate.id not in used:
            return candidate, _kind_matches(candidate.question_type, kind)
    return None, False


def _source_response_id(source_id: str) -> str:
    return source_id.rsplit('~', 1)[-1] if source_id else ''


def _kind_matches(question_type: str, kind: str) -> bool:
    if question_type in {'single_choice', 'multiple_choice'}:
        return question_type == kind
    if question_type == 'text':
        return kind == 'text'
    if question_type == 'unknown':
        return True
    return False


def _import_feedback_questions(
    session: Session,
    snapshot: QuizFeedbackSnapshot,
    document: dict[str, Any],
    quiz: Quiz,
    course_dir: Path,
    html_path: Path,
) -> None:
    questions = list(quiz.questions)
    by_source = {
        question.source_id: question for question in questions if question.source_id
    }
    used: set[int] = set()
    sidecar_questions = [
        item for item in document.get('questions') or [] if isinstance(item, dict)
    ]
    for ordinal, sidecar_question in enumerate(sidecar_questions, start=1):
        question, compatible = _match_sidecar_question(
            sidecar_question, ordinal, questions, by_source, used
        )
        if question is None:
            continue
        used.add(question.id)
        kind = str(sidecar_question.get('kind') or 'unknown')
        local_options = list(question.options)
        raw_options = [
            option for option in sidecar_question.get('options') or [] if isinstance(option, dict)
        ]
        id_to_key: dict[str, str] = {}
        if raw_options and len(raw_options) == len(local_options):
            options_by_position = {
                int(option.get('position') or 0): option for option in raw_options
            }
            for local_option in local_options:
                sidecar_option = options_by_position.get(local_option.position)
                if sidecar_option is None:
                    id_to_key = {}
                    break
                option_id = str(sidecar_option.get('option_id') or '')
                if not option_id:
                    id_to_key = {}
                    break
                id_to_key[option_id] = local_option.option_key

        answer_status = str(sidecar_question.get('answer_status') or 'unknown')
        correct_option_ids = [
            str(item) for item in sidecar_question.get('correct_option_ids') or []
        ]
        accepted_answers = [
            str(item) for item in sidecar_question.get('accepted_answers') or []
        ]
        correct_options: list[str] = []
        final_accepted: list[str] = []
        if compatible and answer_status == 'verified':
            if kind in {'single_choice', 'multiple_choice'}:
                mapped = [id_to_key.get(option_id) for option_id in correct_option_ids]
                if mapped and all(mapped):
                    correct_options = [
                        option.option_key
                        for option in local_options
                        if option.option_key in mapped
                    ]
                    if correct_options:
                        answer_status = 'verified'
                    else:
                        answer_status = 'unknown'
                else:
                    answer_status = 'unknown'
            elif kind == 'text':
                final_accepted = [answer for answer in accepted_answers if answer.strip()]
                if not final_accepted:
                    answer_status = 'unknown'
            else:
                answer_status = 'unknown'
        else:
            if not compatible:
                answer_status = 'unknown'

        selected_ids = [
            str(item) for item in sidecar_question.get('selected_option_ids') or []
        ]
        selected_keys = [id_to_key[item] for item in selected_ids if item in id_to_key]
        options_payload = []
        for option in raw_options:
            options_payload.append(
                {
                    'position': int(option.get('position') or 0),
                    'option_id': str(option.get('option_id') or ''),
                    'display_text': str(option.get('display_text') or ''),
                    'correct': option.get('correct'),
                    'feedback_html': sanitize_fragment(
                        str(option.get('feedback_html') or ''), course_dir, html_path
                    ),
                }
            )
        feedback_html = sanitize_fragment(
            str(sidecar_question.get('feedback_html') or ''), course_dir, html_path
        )
        session.add(
            QuizFeedbackQuestion(
                snapshot_id=snapshot.id,
                question_key=question.question_key,
                part_id=str(sidecar_question.get('part_id') or ''),
                part_position=int(sidecar_question.get('part_position') or ordinal - 1),
                question_type=str(sidecar_question.get('question_type') or ''),
                kind=kind,
                correctness=str(sidecar_question.get('correctness') or ''),
                score=sidecar_question.get('score'),
                max_score=sidecar_question.get('max_score'),
                answer_status=answer_status,
                correct_options_json=json.dumps(correct_options, ensure_ascii=False),
                accepted_answers_json=json.dumps(final_accepted, ensure_ascii=False),
                selected_option_ids_json=json.dumps(selected_ids, ensure_ascii=False),
                selected_option_keys_json=json.dumps(selected_keys, ensure_ascii=False),
                selected_answer=(
                    str(sidecar_question['selected_answer'])
                    if sidecar_question.get('selected_answer') is not None
                    else None
                ),
                options_json=json.dumps(options_payload, ensure_ascii=False),
                feedback_html=feedback_html,
                feedback_text=_plain_text(feedback_html),
                feedback_source=str(
                    sidecar_question.get('source') or FEEDBACK_SOURCE
                ),
            )
        )


def _feedback_mapping_stale(
    quiz: Quiz,
    document: dict[str, Any],
    snapshot: QuizFeedbackSnapshot,
) -> bool:
    """True when saved feedback-to-question mappings no longer fit the local quiz."""
    existing = sorted(
        (str(mapped.part_id or ''), str(mapped.question_key or ''))
        for mapped in snapshot.questions
    )
    questions = list(quiz.questions)
    by_source = {question.source_id: question for question in questions if question.source_id}
    used: set[int] = set()
    expected: list[tuple[str, str]] = []
    for ordinal, item in enumerate(
        (q for q in document.get('questions') or [] if isinstance(q, dict)), start=1
    ):
        question, _compatible = _match_sidecar_question(item, ordinal, questions, by_source, used)
        if question is None:
            continue
        used.add(question.id)
        expected.append((str(item.get('part_id') or ''), str(question.question_key or '')))
    return sorted(expected) != existing


def import_feedback_for_quiz(
    session: Session,
    quiz: Quiz,
    feedback_path: Path,
    course_dir: Path,
    html_path: Path,
) -> QuizFeedbackSnapshot | None:
    """Import a quiz-feedback sidecar idempotently, preserving historical snapshots."""
    try:
        raw = feedback_path.read_bytes()
        document = json.loads(raw.decode('utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(document, dict) or document.get('schema_version') != FEEDBACK_SCHEMA_VERSION:
        return None
    if not isinstance(document.get('questions'), list):
        return None
    source_hash = hashlib.sha256(raw).hexdigest()
    snapshot_key = _snapshot_key(document, source_hash)
    snapshot = session.scalar(
        select(QuizFeedbackSnapshot).where(
            QuizFeedbackSnapshot.quiz_id == quiz.id,
            QuizFeedbackSnapshot.snapshot_key == snapshot_key,
        )
    )
    previous_hash = snapshot.source_hash if snapshot is not None else None
    previous_question_count = len(snapshot.questions) if snapshot is not None else 0
    outcome = document.get('outcome') if isinstance(document.get('outcome'), dict) else {}
    fields = {
        'source': str(document.get('source') or FEEDBACK_SOURCE),
        'source_path': str(feedback_path),
        'source_hash': source_hash,
        'feedback_status': str(document.get('feedback_status') or 'unavailable'),
        'feedback_id': str(document.get('feedback_id') or ''),
        'submission_id': str(document.get('submission_id') or ''),
        'attempt_id': str(document.get('attempt_id') or ''),
        'latest_score': outcome.get('latest_score'),
        'highest_score': outcome.get('highest_score'),
        'max_score': outcome.get('max_score'),
        'fetched_at': str(document.get('fetched_at') or ''),
        'document_json': json.dumps(document, ensure_ascii=False),
    }
    if snapshot is None:
        snapshot = QuizFeedbackSnapshot(
            quiz_id=quiz.id, snapshot_key=snapshot_key, **fields
        )
        session.add(snapshot)
        session.flush()
    else:
        for key, value in fields.items():
            setattr(snapshot, key, value)

    sidecar_question_count = len(document.get('questions') or [])
    mapped_questions_stale = (
        _feedback_mapping_stale(quiz, document, snapshot)
        if snapshot is not None and previous_question_count
        else False
    )
    need_rebuild = (
        previous_hash != source_hash
        or previous_question_count == 0
        or previous_question_count != sidecar_question_count
        or mapped_questions_stale
    )
    if need_rebuild:
        session.execute(
            delete(QuizFeedbackQuestion).where(
                QuizFeedbackQuestion.snapshot_id == snapshot.id
            )
        )
        session.flush()
        _import_feedback_questions(
            session, snapshot, document, quiz, Path(course_dir), Path(html_path)
        )
        session.flush()
        session.expire(snapshot, ['questions'])

    for other in session.scalars(
        select(QuizFeedbackSnapshot).where(
            QuizFeedbackSnapshot.quiz_id == quiz.id,
            QuizFeedbackSnapshot.id != snapshot.id,
            QuizFeedbackSnapshot.is_current.is_(True),
        )
    ):
        other.is_current = False
    snapshot.is_current = True
    session.flush()
    session.expire(snapshot, ['questions'])
    snapshot.total_question_count = len(snapshot.questions)
    snapshot.verified_question_count = sum(
        1 for question in snapshot.questions if question.answer_status == 'verified'
    )
    snapshot.updated_at = dt.datetime.now(dt.timezone.utc)
    session.flush()
    session.expire(quiz, ['feedback_snapshots'])
    return snapshot


def deactivate_feedback(session: Session, quiz: Quiz) -> None:
    """No sidecar present: keep history rows but make no feedback snapshot current."""
    active = session.scalars(
        select(QuizFeedbackSnapshot).where(
            QuizFeedbackSnapshot.quiz_id == quiz.id,
            QuizFeedbackSnapshot.is_current.is_(True),
        )
    ).all()
    for snapshot in active:
        snapshot.is_current = False
    if active:
        session.flush()
        session.expire(quiz, ['feedback_snapshots'])


def quiz_grading_info(quiz: Quiz) -> dict[str, Any]:
    """Resolve effective grading mode from official verified keys and local metadata."""
    snapshot = current_feedback_snapshot(quiz)
    feedback_map = {
        item.question_key: item for item in (snapshot.questions if snapshot else [])
    }
    total = len(quiz.questions)
    official_verified = 0
    gradable = 0
    for question in quiz.questions:
        official = feedback_map.get(question.question_key)
        if official is not None and official.answer_status == 'verified' and _kind_matches(
            question.question_type, official.kind
        ):
            official_verified += 1
            gradable += 1
        elif question_has_answer_key(question):
            gradable += 1
    if total and gradable == total:
        if official_verified == total:
            mode = 'coursera-verified'
        else:
            mode = 'local-deterministic'
        available = True
    elif official_verified:
        mode = 'coursera-partial'
        available = False
    else:
        mode = 'ungraded'
        available = False
    if official_verified:
        source = FEEDBACK_SOURCE
    elif mode == 'local-deterministic':
        source = 'local_metadata'
    else:
        source = ''
    return {
        'grading_mode': mode,
        'grading_available': available,
        'grading_source': source,
        'official_verified_questions': official_verified,
        'total_questions': total,
        'snapshot': snapshot,
    }


def _json_list(value: str | None) -> list[str]:
    try:
        parsed = json.loads(value or '[]')
    except (TypeError, ValueError):
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def _official_option_feedback(
    question: QuizQuestion, official: QuizFeedbackQuestion
) -> list[dict[str, Any]]:
    """Map captured Coursera option-level feedback onto local option keys.

    Mapping is positional and only succeeds when the option counts match and every
    position exists in both datasets, mirroring import-time option mapping. Otherwise
    no option feedback is returned rather than attaching it to a guessed option.
    Options without feedback text are omitted.
    """
    try:
        parsed = json.loads(official.options_json or '[]')
    except (TypeError, ValueError):
        return []
    if not isinstance(parsed, list):
        return []
    raw_options = [item for item in parsed if isinstance(item, dict)]
    local_options = list(question.options)
    if not raw_options or len(raw_options) != len(local_options):
        return []
    by_position = {int(item.get('position') or 0): item for item in raw_options}
    mapped: list[dict[str, Any]] = []
    for local in local_options:
        raw = by_position.get(local.position)
        if raw is None:
            return []
        feedback_html = str(raw.get('feedback_html') or '')
        if not feedback_html.strip():
            continue
        mapped.append(
            {
                'option_key': local.option_key,
                'feedback_html': feedback_html,
                'correct': raw.get('correct')
                if isinstance(raw.get('correct'), bool)
                else None,
            }
        )
    return mapped


def question_has_answer_key(question: QuizQuestion) -> bool:
    if question.question_type in {'single_choice', 'multiple_choice'}:
        valid_keys = {option.option_key for option in question.options}
        correct = _json_list(question.correct_options_json)
        return bool(correct) and set(correct).issubset(valid_keys)
    if question.question_type == 'text':
        return bool(_json_list(question.accepted_answers_json))
    return False


def quiz_is_gradeable(quiz: Quiz) -> bool:
    """A quiz is locally gradeable only when every question has valid local metadata."""
    return bool(quiz.questions) and all(question_has_answer_key(q) for q in quiz.questions)


def normalize_answers(
    quiz: Quiz, raw_answers: Any
) -> dict[str, str | list[str]]:
    """Validate and canonicalize saved/submitted answers against the quiz schema."""
    if raw_answers is None:
        return {}
    if not isinstance(raw_answers, dict):
        raise AnswerValidationError('answers must be an object keyed by question key')
    questions = {question.question_key: question for question in quiz.questions}
    normalized: dict[str, str | list[str]] = {}
    for key, value in raw_answers.items():
        question = questions.get(str(key))
        if question is None:
            raise AnswerValidationError('Unknown question key: %s' % key)
        if value is None or value == '' or value == []:
            continue
        if question.question_type == 'single_choice':
            if not isinstance(value, str):
                raise AnswerValidationError('Question %s expects one option key' % key)
            valid = {option.option_key for option in question.options}
            if value not in valid:
                raise AnswerValidationError('Invalid option for question %s' % key)
            normalized[key] = value
        elif question.question_type == 'multiple_choice':
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                raise AnswerValidationError('Question %s expects a list of option keys' % key)
            valid = {option.option_key for option in question.options}
            deduped: list[str] = []
            for item in value:
                if item not in valid:
                    raise AnswerValidationError('Invalid option for question %s' % key)
                if item not in deduped:
                    deduped.append(item)
            if deduped:
                normalized[key] = deduped
        else:
            if not isinstance(value, str):
                raise AnswerValidationError('Question %s expects text' % key)
            text = value[:20000]
            if text.strip():
                normalized[key] = text
    return normalized


def _selected_set(value: str | list[str] | None) -> set[str]:
    if value is None:
        return set()
    if isinstance(value, list):
        return set(value)
    return {value}


def _grade_question(
    question: QuizQuestion,
    answer: Any,
    *,
    correct_keys: list[str] | None = None,
    accepted: list[str] | None = None,
) -> dict[str, Any]:
    points = float(question.points or 1.0)
    correct_keys = (
        list(correct_keys)
        if correct_keys is not None
        else _json_list(question.correct_options_json)
    )
    accepted = (
        list(accepted)
        if accepted is not None
        else _json_list(question.accepted_answers_json)
    )
    earned = 0.0
    is_correct = False
    if question.question_type == 'single_choice':
        selected = _selected_set(answer)
        if len(selected) == 1 and selected == set(correct_keys):
            earned = points
            is_correct = True
    elif question.question_type == 'multiple_choice':
        selected = _selected_set(answer)
        correct_set = set(correct_keys)
        if selected and selected.issubset(correct_set):
            # Local partial-credit rule: each correct selected option earns an equal
            # share; any selected incorrect option earns zero.
            earned = points * (len(selected) / len(correct_set))
            is_correct = selected == correct_set
    elif question.question_type == 'text':
        text = str(answer or '').strip()
        if text:
            folded = text.casefold()
            if any(folded == candidate.strip().casefold() for candidate in accepted):
                earned = points
                is_correct = True
            elif question.numeric_tolerance is not None:
                try:
                    numeric = float(text)
                except ValueError:
                    numeric = None
                if numeric is not None:
                    for candidate in accepted:
                        try:
                            target = float(candidate)
                        except ValueError:
                            continue
                        if abs(numeric - target) <= float(question.numeric_tolerance):
                            earned = points
                            is_correct = True
                            break
    return {
        'earned': round(earned, 4),
        'points': points,
        'correct': is_correct,
        'graded': True,
    }


def grade_attempt(quiz: Quiz, answers: dict[str, str | list[str]]) -> dict[str, Any]:
    """Grade an attempt from official verified keys or local authored metadata.

    Per-question review is graded only where a verified answer exists: official
    ``coursera_attempt_review`` keys take precedence, otherwise complete local metadata
    is used and labelled local. Questions without either stay ``graded=false`` with
    ``answer_status='unknown'``. An overall score is returned only when every question is
    graded; otherwise ``graded=false`` and ``score=None`` are returned honestly.
    """
    snapshot = current_feedback_snapshot(quiz)
    official_map = {
        item.question_key: item for item in (snapshot.questions if snapshot else [])
    }
    max_score = round(
        sum(float(question.points or 1.0) for question in quiz.questions), 4
    )
    review: list[dict[str, Any]] = []
    total = 0.0
    graded_count = 0
    for question in quiz.questions:
        answer = answers.get(question.question_key)
        points = float(question.points or 1.0)
        official = official_map.get(question.question_key)
        official_keys: list[str] = []
        official_accepted: list[str] = []
        official_ok = False
        if (
            official is not None
            and official.answer_status == 'verified'
            and _kind_matches(question.question_type, official.kind)
        ):
            if question.question_type in {'single_choice', 'multiple_choice'}:
                official_keys = _json_list(official.correct_options_json)
                official_ok = bool(official_keys)
            elif question.question_type == 'text':
                official_accepted = _json_list(official.accepted_answers_json)
                official_ok = bool(official_accepted)

        if official_ok:
            result = _grade_question(
                question,
                answer,
                correct_keys=official_keys,
                accepted=official_accepted,
            )
            result.update(
                {
                    'question_key': question.question_key,
                    'position': question.position,
                    'question_type': question.question_type,
                    'answer': answer,
                    'correct_options': official_keys
                    if question.question_type in {'single_choice', 'multiple_choice'}
                    else [],
                    'accepted_answers': official_accepted
                    if question.question_type == 'text'
                    else [],
                    'explanation_html': official.feedback_html,
                    'option_feedback': _official_option_feedback(question, official),
                    'answer_status': 'verified',
                    'answer_source': official.feedback_source or FEEDBACK_SOURCE,
                    'official_correctness': official.correctness,
                    'official_score': official.score,
                    'official_max_score': official.max_score,
                }
            )
            total += float(result['earned'])
            graded_count += 1
            review.append(result)
        elif question_has_answer_key(question):
            result = _grade_question(question, answer)
            result.update(
                {
                    'question_key': question.question_key,
                    'position': question.position,
                    'question_type': question.question_type,
                    'answer': answer,
                    'correct_options': _json_list(question.correct_options_json),
                    'accepted_answers': _json_list(question.accepted_answers_json),
                    'explanation_html': question.explanation_html,
                    'option_feedback': [],
                    'answer_status': 'local',
                    'answer_source': 'local_metadata',
                }
            )
            total += float(result['earned'])
            graded_count += 1
            review.append(result)
        else:
            review.append(
                {
                    'question_key': question.question_key,
                    'position': question.position,
                    'question_type': question.question_type,
                    'answer': answer,
                    'earned': None,
                    'points': points,
                    'correct': None,
                    'graded': False,
                    'correct_options': None,
                    'accepted_answers': None,
                    'explanation_html': '',
                    'option_feedback': [],
                    'answer_status': 'unknown',
                    'answer_source': '',
                }
            )
    if not review or graded_count != len(review):
        return {'graded': False, 'score': None, 'max_score': None, 'review': review}
    return {
        'graded': True,
        'score': round(total, 4),
        'max_score': max_score,
        'review': review,
    }


def load_answers(attempt_answers_json: str) -> dict[str, str | list[str]]:
    try:
        data = json.loads(attempt_answers_json or '{}')
    except (TypeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}

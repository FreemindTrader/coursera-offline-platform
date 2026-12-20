"""Offline quiz parsing, normalization, importing and local grading.

dl_coursera writes a quiz as a single HTML page containing ``div.quiz-question`` blocks
with ``div.quiz-prompt`` and optional ``ul.quiz-options`` radio/checkbox inputs. The
downloaded HTML never contains official answer keys, grading thresholds, feedback or
attempt history — only prompts and options. This service preserves that reality: it
stores the raw file path for traceability, normalizes prompts/options into versioned
tables and marks real downloaded quizzes as ungraded. A deterministic local grader is
implemented for quizzes that carry locally authored answer metadata in the database
(for example in tests or future authoring tools), never labelled as official answers.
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

from ..models import Quiz, QuizOption, QuizQuestion
from ..security import UnsafePath, resolve_within

QUIZ_TITLE = 'Offline quiz'
FORMAT_VERSION = 'quiz-v1'
SOURCE_FORMAT = 'dl_coursera-html-v1'
COURSE_PLACEHOLDER = '__COURSE__'
UNGRADED_WARNING = (
    'Official answer key, grading metadata and feedback are not present in downloaded '
    'Coursera quiz files; this quiz runs as ungraded practice.'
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
    warnings.append(UNGRADED_WARNING)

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
    quiz.warnings_json = json.dumps(warnings, ensure_ascii=False)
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
    quiz.updated_at = dt.datetime.now(dt.timezone.utc)
    return quiz


def _json_list(value: str | None) -> list[str]:
    try:
        parsed = json.loads(value or '[]')
    except (TypeError, ValueError):
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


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


def _grade_question(question: QuizQuestion, answer: Any) -> dict[str, Any]:
    points = float(question.points or 1.0)
    correct_keys = _json_list(question.correct_options_json)
    accepted = _json_list(question.accepted_answers_json)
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
    """Deterministically grade an attempt, or return an ungraded result honestly.

    Returns ``graded``, ``score``, ``max_score`` and per-question ``review``. When any
    question lacks local answer metadata the score is ``None`` and every review entry has
    ``graded: False``; official answer keys are never invented.
    """
    gradeable = quiz_is_gradeable(quiz)
    max_score = round(sum(float(question.points or 1.0) for question in quiz.questions), 4)
    review: list[dict[str, Any]] = []
    total = 0.0
    for question in quiz.questions:
        answer = answers.get(question.question_key)
        if gradeable:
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
                }
            )
            total += float(result['earned'])
            review.append(result)
        else:
            review.append(
                {
                    'question_key': question.question_key,
                    'position': question.position,
                    'question_type': question.question_type,
                    'answer': answer,
                    'earned': None,
                    'points': float(question.points or 1.0),
                    'correct': None,
                    'graded': False,
                }
            )
    if not gradeable:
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

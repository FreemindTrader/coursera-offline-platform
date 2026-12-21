"""Coursera post-submission quiz feedback extraction and incremental enrichment.

Coursera exposes quiz questions before submission through ``QueryState``, but
official correctness, explanations, scores and (for some question types)
verified answer keys are only returned after an attempt has been submitted.
The web client reads them through the GraphQL ``AssignmentFeedback`` query.

This module queries that endpoint with the existing authenticated session,
normalizes only what Coursera actually returned into a ``quiz-feedback-v1``
document and writes it next to the quiz HTML as a ``.quiz-feedback.json``
sidecar. It never submits attempts and never fabricates answers: when Coursera
only reports that a selection was wrong, ``answer_status`` stays ``unknown``.
"""
from __future__ import annotations

import datetime as dt
import html as html_lib
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Callable, Iterable

SCHEMA_VERSION = 'quiz-feedback-v1'
SOURCE = 'coursera_attempt_review'
SIDECAR_SUFFIX = '.quiz-feedback.json'
REPORT_NAME = 'quiz-feedback-enrichment.json'

# AssignmentFeedback is the query used by Coursera's own review page. It is kept
# to the fragments needed for extraction; introspection is disabled server-side.
GRAPHQL_ASSIGNMENT_FEEDBACK = r'''
fragment OverallOutcome on Submission_OverallOutcome {
  latestScore
  highestScore
  maxScore
  __typename
}

fragment SubmissionCmlContent on CmlContent {
  cmlValue
  dtdId
  htmlWithMetadata {
    html
    metadata {
      hasAssetBlock
      hasCodeBlock
      hasMath
      isPlainText
      __typename
    }
    __typename
  }
  __typename
}

fragment SubmissionHtmlContent on Submission_HtmlContent {
  value
  __typename
}

fragment Option on Submission_MultipleChoiceOption {
  display {
    ...SubmissionCmlContent
    ...SubmissionHtmlContent
    __typename
  }
  optionId: id
  __typename
}

fragment GradedOption on Submission_GradedOption {
  correctlyAnswered
  display {
    ...SubmissionCmlContent
    ...SubmissionHtmlContent
    __typename
  }
  optionId: id
  feedback {
    ...SubmissionCmlContent
    ...SubmissionHtmlContent
    __typename
  }
  __typename
}

fragment QuestionOutcome on Submission_QuestionOutcome {
  score
  maxScore
  __typename
}

fragment AutoGradedFeedback on Submission_AutoGradedFeedback {
  correctness
  feedback {
    ...SubmissionCmlContent
    ...SubmissionHtmlContent
    __typename
  }
  autoGradedFeedbackOutcome: outcome {
    ...QuestionOutcome
    __typename
  }
  __typename
}

fragment ManuallyGradedFeedback on Submission_ManuallyGradedFeedback {
  manuallyGradedFeedbackOutcome: outcome {
    ...QuestionOutcome
    __typename
  }
  graderType
  __typename
}

fragment GradedCheckboxQuestion on Submission_GradedCheckboxQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    options {
      ...GradedOption
      __typename
    }
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  checkboxResponse: response {
    chosen
    __typename
  }
  __typename
}

fragment GradedCheckboxReflectQuestion on Submission_GradedCheckboxReflectQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    options {
      ...GradedOption
      __typename
    }
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  checkboxReflectResponse: response {
    chosen
    __typename
  }
  __typename
}

fragment GradedCodeExpressionQuestion on Submission_GradedCodeExpressionQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    codeLanguage
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    replEvaluatorId
    starterCode {
      code
      __typename
    }
    __typename
  }
  codeExpressionResponse: response {
    answer {
      code
      __typename
    }
    __typename
  }
  __typename
}

fragment GradedMathQuestion on Submission_GradedMathQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    correctAnswer {
      id
      __typename
    }
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  mathResponse: response {
    answer
    __typename
  }
  __typename
}

fragment GradedMultipleChoiceQuestion on Submission_GradedMultipleChoiceQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    options {
      ...Option
      __typename
    }
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  multipleChoiceResponse: response {
    chosen
    __typename
  }
  __typename
}

fragment GradedMultipleChoiceReflectQuestion on Submission_GradedMultipleChoiceReflectQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    options {
      ...Option
      __typename
    }
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  multipleChoiceReflectResponse: response {
    chosen
    __typename
  }
  __typename
}

fragment GradedMultipleChoiceFillableBlank on Submission_GradedMultipleChoiceFillableBlank {
  fillableBlankId: id
  isCorrect
  answerOptions {
    ...Option
    __typename
  }
  feedback {
    ...SubmissionCmlContent
    ...SubmissionHtmlContent
    __typename
  }
  __typename
}

fragment GradedMultipleFillableBlanksQuestion on Submission_GradedMultipleFillableBlanksQuestion {
  partId: id
  questionSchema {
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    fillableBlanks {
      ...GradedMultipleChoiceFillableBlank
      __typename
    }
    __typename
  }
  multipleFillableBlanksResponse: response {
    responses {
      ... on Submission_MultipleChoiceFillableBlankResponse {
        responseId: id
        optionId
        __typename
      }
      __typename
    }
    __typename
  }
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  __typename
}

fragment GradedNumericQuestion on Submission_GradedNumericQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  numericResponse: response {
    answer
    __typename
  }
  __typename
}

fragment GradedPlainTextQuestion on Submission_GradedPlainTextQuestion {
  feedback {
    ...ManuallyGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  plainTextResponse: response {
    plainText
    __typename
  }
  __typename
}

fragment GradedRegexQuestion on Submission_GradedRegexQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  regexResponse: response {
    answer
    __typename
  }
  __typename
}

fragment GradedRichTextQuestion on Submission_GradedRichTextQuestion {
  feedback {
    ...ManuallyGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    plagiarismCheckStatus
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  richTextResponse: response {
    richText {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  __typename
}

fragment GradedTextExactMatchQuestion on Submission_GradedTextExactMatchQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    correctAnswers {
      answer
      id
      __typename
    }
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  textExactMatchResponse: response {
    answer
    __typename
  }
  __typename
}

fragment GradedTextReflectQuestion on Submission_GradedTextReflectQuestion {
  feedback {
    ...AutoGradedFeedback
    __typename
  }
  partId: id
  questionSchema {
    prompt {
      ...SubmissionCmlContent
      ...SubmissionHtmlContent
      __typename
    }
    __typename
  }
  textReflectResponse: response {
    answer
    __typename
  }
  __typename
}

fragment FeedbackPart on Submission_FeedbackPart {
  ...GradedCheckboxQuestion
  ...GradedCheckboxReflectQuestion
  ...GradedCodeExpressionQuestion
  ...GradedMathQuestion
  ...GradedMultipleChoiceQuestion
  ...GradedMultipleChoiceReflectQuestion
  ...GradedMultipleFillableBlanksQuestion
  ...GradedNumericQuestion
  ...GradedPlainTextQuestion
  ...GradedRegexQuestion
  ...GradedRichTextQuestion
  ...GradedTextExactMatchQuestion
  ...GradedTextReflectQuestion
  __typename
}

query AssignmentFeedback($courseId: ID!, $itemId: ID!) {
  SubmissionState {
    queryState(courseId: $courseId, itemId: $itemId) {
      __typename
      ... on Submission_QueryStateFailure {
        __typename
      }
      ... on Submission_SubmissionState {
        feedback {
          feedbackId: id
          outcome {
            ...OverallOutcome
            __typename
          }
          parts {
            ...FeedbackPart
            __typename
          }
          __typename
        }
        __typename
      }
      __typename
    }
    __typename
  }
}
'''

GRAPHQL_QUIZ_LAST_SUBMISSION = r'''
query QueryState($courseId: ID!, $itemId: ID!) {
  SubmissionState {
    queryState(courseId: $courseId, itemId: $itemId) {
      __typename
      ... on Submission_QueryStateFailure {
        __typename
      }
      ... on Submission_SubmissionState {
        attempts {
          lastSubmission {
            submission {
              id
              __typename
            }
            __typename
          }
          __typename
        }
        __typename
      }
      __typename
    }
    __typename
  }
}
'''


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _collapse(text: str) -> str:
    return re.sub(r'\s+', ' ', text or '').strip()


def _strip_tags(value: str) -> str:
    try:
        from bs4 import BeautifulSoup

        return _collapse(BeautifulSoup(value or '', 'html.parser').get_text(' '))
    except Exception:
        return _collapse(re.sub(r'<[^>]+>', ' ', value or ''))


def _cml_fallback_html(cml_value: str) -> str:
    if not cml_value:
        return ''
    try:
        from .markup import CML

        html = CML(cml_value).to_html(assets=[])
        if html:
            return html
    except Exception:
        pass
    return '<p>%s</p>' % html_lib.escape(_strip_tags(cml_value))


def content_html(content: Any) -> str:
    """Return the HTML Coursera supplied for a CML/HTML content wrapper."""
    if not isinstance(content, dict):
        return ''
    meta = content.get('htmlWithMetadata')
    if isinstance(meta, dict) and meta.get('html'):
        return str(meta['html'])
    if content.get('value') is not None:
        return str(content['value'])
    if content.get('cmlValue') is not None:
        return _cml_fallback_html(str(content['cmlValue']))
    return ''


def content_text(content: Any) -> str:
    return _strip_tags(content_html(content))


def _bool_or_none(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered == 'true':
            return True
        if lowered == 'false':
            return False
    return None


def _number(value: Any) -> float | int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return None


def _part_kind(type_name: str, has_options: bool) -> str:
    if type_name in {
        'Submission_GradedMultipleChoiceQuestion',
        'Submission_GradedMultipleChoiceReflectQuestion',
    } and has_options:
        return 'single_choice'
    if type_name in {
        'Submission_GradedCheckboxQuestion',
        'Submission_GradedCheckboxReflectQuestion',
    }:
        return 'multiple_choice'
    if type_name in {
        'Submission_GradedTextExactMatchQuestion',
        'Submission_GradedNumericQuestion',
        'Submission_GradedRegexQuestion',
        'Submission_GradedTextReflectQuestion',
        'Submission_GradedPlainTextQuestion',
        'Submission_GradedRichTextQuestion',
        'Submission_GradedCodeExpressionQuestion',
        'Submission_GradedMultipleFillableBlanksQuestion',
    }:
        return 'text'
    return 'unknown'


def _selected_options(part: dict[str, Any]) -> list[str]:
    for key in (
        'checkboxResponse',
        'checkboxReflectResponse',
    ):
        response = part.get(key)
        if isinstance(response, dict) and isinstance(response.get('chosen'), list):
            return [str(item) for item in response['chosen'] if item is not None]
    for key in (
        'multipleChoiceResponse',
        'multipleChoiceReflectResponse',
    ):
        response = part.get(key)
        if isinstance(response, dict) and response.get('chosen') is not None:
            return [str(response['chosen'])]
    return []


def _selected_answer(part: dict[str, Any], type_name: str) -> str | None:
    if type_name == 'Submission_GradedTextExactMatchQuestion':
        response = part.get('textExactMatchResponse') or {}
        if isinstance(response, dict) and response.get('answer') is not None:
            return str(response['answer'])
    if type_name == 'Submission_GradedNumericQuestion':
        response = part.get('numericResponse') or {}
        if isinstance(response, dict) and response.get('answer') is not None:
            return str(response['answer'])
    if type_name == 'Submission_GradedRegexQuestion':
        response = part.get('regexResponse') or {}
        if isinstance(response, dict) and response.get('answer') is not None:
            return str(response['answer'])
    if type_name == 'Submission_GradedTextReflectQuestion':
        response = part.get('textReflectResponse') or {}
        if isinstance(response, dict) and response.get('answer') is not None:
            return str(response['answer'])
    if type_name == 'Submission_GradedPlainTextQuestion':
        response = part.get('plainTextResponse') or {}
        if isinstance(response, dict) and response.get('plainText') is not None:
            return str(response['plainText'])
    if type_name == 'Submission_GradedRichTextQuestion':
        response = part.get('richTextResponse') or {}
        if isinstance(response, dict) and isinstance(response.get('richText'), dict):
            return content_text(response['richText'])
    if type_name == 'Submission_GradedCodeExpressionQuestion':
        response = part.get('codeExpressionResponse') or {}
        if isinstance(response, dict):
            answer = response.get('answer')
            if isinstance(answer, dict) and answer.get('code') is not None:
                return str(answer['code'])
    if type_name == 'Submission_GradedMathQuestion':
        response = part.get('mathResponse') or {}
        if isinstance(response, dict) and response.get('answer') is not None:
            return str(response['answer'])
    if type_name == 'Submission_GradedMultipleFillableBlanksQuestion':
        response = part.get('multipleFillableBlanksResponse') or {}
        if isinstance(response, dict) and isinstance(response.get('responses'), list):
            values = [
                str(item.get('optionId'))
                for item in response['responses']
                if isinstance(item, dict) and item.get('optionId') is not None
            ]
            if values:
                return ','.join(values)
    return None


def normalize_part(part: dict[str, Any], part_position: int = 0) -> dict[str, Any] | None:
    """Normalize one graded feedback part without inventing missing answer keys."""
    if not isinstance(part, dict):
        return None
    type_name = str(part.get('__typename') or '')
    if type_name == 'Submission_TextBlock':
        return None
    feedback = part.get('feedback') if isinstance(part.get('feedback'), dict) else {}
    schema = part.get('questionSchema') if isinstance(part.get('questionSchema'), dict) else {}
    raw_options = schema.get('options') if isinstance(schema.get('options'), list) else []

    options: list[dict[str, Any]] = []
    for index, option in enumerate(raw_options, start=1):
        if not isinstance(option, dict):
            continue
        display = option.get('display')
        options.append(
            {
                'position': index,
                'option_id': str(option.get('optionId') or ''),
                'display_text': content_text(display),
                'correct': _bool_or_none(option.get('correctlyAnswered')),
                'feedback_html': content_html(option.get('feedback')),
            }
        )

    kind = _part_kind(type_name, bool(options))
    selected_option_ids = _selected_options(part)
    selected_answer = _selected_answer(part, type_name)

    correctness = feedback.get('correctness')
    outcome = feedback.get('autoGradedFeedbackOutcome')
    if not isinstance(outcome, dict):
        outcome = feedback.get('manuallyGradedFeedbackOutcome')
    score = _number(outcome.get('score')) if isinstance(outcome, dict) else None
    max_score = _number(outcome.get('maxScore')) if isinstance(outcome, dict) else None

    correct_option_ids: list[str] = []
    accepted_answers: list[str] = []
    accepted_answer_ids: list[str] = []
    answer_status = 'unknown'

    option_truth = [option for option in options if option['correct'] is not None]
    if kind == 'multiple_choice' and option_truth:
        correct_option_ids = [
            option['option_id'] for option in options if option['correct'] is True
        ]
        # Option truth with no true option proves no correct answer key.
        answer_status = 'verified' if correct_option_ids else 'unknown'
    elif kind == 'single_choice' and option_truth and correctness == 'CORRECT':
        correct_option_ids = [
            option['option_id'] for option in options if option['correct'] is True
        ]
        answer_status = 'verified' if correct_option_ids else 'unknown'
    elif kind == 'multiple_choice' and correctness == 'CORRECT' and selected_option_ids:
        # A whole checkbox question marked CORRECT proves every chosen option is correct.
        correct_option_ids = list(dict.fromkeys(selected_option_ids))
        answer_status = 'verified'
    elif kind == 'single_choice' and correctness == 'CORRECT' and len(selected_option_ids) == 1:
        # A single-choice question marked CORRECT proves the chosen option is correct.
        correct_option_ids = [selected_option_ids[0]]
        answer_status = 'verified'
    elif type_name == 'Submission_GradedTextExactMatchQuestion':
        raw_answers = schema.get('correctAnswers')
        if isinstance(raw_answers, list):
            for item in raw_answers:
                if not isinstance(item, dict):
                    continue
                answer = item.get('answer')
                if answer is None:
                    continue
                text = str(answer)
                if text.strip():
                    accepted_answers.append(text)
                if item.get('id') is not None:
                    accepted_answer_ids.append(str(item['id']))
        if accepted_answers:
            answer_status = 'verified'
    # Every other case (for example a rejected single-choice selection) exposes no
    # verified correct answer. The rejected selection is recorded but never used as
    # proof that some other option is the correct one.

    feedback_html = content_html(feedback.get('feedback'))
    return {
        'part_id': str(part.get('partId') or ''),
        'part_position': part_position,
        'question_type': type_name,
        'kind': kind,
        'correctness': str(correctness) if correctness is not None else '',
        'score': score,
        'max_score': max_score,
        'selected_option_ids': selected_option_ids,
        'selected_answer': selected_answer,
        'correct_option_ids': correct_option_ids,
        'accepted_answers': accepted_answers,
        'accepted_answer_ids': accepted_answer_ids,
        'answer_status': answer_status,
        'options': options,
        'feedback_html': feedback_html,
        'feedback_text': _strip_tags(feedback_html),
        'source': SOURCE,
    }


def empty_document(
    course_id: str,
    item_id: str,
    *,
    quiz_slug: str = '',
    content_type: str = '',
    status: str = 'no_submission',
    fetched_at: str | None = None,
) -> dict[str, Any]:
    return {
        'schema_version': SCHEMA_VERSION,
        'source': SOURCE,
        'fetched_at': fetched_at or _utc_now(),
        'course_id': str(course_id),
        'item_id': str(item_id),
        'quiz_slug': quiz_slug,
        'content_type': content_type,
        'feedback_status': status,
        'feedback_id': '',
        'submission_id': '',
        'attempt_id': '',
        'outcome': None,
        'questions': [],
        'verified_question_count': 0,
        'unknown_question_count': 0,
    }


def normalize_feedback(
    course_id: str,
    item_id: str,
    query_state: Any,
    *,
    quiz_slug: str = '',
    content_type: str = '',
    submission_id: str | None = None,
    fetched_at: str | None = None,
) -> dict[str, Any]:
    """Turn a QueryState node containing ``feedback`` into a sidecar document."""
    if not isinstance(query_state, dict):
        return empty_document(
            course_id, item_id, quiz_slug=quiz_slug, content_type=content_type,
            status='unavailable', fetched_at=fetched_at,
        )
    if str(query_state.get('__typename') or '') == 'Submission_QueryStateFailure':
        return empty_document(
            course_id, item_id, quiz_slug=quiz_slug, content_type=content_type,
            status='unavailable', fetched_at=fetched_at,
        )
    feedback = query_state.get('feedback')
    if not isinstance(feedback, dict):
        return empty_document(
            course_id, item_id, quiz_slug=quiz_slug, content_type=content_type,
            status='no_submission', fetched_at=fetched_at,
        )

    raw_outcome = feedback.get('outcome') if isinstance(feedback.get('outcome'), dict) else {}
    outcome = {
        'latest_score': _number(raw_outcome.get('latestScore')),
        'highest_score': _number(raw_outcome.get('highestScore')),
        'max_score': _number(raw_outcome.get('maxScore')),
    }
    questions: list[dict[str, Any]] = []
    for index, part in enumerate(feedback.get('parts') or []):
        normalized = normalize_part(part, part_position=index)
        if normalized is not None:
            questions.append(normalized)

    feedback_id = str(feedback.get('feedbackId') or feedback.get('id') or '')
    submission = str(submission_id or '')
    verified = sum(1 for question in questions if question['answer_status'] == 'verified')
    return {
        'schema_version': SCHEMA_VERSION,
        'source': SOURCE,
        'fetched_at': fetched_at or _utc_now(),
        'course_id': str(course_id),
        'item_id': str(item_id),
        'quiz_slug': quiz_slug,
        'content_type': content_type,
        'feedback_status': 'graded',
        'feedback_id': feedback_id,
        'submission_id': submission,
        'attempt_id': submission or feedback_id,
        'outcome': outcome,
        'questions': questions,
        'verified_question_count': verified,
        'unknown_question_count': len(questions) - verified,
    }


def feedback_path_for_html(html_path: os.PathLike[str] | str) -> Path:
    path = Path(html_path)
    return path.with_suffix(SIDECAR_SUFFIX)


def _extract_query_state(raw: Any) -> dict[str, Any] | None:
    if isinstance(raw, list):
        raw = raw[0] if raw else None
    if not isinstance(raw, dict):
        return None
    if 'data' in raw and isinstance(raw.get('data'), dict):
        raw = raw['data']
    state = raw.get('SubmissionState') if isinstance(raw, dict) else None
    if isinstance(state, dict) and isinstance(state.get('queryState'), dict):
        return state['queryState']
    if isinstance(raw, dict) and isinstance(raw.get('queryState'), dict):
        return raw['queryState']
    return None


def _default_graphql_call(sess, operation, payload):
    from .Crawler import Crawler

    return Crawler._graphql(sess, operation, payload)


def fetch_last_submission_id(
    sess,
    course_id: str,
    item_id: str,
    *,
    graphql_call: Callable[..., Any] | None = None,
) -> str:
    graphql_call = graphql_call or _default_graphql_call
    payload = [
        {
            'operationName': 'QueryState',
            'variables': {'courseId': str(course_id), 'itemId': str(item_id)},
            'query': GRAPHQL_QUIZ_LAST_SUBMISSION,
        }
    ]
    raw = graphql_call(sess, 'QueryState', payload)
    state = _extract_query_state(raw) or {}
    attempts = state.get('attempts') if isinstance(state.get('attempts'), dict) else {}
    last = attempts.get('lastSubmission') if isinstance(attempts.get('lastSubmission'), dict) else {}
    submission = last.get('submission') if isinstance(last.get('submission'), dict) else {}
    return str(submission.get('id') or '')


def fetch_quiz_feedback(
    sess,
    course_id: str,
    item_id: str,
    *,
    quiz_slug: str = '',
    content_type: str = '',
    submission_id: str | None = None,
    graphql_call: Callable[..., Any] | None = None,
    resolve_submission_id: bool = False,
) -> dict[str, Any]:
    """Read official post-submission feedback; never starts or submits an attempt."""
    graphql_call = graphql_call or _default_graphql_call
    if resolve_submission_id and not submission_id:
        try:
            submission_id = fetch_last_submission_id(
                sess, course_id, item_id, graphql_call=graphql_call
            )
        except Exception as exc:  # attempt metadata is optional, not a blocker
            logging.warning(
                '[quiz_feedback] could not resolve submission id for %s: %s',
                item_id,
                exc,
            )
    payload = [
        {
            'operationName': 'AssignmentFeedback',
            'variables': {'courseId': str(course_id), 'itemId': str(item_id)},
            'query': GRAPHQL_ASSIGNMENT_FEEDBACK,
        }
    ]
    raw = graphql_call(sess, 'AssignmentFeedback', payload)
    return normalize_feedback(
        course_id,
        item_id,
        _extract_query_state(raw),
        quiz_slug=quiz_slug,
        content_type=content_type,
        submission_id=submission_id,
    )


def write_feedback_sidecar(html_path: os.PathLike[str] | str, document: dict[str, Any]) -> Path:
    target = feedback_path_for_html(html_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(document, ensure_ascii=False, indent=2) + '\n'
    temporary = target.with_name(target.name + '.part')
    temporary.write_text(data, encoding='utf-8')
    os.replace(temporary, target)
    return target


def load_feedback_document(path: os.PathLike[str] | str) -> dict[str, Any] | None:
    try:
        raw = Path(path).read_text(encoding='utf-8')
        data = json.loads(raw)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get('schema_version') != SCHEMA_VERSION:
        return None
    if not isinstance(data.get('questions'), list):
        return None
    return data


def is_document_fully_verified(document: dict[str, Any] | None) -> bool:
    if not isinstance(document, dict) or document.get('feedback_status') != 'graded':
        return False
    questions = [item for item in document.get('questions') or [] if isinstance(item, dict)]
    return bool(questions) and all(
        item.get('answer_status') == 'verified' for item in questions
    )


def _slug40(slug: str) -> str:
    return (slug or '')[:40]


def _numbered_dir(parent: Path, index: int, slug: str) -> Path | None:
    """Resolve a downloader directory ``NN@slug`` by its crawl position.

    The downloader numbers modules, lessons and items by crawl order and
    truncates slugs to 40 characters. Duplicate or truncated slugs are only
    unique through the numeric prefix, so matching by index prevents one
    lesson's quiz feedback from being written onto another lesson's quiz.
    """
    prefix = '%02d@' % (index + 1)
    names = [prefix + slug] if slug else []
    short = _slug40(slug)
    if short and (prefix + short) not in names:
        names.append(prefix + short)
    for name in names:
        candidate = parent / name
        if candidate.is_dir():
            return candidate
    try:
        candidates = sorted(
            item
            for item in parent.iterdir()
            if item.is_dir() and item.name.startswith(prefix)
        )
    except OSError:
        return None
    if len(candidates) == 1:
        return candidates[0]
    for candidate in candidates:
        if short and candidate.name[len(prefix):] == short:
            return candidate
    return None


def _iter_course_nodes(crawl: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    if str(crawl.get('type') or '') == 'Spec':
        return [
            (str(course.get('slug') or ''), course)
            for course in crawl.get('courses') or []
            if isinstance(course, dict)
        ]
    return [(str(crawl.get('slug') or ''), crawl)]


def _find_course_dir(target: Path, course_slug: str, is_spec: bool) -> Path | None:
    if not is_spec:
        return target
    if not course_slug:
        return None
    try:
        children = sorted(
            (item for item in target.iterdir() if item.is_dir() and not item.name.startswith('.')),
            key=lambda item: item.name.lower(),
        )
    except OSError:
        return None
    for child in children:
        match = re.match(r'^\d+@(.+)$', child.name)
        if match and match.group(1) == course_slug:
            return child
    for child in children:
        match = re.match(r'^\d+@(.+)$', child.name)
        if match and (match.group(1).startswith(course_slug) or course_slug.startswith(match.group(1))):
            return child
    return None


def _iter_quiz_hierarchy(course_node: dict[str, Any]) -> Iterable[dict[str, Any]]:
    """Yield quiz items together with their crawl indices at each level."""
    for module_index, module in enumerate(course_node.get('modules') or []):
        if not isinstance(module, dict):
            continue
        for lesson_index, lesson in enumerate(module.get('lessons') or []):
            if not isinstance(lesson, dict):
                continue
            for item_index, item in enumerate(lesson.get('items') or []):
                if isinstance(item, dict) and item.get('type') == 'Quiz':
                    yield {
                        'module_index': module_index,
                        'module_slug': str(module.get('slug') or ''),
                        'lesson_index': lesson_index,
                        'lesson_slug': str(lesson.get('slug') or ''),
                        'item_index': item_index,
                        'item': item,
                    }


def _iter_quiz_items(course_node: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for entry in _iter_quiz_hierarchy(course_node):
        yield entry['item']


def _quiz_html_in_dir(item_dir: Path | None, item_slug: str) -> Path | None:
    if item_dir is None:
        return None
    try:
        html_files = sorted(
            name
            for name in os.listdir(item_dir)
            if re.match(r'^\d+@.*\.html$', name, re.IGNORECASE)
        )
    except OSError:
        return None
    if not html_files:
        return None
    preferred = '01@%s.html' % _slug40(item_slug)
    if preferred in html_files:
        return item_dir / preferred
    return item_dir / html_files[0]


def find_quiz_html(
    course_dir: Path,
    item_slug: str,
    *,
    module_index: int | None = None,
    module_slug: str = '',
    lesson_index: int | None = None,
    lesson_slug: str = '',
    item_index: int | None = None,
) -> Path | None:
    """Locate the downloaded HTML page for a quiz item.

    When crawl indices are supplied the path is resolved hierarchically under
    this course directory (``module/lesson/item``), so repeated quiz slugs in
    different lessons stay distinct. Without indices it falls back to a
    course-wide slug search for standalone callers.
    """
    if module_index is not None and lesson_index is not None and item_index is not None:
        module_dir = _numbered_dir(course_dir, module_index, module_slug)
        if module_dir is None:
            return None
        lesson_dir = _numbered_dir(module_dir, lesson_index, lesson_slug)
        if lesson_dir is None:
            return None
        item_dir = _numbered_dir(lesson_dir, item_index, item_slug)
        return _quiz_html_in_dir(item_dir, item_slug)

    short = _slug40(item_slug)
    if not short:
        return None
    try:
        for directory, dirnames, filenames in os.walk(course_dir):
            dirnames[:] = [name for name in dirnames if name not in {'.cache', 'resource'}]
            current = Path(directory)
            if current == course_dir:
                continue
            match = re.match(r'^\d+@(.+)$', current.name)
            if not match or match.group(1) != short:
                continue
            html_files = sorted(
                name for name in filenames if re.match(r'^\d+@.*\.html$', name, re.IGNORECASE)
            )
            if html_files:
                return current / html_files[0]
    except OSError:
        return None
    return None


def _relative_to(target: Path, path: Path) -> str:
    try:
        return path.relative_to(target).as_posix()
    except ValueError:
        return str(path)


def enrich_archive(
    outdir: os.PathLike[str] | str,
    slug: str,
    *,
    cookies_file: str | None = None,
    sess=None,
    fetch: Callable[[str, str, dict[str, Any], str], dict[str, Any]] | None = None,
    graphql_call: Callable[..., Any] | None = None,
    log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Incrementally enrich existing downloaded quizzes with official feedback.

    Only ``.quiz-feedback.json`` sidecars and one cache report are written; videos,
    readings, subtitles, quiz HTML and other assets are never touched or re-downloaded.
    """
    outdir_path = Path(outdir)
    target = outdir_path / slug
    crawl_path = target / '.cache' / 'crawl.json'
    if not crawl_path.is_file():
        raise FileNotFoundError('crawl cache not found: %s' % crawl_path)
    crawl = json.loads(crawl_path.read_text(encoding='utf-8'))
    is_spec = str(crawl.get('type') or '') == 'Spec'

    items_report: list[dict[str, Any]] = []
    summary = {
        'quizzes_found': 0,
        'enriched': 0,
        'skipped_verified': 0,
        'no_submission': 0,
        'unavailable': 0,
        'missing_html': 0,
        'errors': 0,
        'verified_questions': 0,
        'unknown_questions': 0,
    }

    own_session = None
    if fetch is None:
        if sess is None:
            import requests
            from .Crawler import login

            own_session = requests.Session()
            login(own_session, cookies_file=cookies_file)
            sess = own_session

        def fetch(course_id, item_id, item, quiz_slug):
            return fetch_quiz_feedback(
                sess,
                course_id,
                item_id,
                quiz_slug=quiz_slug,
                content_type=str(item.get('contentType') or ''),
                graphql_call=graphql_call,
                resolve_submission_id=True,
            )

    emit = log or (lambda message: logging.info(message))
    try:
        for course_index, (course_slug, course_node) in enumerate(_iter_course_nodes(crawl)):
            course_id = str(course_node.get('id') or '')
            if is_spec:
                course_dir = _numbered_dir(target, course_index, course_slug) or _find_course_dir(
                    target, course_slug, is_spec
                )
            else:
                course_dir = target
            if course_dir is None:
                emit('[quiz-feedback] course directory missing for %s' % course_slug)
                continue
            for entry_ctx in _iter_quiz_hierarchy(course_node):
                item = entry_ctx['item']
                summary['quizzes_found'] += 1
                item_id = str(item.get('id') or '')
                item_slug = str(item.get('slug') or '')
                entry: dict[str, Any] = {
                    'course_id': course_id,
                    'course_slug': course_slug,
                    'item_id': item_id,
                    'item_slug': item_slug,
                    'module_index': entry_ctx['module_index'],
                    'module_slug': entry_ctx['module_slug'],
                    'lesson_index': entry_ctx['lesson_index'],
                    'lesson_slug': entry_ctx['lesson_slug'],
                    'item_index': entry_ctx['item_index'],
                    'quiz_html': '',
                    'sidecar': '',
                    'action': '',
                    'feedback_status': '',
                    'verified_questions': 0,
                    'total_questions': 0,
                }
                html_path = find_quiz_html(
                    course_dir,
                    item_slug,
                    module_index=entry_ctx['module_index'],
                    module_slug=entry_ctx['module_slug'],
                    lesson_index=entry_ctx['lesson_index'],
                    lesson_slug=entry_ctx['lesson_slug'],
                    item_index=entry_ctx['item_index'],
                )
                if html_path is None:
                    entry['action'] = 'missing_html'
                    summary['missing_html'] += 1
                    items_report.append(entry)
                    continue
                entry['quiz_html'] = _relative_to(target, html_path)
                sidecar_path = feedback_path_for_html(html_path)
                entry['sidecar'] = _relative_to(target, sidecar_path)
                existing = load_feedback_document(sidecar_path) if sidecar_path.is_file() else None
                if existing is not None and is_document_fully_verified(existing):
                    entry['action'] = 'skipped_verified'
                    entry['feedback_status'] = str(existing.get('feedback_status') or '')
                    entry['total_questions'] = len(existing.get('questions') or [])
                    entry['verified_questions'] = entry['total_questions']
                    summary['skipped_verified'] += 1
                    items_report.append(entry)
                    continue
                try:
                    document = fetch(course_id, item_id, item, item_slug)
                except Exception as exc:
                    entry['action'] = 'error'
                    entry['error'] = '%s: %s' % (type(exc).__name__, exc)
                    summary['errors'] += 1
                    items_report.append(entry)
                    emit('[quiz-feedback] %s failed: %s' % (item_slug, entry['error']))
                    continue
                if not isinstance(document, dict) or document.get('schema_version') != SCHEMA_VERSION:
                    entry['action'] = 'error'
                    entry['error'] = 'invalid feedback document'
                    summary['errors'] += 1
                    items_report.append(entry)
                    continue
                write_feedback_sidecar(html_path, document)
                status = str(document.get('feedback_status') or '')
                questions = [q for q in document.get('questions') or [] if isinstance(q, dict)]
                verified = sum(1 for q in questions if q.get('answer_status') == 'verified')
                entry['feedback_status'] = status
                entry['verified_questions'] = verified
                entry['total_questions'] = len(questions)
                if status == 'graded':
                    entry['action'] = 'enriched'
                    summary['enriched'] += 1
                elif status == 'no_submission':
                    entry['action'] = 'no_submission'
                    summary['no_submission'] += 1
                else:
                    entry['action'] = 'unavailable'
                    summary['unavailable'] += 1
                summary['verified_questions'] += verified
                summary['unknown_questions'] += len(questions) - verified
                items_report.append(entry)
                emit(
                    '[quiz-feedback] %s: %s (%d verified / %d questions)'
                    % (item_slug, entry['action'], verified, len(questions))
                )
    finally:
        if own_session is not None:
            own_session.close()

    report = {
        'schema_version': 'quiz-feedback-enrichment-v1',
        'generated_at': _utc_now(),
        'slug': slug,
        'summary': summary,
        'items': items_report,
    }
    report_path = target / '.cache' / REPORT_NAME
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report['report_path'] = str(report_path)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report

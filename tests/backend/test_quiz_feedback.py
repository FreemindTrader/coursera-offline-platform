from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.backend import support  # noqa: I001  (must run before app imports to isolate the DB)

from app.models import (
    Lesson,
    Quiz,
    QuizAttempt,
    QuizFeedbackQuestion,
    QuizFeedbackSnapshot,
    QuizQuestion,
)
from app.services import importer

QUIZ_TITLE = 'Official Feedback Quiz'


def _quiz_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>{QUIZ_TITLE}</title></head>
<body>
<div class="quiz-instructions"><p>Answer all questions.</p></div>
<div class="quiz-question"><div class="quiz-prompt"><p>State the rule in one sentence.</p></div></div>
<div class="quiz-question"><div class="quiz-prompt"><p>Which option is correct?</p></div>
<ul class="quiz-options">
<li><input name="single-part" type="radio"/> <div class="quiz-option-text"><p>First</p></div></li>
<li><input name="single-part" type="radio"/> <div class="quiz-option-text"><p>Second</p></div></li>
<li><input name="single-part" type="radio"/> <div class="quiz-option-text"><p>Third</p></div></li>
</ul></div>
<div class="quiz-question"><div class="quiz-prompt"><p>Select all that apply.</p></div>
<ul class="quiz-options">
<li><input name="multi-part" type="checkbox"/> <div class="quiz-option-text"><p>Alpha</p></div></li>
<li><input name="multi-part" type="checkbox"/> <div class="quiz-option-text"><p>Beta</p></div></li>
<li><input name="multi-part" type="checkbox"/> <div class="quiz-option-text"><p>Gamma</p></div></li>
</ul></div>
<div class="quiz-question"><div class="quiz-prompt"><p>Pick the rejected option case.</p></div>
<ul class="quiz-options">
<li><input name="wrong-part" type="radio"/> <div class="quiz-option-text"><p>One</p></div></li>
<li><input name="wrong-part" type="radio"/> <div class="quiz-option-text"><p>Two</p></div></li>
<li><input name="wrong-part" type="radio"/> <div class="quiz-option-text"><p>Three</p></div></li>
</ul></div>
</body></html>
"""


def _option(position: int, option_id: str, text: str, correct=None, feedback_html: str = ''):
    return {
        'position': position,
        'option_id': option_id,
        'display_text': text,
        'correct': correct,
        'feedback_html': feedback_html,
    }


def _question(
    part_id: str,
    kind: str,
    *,
    question_type: str = 'Submission_GradedMultipleChoiceQuestion',
    options: list[dict] | None = None,
    selected_option_ids: list[str] | None = None,
    selected_answer: str | None = None,
    correct_option_ids: list[str] | None = None,
    accepted_answers: list[str] | None = None,
    answer_status: str = 'verified',
    correctness: str = 'CORRECT',
    score: float | None = 1.0,
    max_score: float | None = 1.0,
    feedback_html: str = '',
    part_position: int = 0,
) -> dict:
    return {
        'part_id': part_id,
        'part_position': part_position,
        'question_type': question_type,
        'kind': kind,
        'correctness': correctness,
        'score': score,
        'max_score': max_score,
        'selected_option_ids': selected_option_ids or [],
        'selected_answer': selected_answer,
        'correct_option_ids': correct_option_ids or [],
        'accepted_answers': accepted_answers or [],
        'accepted_answer_ids': [],
        'answer_status': answer_status,
        'options': options or [],
        'feedback_html': feedback_html,
        'feedback_text': '',
        'source': 'coursera_attempt_review',
    }


def _document(questions: list[dict], **overrides) -> dict:
    doc = {
        'schema_version': 'quiz-feedback-v1',
        'source': 'coursera_attempt_review',
        'fetched_at': '2026-12-21T00:00:00Z',
        'course_id': 'course-quiz-id',
        'item_id': 'quiz-1',
        'quiz_slug': 'quiz-one',
        'content_type': 'ungradedAssignment',
        'feedback_status': 'graded',
        'feedback_id': 'feedback-1',
        'submission_id': 'submission-1',
        'attempt_id': 'submission-1',
        'outcome': {
            'latest_score': float(
                sum(q.get('score') or 0 for q in questions if q.get('score') is not None)
            ),
            'highest_score': float(
                sum(q.get('score') or 0 for q in questions if q.get('score') is not None)
            ),
            'max_score': float(
                sum(q.get('max_score') or 0 for q in questions if q.get('max_score') is not None)
            ),
        },
        'questions': questions,
        'verified_question_count': sum(
            1 for q in questions if q.get('answer_status') == 'verified'
        ),
        'unknown_question_count': sum(
            1 for q in questions if q.get('answer_status') != 'verified'
        ),
    }
    doc.update(overrides)
    return doc


def _make_course(root: Path, sidecar: dict | None = None) -> tuple[Path, Path]:
    course = root / 'feedback-course'
    cache = course / '.cache'
    cache.mkdir(parents=True, exist_ok=True)
    crawl = {
        'type': 'Course',
        'id': 'course-quiz-id',
        'name': 'Feedback Course',
        'slug': 'feedback-course',
        'modules': [
            {
                'id': 'module-1',
                'name': 'Module One',
                'slug': 'module-one',
                'lessons': [
                    {
                        'id': 'lesson-1',
                        'name': 'Graded Quiz',
                        'slug': 'graded-quiz',
                        'items': [
                            {
                                'type': 'Quiz',
                                'id': 'quiz-1',
                                'name': QUIZ_TITLE,
                                'slug': 'quiz-one',
                                'contentType': 'ungradedAssignment',
                            }
                        ],
                    }
                ],
            }
        ],
    }
    (cache / 'crawl.json').write_text(json.dumps(crawl), encoding='utf-8')
    quiz_dir = course / '01@module-one' / '01@graded-quiz' / '01@quiz-one'
    quiz_dir.mkdir(parents=True)
    html_path = quiz_dir / '01@quiz-one.html'
    html_path.write_text(_quiz_html(), encoding='utf-8')
    if sidecar is not None:
        (quiz_dir / '01@quiz-one.quiz-feedback.json').write_text(
            json.dumps(sidecar, ensure_ascii=False), encoding='utf-8'
        )
    return course, quiz_dir


def _partial_document() -> dict:
    return _document(
        [
            _question(
                '',
                'text',
                question_type='Submission_GradedTextExactMatchQuestion',
                selected_answer='State the rule.',
                accepted_answers=['State the rule.'],
                feedback_html='<p>Official text explanation.</p>',
                part_position=0,
            ),
            _question(
                'single-part',
                'single_choice',
                options=[
                    _option(1, 'A', 'First'),
                    _option(2, 'B', 'Second'),
                    _option(3, 'C', 'Third'),
                ],
                selected_option_ids=['B'],
                correct_option_ids=['B'],
                feedback_html='<p>Because B is correct.</p>',
                part_position=1,
            ),
            _question(
                'multi-part',
                'multiple_choice',
                question_type='Submission_GradedCheckboxQuestion',
                options=[
                    _option(1, 'HqLXZy', 'Alpha', False),
                    _option(2, 'm4KbXk', 'Beta', True, '<p>Beta is right.</p>'),
                    _option(3, 'UAoSrr', 'Gamma', False),
                ],
                selected_option_ids=['m4KbXk', 'HqLXZy'],
                correct_option_ids=['m4KbXk'],
                answer_status='verified',
                correctness='INCORRECT',
                score=0.25,
                part_position=2,
            ),
            _question(
                'wrong-part',
                'single_choice',
                options=[
                    _option(1, '1', 'One'),
                    _option(2, '2', 'Two'),
                    _option(3, '3', 'Three'),
                ],
                selected_option_ids=['1'],
                correct_option_ids=[],
                answer_status='unknown',
                correctness='INCORRECT',
                score=0.0,
                feedback_html='<p>Not quite.</p>',
                part_position=3,
            ),
        ]
    )


class QuizFeedbackImportTests(unittest.TestCase):
    def setUp(self):
        support.reset_database()
        self.root = Path(tempfile.mkdtemp(prefix='quiz-feedback-'))

    def _import(self, sidecar: dict | None):
        course, quiz_dir = _make_course(self.root, sidecar)
        with support.session() as db:
            stats = importer.import_library(db, self.root)
        return stats, course, quiz_dir

    def _client(self):
        from fastapi.testclient import TestClient
        from app.main import create_app

        return TestClient(create_app())

    def _quiz_bundle(self, client):
        with support.session() as db:
            lesson_id = db.query(Lesson).filter_by(lesson_type='quiz').one().id
            quiz = db.query(Quiz).one()
            quiz_id = quiz.id
        quiz_body = client.get(f'/api/quizzes/lesson/{lesson_id}').json()
        return lesson_id, quiz_id, quiz_body

    def test_partial_official_feedback_grades_verified_questions_and_marks_unknown(self):
        stats, _course, _quiz_dir = self._import(_partial_document())
        self.assertEqual(stats.quizzes, 1)
        self.assertEqual(stats.quiz_questions, 4)

        client = self._client()
        _lesson_id, quiz_id, quiz = self._quiz_bundle(client)
        self.assertFalse(quiz['grading_available'])
        self.assertEqual(quiz['grading_mode'], 'coursera-partial')
        self.assertEqual(quiz['grading_source'], 'coursera_attempt_review')
        self.assertTrue(quiz['official_feedback']['imported'])
        self.assertTrue(quiz['official_feedback']['available'])
        self.assertEqual(quiz['official_feedback']['status'], 'graded')
        self.assertEqual(quiz['official_feedback']['feedback_id'], 'feedback-1')
        self.assertEqual(quiz['official_feedback']['submission_id'], 'submission-1')
        self.assertEqual(quiz['official_feedback']['verified_questions'], 3)
        self.assertEqual(quiz['official_feedback']['total_questions'], 4)
        self.assertEqual(quiz['official_feedback']['latest_score'], 2.25)
        self.assertEqual(quiz['official_feedback']['max_score'], 4.0)
        self.assertTrue(any('3 of 4 questions' in w for w in quiz['warnings']))
        self.assertFalse(any('not present in downloaded' in w for w in quiz['warnings']))
        # The quiz payload before submission never leaks answer keys.
        self.assertNotIn('correct_options', json.dumps(quiz['questions']))
        self.assertNotIn('State the rule.', json.dumps(quiz['questions']))

        keys = {q['source_id'] or 'text': q['key'] for q in quiz['questions']}
        attempt = client.post(f'/api/quizzes/{quiz_id}/attempts', json={}).json()
        submitted = client.post(
            f'/api/quizzes/attempts/{attempt["id"]}/submit',
            json={
                'answers': {
                    keys['text']: '  state THE rule. ',
                    keys['single-part']: 'opt-2',
                    keys['multi-part']: ['opt-1'],
                    keys['wrong-part']: 'opt-2',
                }
            },
        )
        self.assertEqual(submitted.status_code, 200)
        body = submitted.json()
        self.assertFalse(body['graded'])
        self.assertIsNone(body['score'])
        self.assertIsNone(body['max_score'])
        review = {item['question_key']: item for item in body['review']}

        text = review[keys['text']]
        self.assertTrue(text['graded'])
        self.assertTrue(text['correct'])
        self.assertEqual(text['answer_status'], 'verified')
        self.assertEqual(text['answer_source'], 'coursera_attempt_review')
        self.assertIn('Official text explanation.', text['explanation_html'])
        self.assertEqual(text['accepted_answers'], ['State the rule.'])

        single = review[keys['single-part']]
        self.assertTrue(single['graded'])
        self.assertTrue(single['correct'])
        self.assertEqual(single['correct_options'], ['opt-2'])
        self.assertIn('Because B is correct.', single['explanation_html'])
        self.assertEqual(single['official_correctness'], 'CORRECT')
        self.assertEqual(single['option_feedback'], [])

        multi = review[keys['multi-part']]
        self.assertTrue(multi['graded'])
        self.assertFalse(multi['correct'])
        self.assertEqual(multi['correct_options'], ['opt-2'])
        self.assertAlmostEqual(multi['earned'], 0.0)
        self.assertEqual(multi['official_correctness'], 'INCORRECT')
        # Checkbox per-option feedback is exposed against local option keys; options
        # without feedback are omitted rather than returned as empty entries.
        option_feedback = {entry['option_key']: entry for entry in multi['option_feedback']}
        self.assertEqual(set(option_feedback), {'opt-2'})
        self.assertIn('Beta is right.', option_feedback['opt-2']['feedback_html'])
        self.assertTrue(option_feedback['opt-2']['correct'])

        wrong = review[keys['wrong-part']]
        self.assertFalse(wrong['graded'])
        self.assertIsNone(wrong['correct'])
        self.assertIsNone(wrong['correct_options'])
        self.assertEqual(wrong['answer_status'], 'unknown')
        # Attempt-specific feedback is not presented as grading for a new offline answer.
        self.assertEqual(wrong['explanation_html'], '')
        self.assertEqual(wrong['option_feedback'], [])
        self.assertEqual(text['option_feedback'], [])

        # Retakes remain independent local attempts and keep history.
        retry = client.post(f'/api/quizzes/{quiz_id}/attempts', json={'retry': True}).json()
        self.assertNotEqual(retry['id'], attempt['id'])
        history = client.get(f'/api/quizzes/{quiz_id}/attempts').json()
        self.assertEqual(len(history), 2)

    def test_fully_verified_quiz_scores_retakes_and_preserves_snapshot_history(self):
        first_doc = _document(
            [
                _question(
                    'single-part',
                    'single_choice',
                    options=[
                        _option(1, 'A', 'First'),
                        _option(2, 'B', 'Second'),
                        _option(3, 'C', 'Third'),
                    ],
                    selected_option_ids=['B'],
                    correct_option_ids=['B'],
                    feedback_html='<p>First explanation.</p>',
                    part_position=0,
                )
            ],
            feedback_id='feedback-1',
            submission_id='submission-1',
        )
        self._import(first_doc)
        client = self._client()
        _lesson_id, quiz_id, quiz = self._quiz_bundle(client)
        # The snapshot only matched the single-choice question; other questions stay
        # ungraded because they have no verified key, so this quiz is partial.
        self.assertFalse(quiz['grading_available'])
        self.assertEqual(quiz['grading_mode'], 'coursera-partial')
        self.assertEqual(quiz['official_feedback']['verified_questions'], 1)
        self.assertTrue(any('1 of 4 questions' in w for w in quiz['warnings']))

        # Replace the sidecar with a fully verified four-question document.
        quiz_dir = next(self.root.rglob('01@quiz-one'))
        full_doc = _partial_document()
        full_doc['feedback_id'] = 'feedback-2'
        full_doc['submission_id'] = 'submission-2'
        full_doc['questions'][3]['answer_status'] = 'verified'
        full_doc['questions'][3]['correct_option_ids'] = ['2']
        full_doc['questions'][3]['correctness'] = 'CORRECT'
        full_doc['questions'][3]['score'] = 1.0
        full_doc['verified_question_count'] = 4
        full_doc['unknown_question_count'] = 0
        (quiz_dir / '01@quiz-one.quiz-feedback.json').write_text(
            json.dumps(full_doc, ensure_ascii=False), encoding='utf-8'
        )
        with support.session() as db:
            stats = importer.import_library(db, self.root)
            self.assertEqual(stats.quizzes, 1)
            rows = db.query(QuizFeedbackSnapshot).order_by(QuizFeedbackSnapshot.id).all()
            self.assertEqual(len(rows), 2)
            self.assertFalse(rows[0].is_current)
            self.assertTrue(rows[1].is_current)
            self.assertEqual(rows[1].feedback_id, 'feedback-2')
            # Historical evidence for the first attempt remains stored.
            old = (
                db.query(QuizFeedbackQuestion)
                .filter_by(snapshot_id=rows[0].id)
                .order_by(QuizFeedbackQuestion.part_position)
                .all()
            )
            self.assertTrue(old)
            self.assertEqual(old[0].answer_status, 'verified')

        quiz = self._quiz_bundle(client)[2]
        self.assertTrue(quiz['grading_available'])
        self.assertEqual(quiz['grading_mode'], 'coursera-verified')
        self.assertEqual(quiz['official_feedback']['verified_questions'], 4)
        self.assertEqual(quiz['official_feedback']['feedback_id'], 'feedback-2')
        self.assertFalse(any('ungraded' in w for w in quiz['warnings']))

        keys = {q['source_id'] or 'text': q['key'] for q in quiz['questions']}
        correct_answers = {
            keys['text']: 'State the rule.',
            keys['single-part']: 'opt-2',
            keys['multi-part']: ['opt-2'],
            keys['wrong-part']: 'opt-2',
        }
        attempt = client.post(f'/api/quizzes/{quiz_id}/attempts', json={}).json()
        submitted = client.post(
            f'/api/quizzes/attempts/{attempt["id"]}/submit',
            json={'answers': correct_answers},
        ).json()
        self.assertTrue(submitted['graded'])
        self.assertEqual(submitted['score'], 4.0)
        self.assertEqual(submitted['max_score'], 4.0)
        review = {item['question_key']: item for item in submitted['review']}
        self.assertTrue(review[keys['wrong-part']]['correct'])
        self.assertEqual(review[keys['wrong-part']]['correct_options'], ['opt-2'])

        second = client.post(f'/api/quizzes/{quiz_id}/attempts', json={'retry': True}).json()
        wrong = client.post(
            f'/api/quizzes/attempts/{second["id"]}/submit',
            json={
                'answers': {
                    keys['text']: 'wrong',
                    keys['single-part']: 'opt-1',
                    keys['multi-part']: ['opt-1'],
                    keys['wrong-part']: 'opt-1',
                }
            },
        ).json()
        self.assertTrue(wrong['graded'])
        self.assertEqual(wrong['score'], 0.0)

        history = client.get(f'/api/quizzes/{quiz_id}/attempts').json()
        self.assertEqual(len(history), 2)
        self.assertTrue(all(item['status'] == 'submitted' for item in history))

        # Unchanged rescan preserves snapshot id, question keys and attempts.
        with support.session() as db:
            snapshot_ids = [
                row.id
                for row in db.query(QuizFeedbackSnapshot)
                .order_by(QuizFeedbackSnapshot.id)
                .all()
            ]
            question_ids = [
                row.id for row in db.query(QuizQuestion).order_by(QuizQuestion.id).all()
            ]
            attempt_count = db.query(QuizAttempt).count()
        with support.session() as db:
            importer.import_library(db, self.root)
            self.assertEqual(
                [r.id for r in db.query(QuizFeedbackSnapshot).order_by(QuizFeedbackSnapshot.id)],
                snapshot_ids,
            )
            self.assertEqual(
                [q.id for q in db.query(QuizQuestion).order_by(QuizQuestion.id)],
                question_ids,
            )
            self.assertEqual(db.query(QuizAttempt).count(), attempt_count)

    def test_rejected_selection_is_never_treated_as_proof_of_another_option(self):
        doc = _document(
            [
                _question(
                    'single-part',
                    'single_choice',
                    options=[_option(1, '1', 'First'), _option(2, '2', 'Second')],
                    selected_option_ids=['1'],
                    correct_option_ids=[],
                    answer_status='unknown',
                    correctness='INCORRECT',
                    score=0.0,
                    part_position=1,
                )
            ],
            feedback_id='feedback-rejected',
            submission_id='submission-rejected',
        )
        self._import(doc)
        client = self._client()
        _lesson_id, quiz_id, quiz = self._quiz_bundle(client)
        self.assertFalse(quiz['grading_available'])
        self.assertEqual(quiz['grading_mode'], 'ungraded')
        self.assertEqual(quiz['official_feedback']['verified_questions'], 0)
        self.assertTrue(any('0 of 4 questions' in w for w in quiz['warnings']))

        keys = {q['source_id'] or 'text': q['key'] for q in quiz['questions']}
        attempt = client.post(f'/api/quizzes/{quiz_id}/attempts', json={}).json()
        body = client.post(
            f'/api/quizzes/attempts/{attempt["id"]}/submit',
            json={'answers': {keys['single-part']: 'opt-2'}},
        ).json()
        self.assertFalse(body['graded'])
        self.assertIsNone(body['score'])
        review = {item['question_key']: item for item in body['review']}
        # Choosing the other option is not magically marked correct either.
        self.assertFalse(review[keys['single-part']]['graded'])
        self.assertIsNone(review[keys['single-part']]['correct'])
        self.assertIsNone(review[keys['single-part']]['correct_options'])

    def test_no_submission_sidecar_records_status_without_grading(self):
        doc = {
            'schema_version': 'quiz-feedback-v1',
            'source': 'coursera_attempt_review',
            'fetched_at': '2026-12-21T00:00:00Z',
            'course_id': 'course-quiz-id',
            'item_id': 'quiz-1',
            'quiz_slug': 'quiz-one',
            'content_type': 'ungradedAssignment',
            'feedback_status': 'no_submission',
            'feedback_id': '',
            'submission_id': '',
            'attempt_id': '',
            'outcome': None,
            'questions': [],
            'verified_question_count': 0,
            'unknown_question_count': 0,
        }
        self._import(doc)
        client = self._client()
        _lesson_id, _quiz_id, quiz = self._quiz_bundle(client)
        self.assertFalse(quiz['grading_available'])
        self.assertEqual(quiz['grading_mode'], 'ungraded')
        self.assertEqual(quiz['grading_source'], '')
        self.assertTrue(quiz['official_feedback']['imported'])
        self.assertFalse(quiz['official_feedback']['available'])
        self.assertEqual(quiz['official_feedback']['status'], 'no_submission')
        self.assertTrue(any('no_submission' in w for w in quiz['warnings']))

    def test_embedded_feedback_part_ids_match_after_an_overview_question(self):
        html = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Official Feedback Quiz</title></head>
<body>
<div class="quiz-instructions"><p>Answer all questions.</p></div>
<div class="quiz-question"><div class="quiz-prompt"><h3>Overview</h3><p>Quiz overview.</p></div></div>
<div class="quiz-question"><div class="quiz-prompt"><p>Which option is correct?</p></div>
<ul class="quiz-options">
<li><input name="autoGradableResponseId~response-one" type="radio"/> <div class="quiz-option-text"><p>First</p></div></li>
<li><input name="autoGradableResponseId~response-one" type="radio"/> <div class="quiz-option-text"><p>Second</p></div></li>
<li><input name="autoGradableResponseId~response-one" type="radio"/> <div class="quiz-option-text"><p>Third</p></div></li>
</ul></div>
<div class="quiz-question"><div class="quiz-prompt"><p>Select all that apply.</p></div>
<ul class="quiz-options">
<li><input name="autoGradableResponseId~response-two" type="checkbox"/> <div class="quiz-option-text"><p>Alpha</p></div></li>
<li><input name="autoGradableResponseId~response-two" type="checkbox"/> <div class="quiz-option-text"><p>Beta</p></div></li>
<li><input name="autoGradableResponseId~response-two" type="checkbox"/> <div class="quiz-option-text"><p>Gamma</p></div></li>
</ul></div>
</body></html>
"""
        doc = _document(
            [
                _question(
                    'autoGradableElementId~single@4!~SUBMITTER_VIEW_EVALUATION!~response-one',
                    'single_choice',
                    options=[
                        _option(1, 'A', 'First'),
                        _option(2, 'B', 'Second'),
                        _option(3, 'C', 'Third'),
                    ],
                    selected_option_ids=['B'],
                    correct_option_ids=['B'],
                    answer_status='verified',
                    correctness='CORRECT',
                    part_position=1,
                ),
                _question(
                    'autoGradableElementId~multi@4!~SUBMITTER_VIEW_EVALUATION!~response-two',
                    'multiple_choice',
                    question_type='Submission_GradedCheckboxQuestion',
                    options=[
                        _option(1, 'X', 'Alpha'),
                        _option(2, 'Y', 'Beta'),
                        _option(3, 'Z', 'Gamma'),
                    ],
                    selected_option_ids=['X', 'Y'],
                    correct_option_ids=['X', 'Z'],
                    answer_status='verified',
                    correctness='INCORRECT',
                    part_position=2,
                ),
            ],
            feedback_id='feedback-embedded',
            submission_id='submission-embedded',
        )
        stats, _course, quiz_dir = self._import(doc)
        (quiz_dir / '01@quiz-one.html').write_text(html, encoding='utf-8')
        with support.session() as db:
            stats = importer.import_library(db, self.root)
            snapshot = db.query(QuizFeedbackSnapshot).order_by(QuizFeedbackSnapshot.id.desc()).first()
            self.assertEqual(stats.quiz_questions, 3)
            self.assertEqual(snapshot.verified_question_count, 2)
            self.assertEqual(snapshot.total_question_count, 2)

        client = self._client()
        _lesson_id, quiz_id, quiz = self._quiz_bundle(client)
        self.assertEqual(quiz['grading_mode'], 'coursera-partial')
        self.assertEqual(quiz['official_feedback']['verified_questions'], 2)
        self.assertTrue(any('2 of 3 questions' in w for w in quiz['warnings']))
        keys = {q['source_id'] or 'text': q['key'] for q in quiz['questions']}
        attempt = client.post(f'/api/quizzes/{quiz_id}/attempts', json={}).json()
        body = client.post(
            f'/api/quizzes/attempts/{attempt["id"]}/submit',
            json={
                'answers': {
                    keys['text']: 'overview answer',
                    keys['autoGradableResponseId~response-one']: 'opt-2',
                    keys['autoGradableResponseId~response-two']: ['opt-1', 'opt-3'],
                }
            },
        ).json()
        self.assertFalse(body['graded'])
        self.assertIsNone(body['score'])
        review = {item['question_key']: item for item in body['review']}
        single = review[keys['autoGradableResponseId~response-one']]
        self.assertTrue(single['graded'])
        self.assertTrue(single['correct'])
        self.assertEqual(single['correct_options'], ['opt-2'])
        multiple = review[keys['autoGradableResponseId~response-two']]
        self.assertTrue(multiple['graded'])
        self.assertTrue(multiple['correct'])
        self.assertEqual(multiple['correct_options'], ['opt-1', 'opt-3'])
        overview = review[keys['text']]
        self.assertFalse(overview['graded'])
        self.assertEqual(overview['answer_status'], 'unknown')

    def test_option_count_mismatch_keeps_answer_unknown(self):
        doc = _document(
            [
                _question(
                    'single-part',
                    'single_choice',
                    options=[_option(1, '1', 'First')],
                    selected_option_ids=['1'],
                    correct_option_ids=['1'],
                    answer_status='verified',
                    part_position=1,
                )
            ],
            feedback_id='feedback-mismatch',
            submission_id='submission-mismatch',
        )
        self._import(doc)
        with support.session() as db:
            snapshot = db.query(QuizFeedbackSnapshot).one()
            self.assertEqual(snapshot.verified_question_count, 0)
            row = (
                db.query(QuizFeedbackQuestion)
                .filter_by(snapshot_id=snapshot.id)
                .one()
            )
            self.assertEqual(row.answer_status, 'unknown')
            self.assertEqual(json.loads(row.correct_options_json), [])


if __name__ == '__main__':
    unittest.main()

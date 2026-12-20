from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.backend import support  # noqa: I001  (must run before app imports to isolate the DB)

from app.models import Lesson, Quiz, QuizAttempt, QuizOption, QuizQuestion
from app.services import importer, quizzes

QUIZ_TITLE = 'Readiness Quiz'
SINGLE_NAME = 'autoGradableResponseId~single'
MULTI_NAME = 'autoGradableResponseId~multi'
UNGRADED_FRAGMENT = 'Official answer key'


def _quiz_html(extra_question: str = '') -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>{QUIZ_TITLE}</title>
<script>window.bad = true;</script></head>
<body>
<div class="quiz-instructions"><p>Answer in your own words.</p></div>
<div class="quiz-question"><div class="quiz-prompt">
<p>Explain the difference between <strong>mutable</strong> and immutable values.</p>
<img src="diagram.png" alt="Diagram"><img src="https://example.com/remote.png" alt="Remote">
<script>window.bad = true;</script>
</div></div>
<div class="quiz-question"><div class="quiz-prompt"><p>Which option is correct?</p></div>
<ul class="quiz-options">
<li><input name="{SINGLE_NAME}" type="radio"/> <div class="quiz-option-text"><p>First option</p></div></li>
<li><input name="{SINGLE_NAME}" type="radio"/> <div class="quiz-option-text"><p>Second option</p></div></li>
</ul></div>
<div class="quiz-question"><div class="quiz-prompt"><p>Select all that apply.</p></div>
<ul class="quiz-options">
<li><input name="{MULTI_NAME}" type="checkbox"/> <div class="quiz-option-text"><p>Alpha</p></div></li>
<li><input name="{MULTI_NAME}" type="checkbox"/> <div class="quiz-option-text"><p>Beta</p></div></li>
</ul></div>
<div class="quiz-question"><div class="quiz-prompt"><p>How many items are listed? Give a number.</p></div></div>
{extra_question}
</body></html>
"""


def _make_quiz_course(root: Path, html: str | None = None) -> Path:
    course = root / 'quiz-course'
    cache = course / '.cache'
    cache.mkdir(parents=True, exist_ok=True)
    crawl = {
        'type': 'Course',
        'id': 'course-quiz-id',
        'name': 'Quiz Course',
        'slug': 'quiz-course',
        'modules': [
            {
                'id': 'module-1',
                'name': 'Module One',
                'slug': 'module-one',
                'lessons': [
                    {
                        'id': 'lesson-1',
                        'name': 'Group One',
                        'slug': 'group-one',
                        'items': [
                            {
                                'type': 'Quiz',
                                'id': 'quiz-1',
                                'name': 'Quiz One',
                                'slug': 'quiz-one',
                            },
                            {
                                'type': 'Supplement',
                                'id': 'read-1',
                                'name': 'Reading One',
                                'slug': 'reading-one',
                            },
                        ],
                    }
                ],
            }
        ],
    }
    (cache / 'crawl.json').write_text(json.dumps(crawl), encoding='utf-8')
    quiz_dir = course / '01@module-one' / '01@group-one' / '01@quiz-one'
    quiz_dir.mkdir(parents=True)
    (quiz_dir / '01@quiz-one.html').write_text(html or _quiz_html(), encoding='utf-8')
    (quiz_dir / 'diagram.png').write_bytes(b'\x89PNG\r\n\x1a\n' + b'\x00' * 16)
    reading_dir = course / '01@module-one' / '01@group-one' / '02@reading-one'
    reading_dir.mkdir(parents=True)
    (reading_dir / '01@reading-one.html').write_text(
        '<html><body><h1>Reading</h1><p>Plain reading page.</p></body></html>',
        encoding='utf-8',
    )
    return course


class QuizParsingTests(unittest.TestCase):
    def _course_dir(self, html: str = _quiz_html()) -> tuple[Path, Path]:
        root = Path(tempfile.mkdtemp(prefix='quiz-parse-'))
        course = root / 'course'
        quiz_dir = course / '01@module' / '01@lesson' / '01@quiz'
        quiz_dir.mkdir(parents=True)
        html_path = quiz_dir / '01@quiz.html'
        html_path.write_text(html, encoding='utf-8')
        (quiz_dir / 'diagram.png').write_bytes(b'\x89PNG\r\n\x1a\n')
        return course, html_path

    def test_detect_quiz_requires_question_blocks(self):
        self.assertFalse(quizzes.detect_quiz(''))
        self.assertFalse(quizzes.detect_quiz('<html><body><h1>Reading</h1></body></html>'))
        self.assertTrue(quizzes.detect_quiz(_quiz_html()))

    def test_parse_real_format_preserves_prompts_options_and_types(self):
        course, html_path = self._course_dir()
        parsed = quizzes.parse_quiz_html(
            html_path.read_text(encoding='utf-8'),
            course_dir=course,
            html_path=html_path,
            fallback_title='Fallback title',
        )
        self.assertEqual(parsed.title, QUIZ_TITLE)
        self.assertEqual(parsed.description_html, '<p>Answer in your own words.</p>')
        self.assertEqual(len(parsed.questions), 4)
        types = [question.question_type for question in parsed.questions]
        self.assertEqual(types, ['text', 'single_choice', 'multiple_choice', 'text'])
        self.assertEqual([question.position for question in parsed.questions], [1, 2, 3, 4])

        single = parsed.questions[1]
        self.assertEqual(single.key, SINGLE_NAME)
        self.assertEqual([option.key for option in single.options], ['opt-1', 'opt-2'])
        self.assertEqual(single.options[1].text_html, '<p>Second option</p>')

        multi = parsed.questions[2]
        self.assertEqual(multi.key, MULTI_NAME)
        self.assertEqual([option.input_type for option in multi.options], ['checkbox', 'checkbox'])

        text = parsed.questions[0]
        self.assertNotIn('<script', text.prompt_html.lower())
        self.assertIn('<img', text.prompt_html)
        self.assertIn(
            '/api/library/courses/%s/asset/' % quizzes.COURSE_PLACEHOLDER,
            text.prompt_html,
        )
        self.assertIn('data-remote="blocked"', text.prompt_html)
        self.assertNotIn('https://example.com/remote.png', text.prompt_html)
        self.assertNotIn('<input', text.prompt_html.lower())

    def test_parse_requires_prompt_text_and_warns_on_unsupported_choice(self):
        course, html_path = self._course_dir(
            '<div class="quiz-question"><div class="quiz-prompt"><p>Pick</p></div>'
            '<ul class="quiz-options"><li><input type="text"/>'
            '<div class="quiz-option-text"><p>Typed</p></div></li></ul></div>'
            '<div class="quiz-question"><div class="quiz-prompt"></div></div>'
        )
        parsed = quizzes.parse_quiz_html(
            html_path.read_text(encoding='utf-8'),
            course_dir=course,
            html_path=html_path,
        )
        self.assertEqual(len(parsed.questions), 1)
        self.assertEqual(parsed.questions[0].question_type, 'unknown')
        self.assertEqual(parsed.questions[0].position, 1)
        self.assertTrue(any('unsupported choice input' in warning for warning in parsed.warnings))
        self.assertTrue(any('no prompt text' in warning for warning in parsed.warnings))

    def test_quiz_with_no_questions_warns(self):
        course, html_path = self._course_dir(
            '<div class="quiz-question"><div class="quiz-prompt"></div></div>'
        )
        parsed = quizzes.parse_quiz_html(
            html_path.read_text(encoding='utf-8'),
            course_dir=course,
            html_path=html_path,
        )
        self.assertEqual(parsed.questions, [])
        self.assertTrue(any('no prompt text' in warning for warning in parsed.warnings))
        self.assertTrue(any('No usable questions' in warning for warning in parsed.warnings))


class QuizImportAndApiTests(unittest.TestCase):
    def setUp(self):
        support.reset_database()
        self.root = Path(tempfile.mkdtemp(prefix='quiz-api-'))
        self.course_dir = _make_quiz_course(self.root)
        with support.session() as db:
            self.stats = importer.import_library(db, self.root)
        with support.session() as db:
            self.quiz_lesson_id = db.query(Lesson).filter(Lesson.title == 'Quiz One').one().id
            self.reading_lesson_id = db.query(Lesson).filter(Lesson.title == 'Reading One').one().id
            self.quiz_id = db.query(Quiz).one().id
            self.course_id = db.query(Quiz).one().lesson.module.course_id

    def _client(self):
        from fastapi.testclient import TestClient
        from app.main import create_app

        return TestClient(create_app())

    def _quiz_payload(self, client) -> dict:
        response = client.get(f'/api/quizzes/lesson/{self.quiz_lesson_id}')
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_import_creates_normalized_quiz_and_lesson_flag(self):
        self.assertEqual(self.stats.quizzes, 1)
        self.assertEqual(self.stats.quiz_questions, 4)
        with support.session() as db:
            quiz = db.query(Quiz).filter_by(lesson_id=self.quiz_lesson_id).one()
            self.assertEqual(quiz.title, QUIZ_TITLE)
            self.assertEqual(quiz.source_format, quizzes.SOURCE_FORMAT)
            self.assertEqual(quiz.format_version, quizzes.FORMAT_VERSION)
            self.assertFalse(quiz.grading_available)
            self.assertEqual(quiz.grading_mode, 'ungraded')
            self.assertEqual(
                [q.question_type for q in quiz.questions],
                ['text', 'single_choice', 'multiple_choice', 'text'],
            )
            self.assertEqual(
                [o.option_key for o in quiz.questions[1].options], ['opt-1', 'opt-2']
            )
            quiz_lesson = db.get(Lesson, self.quiz_lesson_id)
            self.assertTrue(quiz_lesson.available)
        client = self._client()
        lesson = client.get(f'/api/library/lessons/{self.quiz_lesson_id}').json()
        self.assertTrue(lesson['has_quiz'])
        reading = client.get(f'/api/library/lessons/{self.reading_lesson_id}').json()
        self.assertFalse(reading['has_quiz'])
        self.assertEqual(client.get(f'/api/quizzes/lesson/{self.reading_lesson_id}').status_code, 404)
        self.assertEqual(client.get('/api/quizzes/lesson/99999').status_code, 404)

    def test_quiz_response_is_ungraded_rewrites_assets_and_uses_relative_source(self):
        client = self._client()
        body = self._quiz_payload(client)
        self.assertEqual(body['id'], self.quiz_id)
        self.assertEqual(body['lesson_id'], self.quiz_lesson_id)
        self.assertEqual(body['course_id'], self.course_id)
        self.assertEqual(body['question_count'], 4)
        self.assertFalse(body['grading_available'])
        self.assertEqual(body['grading_mode'], 'ungraded')
        self.assertTrue(any(UNGRADED_FRAGMENT in warning for warning in body['warnings']))
        self.assertNotIn(quizzes.COURSE_PLACEHOLDER, body['description_html'])
        self.assertNotIn('C:', body['source_file'])
        self.assertTrue(body['source_file'].endswith('01@quiz-one.html'))
        self.assertNotIn(quizzes.COURSE_PLACEHOLDER, json.dumps(body['questions']))
        prompt = body['questions'][0]['prompt_html']
        self.assertNotIn('<script', prompt.lower())
        self.assertIn(f'/api/library/courses/{self.course_id}/asset/', prompt)
        import re

        asset_url = re.search(r'src="([^"]+diagram\.png)"', prompt)
        self.assertIsNotNone(asset_url)
        asset = client.get(asset_url.group(1))
        self.assertEqual(asset.status_code, 200)
        self.assertEqual(asset.headers['content-type'], 'image/png')
        self.assertEqual(len(body['questions'][1]['options']), 2)
        self.assertNotIn('correct_options', json.dumps(body['questions']))

    def test_attempt_lifecycle_is_ungraded_and_never_invents_answers(self):
        client = self._client()
        quiz = self._quiz_payload(client)
        keys = {q['question_type'] + str(q['position']): q['key'] for q in quiz['questions']}
        text_key = keys['text1']
        single_key = keys['single_choice2']
        multi_key = keys['multiple_choice3']
        numeric_key = keys['text4']

        created = client.post(
            f'/api/quizzes/{self.quiz_id}/attempts', json={'user': 'local', 'retry': False}
        )
        self.assertEqual(created.status_code, 200)
        attempt = created.json()
        attempt_id = attempt['id']
        self.assertEqual(attempt['status'], 'in_progress')
        self.assertIsNone(attempt['review'])
        self.assertFalse(attempt['graded'])

        resumed = client.post(
            f'/api/quizzes/{self.quiz_id}/attempts', json={'user': 'local', 'retry': False}
        )
        self.assertEqual(resumed.json()['id'], attempt_id)

        draft = client.put(
            f'/api/quizzes/attempts/{attempt_id}/answers',
            json={
                'user': 'local',
                'answers': {
                    text_key: 'My draft explanation',
                    single_key: 'opt-2',
                    multi_key: ['opt-1', 'opt-2'],
                    numeric_key: '3.14',
                },
            },
        )
        self.assertEqual(draft.status_code, 200)
        self.assertEqual(draft.json()['answers'][single_key], 'opt-2')
        self.assertEqual(draft.json()['answers'][multi_key], ['opt-1', 'opt-2'])

        submitted = client.post(f'/api/quizzes/attempts/{attempt_id}/submit', json={'user': 'local'})
        self.assertEqual(submitted.status_code, 200)
        result = submitted.json()
        self.assertEqual(result['status'], 'submitted')
        self.assertFalse(result['graded'])
        self.assertIsNone(result['score'])
        self.assertIsNone(result['max_score'])
        self.assertIsNotNone(result['submitted_at'])
        self.assertEqual(len(result['review']), 4)
        for item in result['review']:
            self.assertFalse(item['graded'])
            self.assertIsNone(item['correct'])
            self.assertIsNone(item['earned'])
            self.assertIsNone(item['correct_options'])
            self.assertIsNone(item['accepted_answers'])
            self.assertEqual(item['explanation_html'], '')
        self.assertEqual(result['answers'][text_key], 'My draft explanation')

        self.assertEqual(
            client.post(f'/api/quizzes/attempts/{attempt_id}/submit', json={'user': 'local'}).status_code,
            409,
        )
        self.assertEqual(
            client.put(
                f'/api/quizzes/attempts/{attempt_id}/answers',
                json={'user': 'local', 'answers': {}},
            ).status_code,
            409,
        )

        detail = client.get(f'/api/quizzes/attempts/{attempt_id}')
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()['status'], 'submitted')
        listed = client.get(f'/api/quizzes/{self.quiz_id}/attempts', params={'user': 'local'})
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([item['id'] for item in listed.json()], [attempt_id])

        retry = client.post(
            f'/api/quizzes/{self.quiz_id}/attempts', json={'user': 'local', 'retry': True}
        )
        self.assertEqual(retry.status_code, 200)
        self.assertNotEqual(retry.json()['id'], attempt_id)
        self.assertEqual(retry.json()['status'], 'in_progress')
        history = client.get(f'/api/quizzes/{self.quiz_id}/attempts', params={'user': 'local'}).json()
        self.assertEqual(len(history), 2)
        self.assertEqual(history[1]['status'], 'submitted')

    def test_answer_validation_rejects_bad_payloads(self):
        client = self._client()
        quiz = self._quiz_payload(client)
        single_key = next(q['key'] for q in quiz['questions'] if q['question_type'] == 'single_choice')
        multi_key = next(q['key'] for q in quiz['questions'] if q['question_type'] == 'multiple_choice')
        attempt = client.post(f'/api/quizzes/{self.quiz_id}/attempts', json={}).json()
        attempt_id = attempt['id']

        unknown = client.put(
            f'/api/quizzes/attempts/{attempt_id}/answers',
            json={'answers': {'missing-key': 'x'}},
        )
        self.assertEqual(unknown.status_code, 400)
        self.assertIn('Unknown question key', unknown.json()['detail'])

        bad_option = client.put(
            f'/api/quizzes/attempts/{attempt_id}/answers',
            json={'answers': {single_key: 'opt-99'}},
        )
        self.assertEqual(bad_option.status_code, 400)
        self.assertIn('Invalid option', bad_option.json()['detail'])

        wrong_type = client.put(
            f'/api/quizzes/attempts/{attempt_id}/answers',
            json={'answers': {multi_key: 'opt-1'}},
        )
        self.assertEqual(wrong_type.status_code, 400)

        bad_multi = client.put(
            f'/api/quizzes/attempts/{attempt_id}/answers',
            json={'answers': {multi_key: ['opt-1', 'nope']}},
        )
        self.assertEqual(bad_multi.status_code, 400)

        wrong_user = client.put(
            f'/api/quizzes/attempts/{attempt_id}/answers',
            json={'user': 'someone-else', 'answers': {single_key: 'opt-1'}},
        )
        self.assertEqual(wrong_user.status_code, 403)

        submit_wrong_user = client.post(
            f'/api/quizzes/attempts/{attempt_id}/submit',
            json={'user': 'someone-else', 'answers': {}},
        )
        self.assertEqual(submit_wrong_user.status_code, 403)

        bad_submit = client.post(
            f'/api/quizzes/attempts/{attempt_id}/submit',
            json={'answers': {single_key: 'opt-99'}},
        )
        self.assertEqual(bad_submit.status_code, 400)
        self.assertEqual(client.get('/api/quizzes/attempts/99999').status_code, 404)

    def test_local_answer_metadata_enables_local_deterministic_grading(self):
        with support.session() as db:
            questions = (
                db.query(QuizQuestion)
                .filter_by(quiz_id=self.quiz_id)
                .order_by(QuizQuestion.position)
                .all()
            )
            questions[0].accepted_answers_json = json.dumps(['State the difference.'])
            questions[0].explanation_html = '<p>Local note.</p>'
            questions[1].correct_options_json = json.dumps(['opt-2'])
            questions[2].correct_options_json = json.dumps(['opt-1', 'opt-2'])
            questions[3].accepted_answers_json = json.dumps(['3.14'])
            questions[3].numeric_tolerance = 0.01
            db.commit()

        client = self._client()
        quiz = self._quiz_payload(client)
        self.assertTrue(quiz['grading_available'])
        self.assertEqual(quiz['grading_mode'], 'local-deterministic')
        text_key = quiz['questions'][0]['key']
        single_key = quiz['questions'][1]['key']
        multi_key = quiz['questions'][2]['key']
        numeric_key = quiz['questions'][3]['key']

        attempt = client.post(f'/api/quizzes/{self.quiz_id}/attempts', json={}).json()
        submitted = client.post(
            f'/api/quizzes/attempts/{attempt["id"]}/submit',
            json={
                'answers': {
                    text_key: '  state THE difference. ',
                    single_key: 'opt-2',
                    multi_key: ['opt-1'],
                    numeric_key: '3.141',
                }
            },
        )
        self.assertEqual(submitted.status_code, 200)
        body = submitted.json()
        self.assertTrue(body['graded'])
        self.assertAlmostEqual(body['score'], 3.5)
        self.assertAlmostEqual(body['max_score'], 4.0)
        review = {item['question_key']: item for item in body['review']}
        self.assertTrue(review[text_key]['correct'])
        self.assertEqual(review[text_key]['explanation_html'], '<p>Local note.</p>')
        self.assertEqual(review[single_key]['correct_options'], ['opt-2'])
        self.assertTrue(review[single_key]['correct'])
        self.assertFalse(review[multi_key]['correct'])
        self.assertAlmostEqual(review[multi_key]['earned'], 0.5)
        self.assertEqual(review[numeric_key]['accepted_answers'], ['3.14'])
        self.assertTrue(review[numeric_key]['correct'])

        # Wrong selections earn zero for grading; unanswered text is also zero.
        second = client.post(f'/api/quizzes/{self.quiz_id}/attempts', json={'retry': True}).json()
        wrong = client.post(
            f'/api/quizzes/attempts/{second["id"]}/submit',
            json={
                'answers': {
                    single_key: 'opt-1',
                    numeric_key: '2',
                }
            },
        )
        self.assertEqual(wrong.status_code, 200)
        self.assertEqual(wrong.json()['score'], 0.0)
        self.assertFalse(wrong.json()['review'][1]['correct'])
        self.assertFalse(wrong.json()['review'][3]['correct'])

    def test_partial_local_metadata_keeps_quiz_ungraded(self):
        with support.session() as db:
            question = (
                db.query(QuizQuestion)
                .filter_by(quiz_id=self.quiz_id)
                .order_by(QuizQuestion.position)
                .first()
            )
            question.accepted_answers_json = json.dumps(['Answer'])
            db.commit()
        client = self._client()
        quiz = self._quiz_payload(client)
        self.assertFalse(quiz['grading_available'])
        self.assertEqual(quiz['grading_mode'], 'ungraded')
        attempt = client.post(f'/api/quizzes/{self.quiz_id}/attempts', json={}).json()
        submitted = client.post(
            f'/api/quizzes/attempts/{attempt["id"]}/submit',
            json={'answers': {quiz['questions'][0]['key']: 'Answer'}},
        ).json()
        self.assertFalse(submitted['graded'])
        self.assertIsNone(submitted['score'])


class QuizRescanTests(unittest.TestCase):
    def setUp(self):
        support.reset_database()
        self.root = Path(tempfile.mkdtemp(prefix='quiz-rescan-'))
        self.course_dir = _make_quiz_course(self.root)
        with support.session() as db:
            importer.import_library(db, self.root)

    def _ids(self) -> tuple[int, int, list[int]]:
        with support.session() as db:
            quiz = db.query(Quiz).one()
            question_ids = [
                question.id
                for question in db.query(QuizQuestion)
                .filter_by(quiz_id=quiz.id)
                .order_by(QuizQuestion.id)
                .all()
            ]
            return quiz.id, quiz.lesson_id, question_ids

    def test_rescan_preserves_quiz_and_attempts_when_source_unchanged(self):
        quiz_id, lesson_id, question_ids = self._ids()
        with support.session() as db:
            db.add(
                QuizAttempt(
                    quiz_id=quiz_id,
                    user_key='local',
                    status='in_progress',
                    answers_json='{}',
                )
            )
            db.commit()
        with support.session() as db:
            stats = importer.import_library(db, self.root)
        self.assertEqual(stats.quizzes, 1)
        self.assertEqual(stats.quiz_questions, 4)
        again_id, again_lesson_id, again_questions = self._ids()
        self.assertEqual(again_id, quiz_id)
        self.assertEqual(again_lesson_id, lesson_id)
        self.assertEqual(again_questions, question_ids)
        with support.session() as db:
            self.assertEqual(db.query(QuizAttempt).count(), 1)

    def test_changed_source_rebuilds_questions_and_keeps_attempts(self):
        quiz_id, _lesson_id, question_ids = self._ids()
        with support.session() as db:
            db.add(QuizAttempt(quiz_id=quiz_id, user_key='local', status='submitted', answers_json='{}'))
            db.commit()
        quiz_dir = self.course_dir / '01@module-one' / '01@group-one' / '01@quiz-one'
        extra = (
            '<div class="quiz-question"><div class="quiz-prompt"><p>New question</p></div></div>'
        )
        (quiz_dir / '01@quiz-one.html').write_text(_quiz_html(extra_question=extra), encoding='utf-8')
        with support.session() as db:
            stats = importer.import_library(db, self.root)
        self.assertEqual(stats.quizzes, 1)
        self.assertEqual(stats.quiz_questions, 5)
        again_id, _lesson_id, again_questions = self._ids()
        self.assertEqual(again_id, quiz_id)
        self.assertEqual(len(again_questions), 5)
        self.assertNotEqual(again_questions, question_ids)
        with support.session() as db:
            self.assertEqual(db.query(QuizAttempt).count(), 1)
            self.assertEqual(
                db.query(QuizQuestion).filter_by(quiz_id=quiz_id).count(), 5
            )

    def test_source_without_quiz_format_removes_normalized_quiz(self):
        quiz_id, lesson_id, _question_ids = self._ids()
        with support.session() as db:
            db.add(QuizAttempt(quiz_id=quiz_id, user_key='local', status='submitted', answers_json='{}'))
            db.commit()
        quiz_dir = self.course_dir / '01@module-one' / '01@group-one' / '01@quiz-one'
        (quiz_dir / '01@quiz-one.html').write_text(
            '<html><body><h1>Plain page</h1></body></html>', encoding='utf-8'
        )
        with support.session() as db:
            stats = importer.import_library(db, self.root)
        self.assertEqual(stats.quizzes, 0)
        self.assertEqual(stats.quiz_questions, 0)
        with support.session() as db:
            self.assertIsNone(db.query(Quiz).first())
            self.assertEqual(db.query(QuizQuestion).count(), 0)
            self.assertEqual(db.query(QuizOption).count(), 0)
            self.assertEqual(db.query(QuizAttempt).count(), 0)
            lesson = db.get(Lesson, lesson_id)
            self.assertEqual(lesson.lesson_type, 'reading')
        from fastapi.testclient import TestClient
        from app.main import create_app

        client = TestClient(create_app())
        self.assertFalse(client.get(f'/api/library/lessons/{lesson_id}').json()['has_quiz'])
        self.assertEqual(client.get(f'/api/quizzes/lesson/{lesson_id}').status_code, 404)


if __name__ == '__main__':
    unittest.main()

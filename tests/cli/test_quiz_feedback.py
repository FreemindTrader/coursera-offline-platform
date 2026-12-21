import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from dl_coursera import quiz_feedback as qf

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(REPO, 'src', 'dl_coursera_run.py')


def _single_part(
    *,
    chosen='2',
    correctness='CORRECT',
    score=1,
    max_score=1,
    feedback_html='<p>Because option two.</p>',
    feedback_id='fb-1',
):
    return {
        '__typename': 'Submission_GradedMultipleChoiceQuestion',
        'partId': 'part-single',
        'feedback': {
            'correctness': correctness,
            'feedback': {
                'cmlValue': '<co-content><text>Because option two.</text></co-content>',
                'htmlWithMetadata': {'html': feedback_html},
            },
            'autoGradedFeedbackOutcome': {'score': score, 'maxScore': max_score},
        },
        'multipleChoiceResponse': {'chosen': chosen},
        'questionSchema': {
            'options': [
                {
                    'optionId': '1',
                    'display': {'cmlValue': '<co-content><text>First</text></co-content>'},
                },
                {
                    'optionId': '2',
                    'display': {'cmlValue': '<co-content><text>Second</text></co-content>'},
                },
            ]
        },
    }


def _checkbox_part():
    return {
        '__typename': 'Submission_GradedCheckboxQuestion',
        'partId': 'part-multi',
        'feedback': {
            'correctness': 'INCORRECT',
            'feedback': {'cmlValue': '<co-content><text></text></co-content>'},
            'autoGradedFeedbackOutcome': {'score': 0.5, 'maxScore': 1},
        },
        'checkboxResponse': {'chosen': ['opt-b']},
        'questionSchema': {
            'options': [
                {
                    'optionId': 'opt-a',
                    'correctlyAnswered': False,
                    'display': {'cmlValue': '<co-content><text>Alpha</text></co-content>'},
                    'feedback': {'cmlValue': '<co-content><text>A is not right.</text></co-content>'},
                },
                {
                    'optionId': 'opt-b',
                    'correctlyAnswered': True,
                    'display': {'cmlValue': '<co-content><text>Beta</text></co-content>'},
                    'feedback': {'cmlValue': '<co-content><text>B is right.</text></co-content>'},
                },
            ]
        },
    }


def _text_exact_part():
    return {
        '__typename': 'Submission_GradedTextExactMatchQuestion',
        'partId': 'part-text',
        'feedback': {
            'correctness': 'CORRECT',
            'feedback': {'cmlValue': '<co-content><text></text></co-content>'},
            'autoGradedFeedbackOutcome': {'score': 1, 'maxScore': 1},
        },
        'textExactMatchResponse': {'answer': '42'},
        'questionSchema': {
            'correctAnswers': [{'answer': '42', 'id': 'answer-42'}],
            'prompt': {'cmlValue': '<co-content><text>How many?</text></co-content>'},
        },
    }


def _numeric_part():
    return {
        '__typename': 'Submission_GradedNumericQuestion',
        'partId': 'part-num',
        'feedback': {
            'correctness': 'INCORRECT',
            'feedback': {'cmlValue': '<co-content><text>Check units.</text></co-content>'},
            'autoGradedFeedbackOutcome': {'score': 0, 'maxScore': 1},
        },
        'numericResponse': {'answer': 3.14},
        'questionSchema': {'prompt': {'cmlValue': '<co-content><text>Pi?</text></co-content>'}},
    }


def _state(parts, *, outcome=None):
    return {
        '__typename': 'Submission_SubmissionState',
        'feedback': {
            'feedbackId': 'feedback-xyz',
            'outcome': outcome
            or {'latestScore': 2.5, 'highestScore': 2.5, 'maxScore': 4},
            'parts': parts,
        },
    }


def _course_archive(
    root: Path,
    *,
    slug='feedback-course',
    item_slug='quiz-one',
    item_id='quiz-1',
    course_id='course-1',
    extra_items=None,
):
    course = root / slug
    cache = course / '.cache'
    cache.mkdir(parents=True)
    crawl = {
        'type': 'Course',
        'id': course_id,
        'name': 'Feedback Course',
        'slug': slug,
        'modules': [
            {
                'id': 'module-1',
                'name': 'Module One',
                'slug': 'module-one',
                'lessons': [
                    {
                        'id': 'lesson-1',
                        'name': 'Lesson One',
                        'slug': 'lesson-one',
                        'items': [
                            {
                                'type': 'Quiz',
                                'id': item_id,
                                'name': 'Official Feedback Quiz',
                                'slug': item_slug,
                                'contentType': 'ungradedAssignment',
                            }
                        ]
                        + list(extra_items or []),
                    }
                ],
            }
        ],
    }
    (cache / 'crawl.json').write_text(json.dumps(crawl), encoding='utf-8')
    short = item_slug[:40]
    item_dir = course / '01@module-one' / '01@lesson-one' / ('01@' + short)
    item_dir.mkdir(parents=True)
    html_path = item_dir / ('01@' + short + '.html')
    html_path.write_text(
        '<html><body><div class="quiz-question"><div class="quiz-prompt">Q</div></div></body></html>',
        encoding='utf-8',
    )
    (item_dir / '01@video.mp4').write_bytes(b'fake-video-bytes')
    (course / 'resources').mkdir()
    (course / 'resources' / 'reading.txt').write_text('reading text', encoding='utf-8')
    return course, html_path


class FeedbackNormalizationTests(unittest.TestCase):
    def test_single_choice_correct_exposes_selected_option_as_verified(self):
        doc = qf.normalize_feedback(
            'course-1', 'quiz-1', _state([_single_part()]), quiz_slug='quiz-one',
            submission_id='sub-1',
        )
        self.assertEqual(doc['schema_version'], 'quiz-feedback-v1')
        self.assertEqual(doc['source'], 'coursera_attempt_review')
        self.assertEqual(doc['feedback_status'], 'graded')
        self.assertEqual(doc['feedback_id'], 'feedback-xyz')
        self.assertEqual(doc['submission_id'], 'sub-1')
        self.assertEqual(doc['attempt_id'], 'sub-1')
        self.assertEqual(doc['outcome']['latest_score'], 2.5)
        question = doc['questions'][0]
        self.assertEqual(question['kind'], 'single_choice')
        self.assertEqual(question['answer_status'], 'verified')
        self.assertEqual(question['selected_option_ids'], ['2'])
        self.assertEqual(question['correct_option_ids'], ['2'])
        self.assertEqual(question['feedback_text'], 'Because option two.')
        self.assertEqual(question['options'][0]['display_text'], 'First')
        self.assertEqual(question['options'][0]['correct'], None)
        self.assertEqual(doc['verified_question_count'], 1)

    def test_rejected_single_choice_never_proposes_another_correct_option(self):
        doc = qf.normalize_feedback(
            'course-1', 'quiz-1',
            _state([_single_part(chosen='1', correctness='INCORRECT', score=0, feedback_html='<p>Try again.</p>')]),
        )
        question = doc['questions'][0]
        self.assertEqual(question['correctness'], 'INCORRECT')
        self.assertEqual(question['selected_option_ids'], ['1'])
        self.assertEqual(question['correct_option_ids'], [])
        self.assertEqual(question['answer_status'], 'unknown')
        self.assertEqual(doc['verified_question_count'], 0)
        self.assertEqual(doc['unknown_question_count'], 1)
        self.assertEqual(doc['questions'][0]['feedback_text'], 'Try again.')

    def test_checkbox_uses_option_level_correctness_and_feedback(self):
        doc = qf.normalize_feedback('course-1', 'quiz-1', _state([_checkbox_part()]))
        question = doc['questions'][0]
        self.assertEqual(question['kind'], 'multiple_choice')
        self.assertEqual(question['answer_status'], 'verified')
        self.assertEqual(question['selected_option_ids'], ['opt-b'])
        self.assertEqual(question['correct_option_ids'], ['opt-b'])
        self.assertEqual(question['options'][0]['correct'], False)
        self.assertEqual(question['options'][1]['correct'], True)
        self.assertIn('B is right.', question['options'][1]['feedback_html'])
        self.assertEqual(question['score'], 0.5)

    def test_text_exact_match_exposes_verified_accepted_answers(self):
        doc = qf.normalize_feedback('course-1', 'quiz-1', _state([_text_exact_part()]))
        question = doc['questions'][0]
        self.assertEqual(question['kind'], 'text')
        self.assertEqual(question['answer_status'], 'verified')
        self.assertEqual(question['selected_answer'], '42')
        self.assertEqual(question['accepted_answers'], ['42'])
        self.assertEqual(question['accepted_answer_ids'], ['answer-42'])

    def test_numeric_and_other_types_remain_unknown_without_inventing_answers(self):
        doc = qf.normalize_feedback('course-1', 'quiz-1', _state([_numeric_part()]))
        question = doc['questions'][0]
        self.assertEqual(question['kind'], 'text')
        self.assertEqual(question['selected_answer'], '3.14')
        self.assertEqual(question['answer_status'], 'unknown')
        self.assertEqual(question['accepted_answers'], [])

    def test_option_truth_without_a_true_option_stays_unknown(self):
        part = _checkbox_part()
        for option in part['questionSchema']['options']:
            option['correctlyAnswered'] = False
        doc = qf.normalize_feedback('course-1', 'quiz-1', _state([part]))
        question = doc['questions'][0]
        self.assertEqual(question['kind'], 'multiple_choice')
        self.assertEqual(question['answer_status'], 'unknown')
        self.assertEqual(question['correct_option_ids'], [])
        self.assertEqual([opt['correct'] for opt in question['options']], [False, False])
        self.assertEqual(doc['verified_question_count'], 0)
        self.assertEqual(doc['unknown_question_count'], 1)

        single = _single_part(correctness='CORRECT')
        for option in single['questionSchema']['options']:
            option['correctlyAnswered'] = False
        doc = qf.normalize_feedback('course-1', 'quiz-1', _state([single]))
        self.assertEqual(doc['questions'][0]['answer_status'], 'unknown')
        self.assertEqual(doc['questions'][0]['correct_option_ids'], [])

    def test_missing_feedback_and_failure_are_explicit_statuses(self):
        no_submission = qf.normalize_feedback(
            'course-1', 'quiz-1', {'__typename': 'Submission_SubmissionState', 'feedback': None}
        )
        self.assertEqual(no_submission['feedback_status'], 'no_submission')
        self.assertEqual(no_submission['questions'], [])
        self.assertIsNone(no_submission['outcome'])

        failed = qf.normalize_feedback(
            'course-1', 'quiz-1', {'__typename': 'Submission_QueryStateFailure'}
        )
        self.assertEqual(failed['feedback_status'], 'unavailable')

        missing = qf.normalize_feedback('course-1', 'quiz-1', None)
        self.assertEqual(missing['feedback_status'], 'unavailable')

    def test_query_contains_official_feedback_fragments(self):
        for fragment in (
            'query AssignmentFeedback',
            'fragment GradedCheckboxQuestion',
            'fragment GradedMultipleChoiceQuestion',
            'fragment GradedTextExactMatchQuestion',
            'correctlyAnswered',
            'correctAnswers',
            'autoGradedFeedbackOutcome',
        ):
            self.assertIn(fragment, qf.GRAPHQL_ASSIGNMENT_FEEDBACK)

    def test_sidecar_roundtrip_and_atomic_write(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            html_path = Path(tmpdir) / '01@quiz.html'
            doc = qf.normalize_feedback('course-1', 'quiz-1', _state([_single_part()]))
            sidecar = qf.write_feedback_sidecar(html_path, doc)
            self.assertEqual(sidecar.name, '01@quiz.quiz-feedback.json')
            self.assertFalse((html_path.parent / '01@quiz.quiz-feedback.json.part').exists())
            loaded = qf.load_feedback_document(sidecar)
            self.assertEqual(loaded['feedback_status'], 'graded')
            self.assertFalse(qf.is_document_fully_verified(loaded) is False)
            wrong = Path(tmpdir) / 'wrong.json'
            wrong.write_text(json.dumps({'schema_version': 'other', 'questions': []}), encoding='utf-8')
            self.assertIsNone(qf.load_feedback_document(wrong))
            self.assertFalse(qf.is_document_fully_verified(qf.normalize_feedback('c', 'i', {'__typename': 'Submission_SubmissionState', 'feedback': None})))


class EnrichmentTests(unittest.TestCase):
    def test_long_item_slug_is_found_with_downloader_truncation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            long_slug = 'practice-quiz-with-a-very-long-slug-name-exceeding-limit'
            course, html_path = _course_archive(Path(tmpdir), item_slug=long_slug)
            found = qf.find_quiz_html(course, long_slug)
            self.assertEqual(found, html_path)

    def test_duplicate_quiz_slugs_in_different_lessons_get_distinct_sidecars(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            course = root / 'dup-course'
            cache = course / '.cache'
            cache.mkdir(parents=True)
            crawl = {
                'type': 'Course',
                'id': 'course-dup',
                'slug': 'dup-course',
                'modules': [
                    {
                        'slug': 'module-one',
                        'lessons': [
                            {
                                'slug': 'lesson-a',
                                'items': [
                                    {'type': 'Lecture', 'id': 'lec-1', 'slug': 'lecture-one'},
                                    {
                                        'type': 'Quiz',
                                        'id': 'quiz-a',
                                        'slug': 'case-study-quiz',
                                        'contentType': 'gradedAssignment',
                                    },
                                ],
                            },
                            {
                                'slug': 'lesson-b',
                                'items': [
                                    {
                                        'type': 'Quiz',
                                        'id': 'quiz-b',
                                        'slug': 'case-study-quiz',
                                        'contentType': 'gradedAssignment',
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        'slug': 'module-two',
                        'lessons': [
                            {
                                'slug': 'lesson-a',
                                'items': [
                                    {
                                        'type': 'Quiz',
                                        'id': 'quiz-c',
                                        'slug': 'case-study-quiz',
                                        'contentType': 'gradedAssignment',
                                    },
                                    {
                                        'type': 'Quiz',
                                        'id': 'quiz-d',
                                        'slug': 'case-study-quiz',
                                        'contentType': 'gradedAssignment',
                                    },
                                ],
                            }
                        ],
                    },
                ],
            }
            (cache / 'crawl.json').write_text(json.dumps(crawl), encoding='utf-8')
            html_paths = {
                'quiz-a': course / '01@module-one' / '01@lesson-a' / '02@case-study-quiz' / '01@case-study-quiz.html',
                'quiz-b': course / '01@module-one' / '02@lesson-b' / '01@case-study-quiz' / '01@case-study-quiz.html',
                'quiz-c': course / '02@module-two' / '01@lesson-a' / '01@case-study-quiz' / '01@case-study-quiz.html',
                'quiz-d': course / '02@module-two' / '01@lesson-a' / '02@case-study-quiz' / '01@case-study-quiz.html',
            }
            for html_path in html_paths.values():
                html_path.parent.mkdir(parents=True)
                html_path.write_text('<html></html>', encoding='utf-8')

            def fake_fetch(course_id, item_id, item, item_slug):
                return qf.normalize_feedback(course_id, item_id, _state([_single_part()]))

            report = qf.enrich_archive(root, 'dup-course', fetch=fake_fetch, log=lambda *_: None)
            self.assertEqual(report['summary']['quizzes_found'], 4)
            self.assertEqual(report['summary']['enriched'], 4)
            self.assertEqual(report['summary']['missing_html'], 0)
            self.assertEqual(len(report['items']), 4)
            for entry in report['items']:
                item_id = entry['item_id']
                expected_html = html_paths[item_id]
                self.assertEqual(course / entry['quiz_html'], expected_html)
                expected_sidecar = qf.feedback_path_for_html(expected_html)
                self.assertEqual(course / entry['sidecar'], expected_sidecar)
                document = qf.load_feedback_document(expected_sidecar)
                self.assertEqual(document['item_id'], item_id)
            self.assertEqual(
                len(list(course.rglob('*.quiz-feedback.json'))),
                4,
            )

    def test_quiz_slug_collision_within_one_lesson_uses_item_index(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            course = root / 'long-course'
            cache = course / '.cache'
            cache.mkdir(parents=True)
            first_slug = 'practice-quiz-shared-prefix-that-is-truncated-one'
            second_slug = 'practice-quiz-shared-prefix-that-is-truncated-two'
            self.assertEqual(first_slug[:40], second_slug[:40])
            crawl = {
                'type': 'Course',
                'id': 'course-long',
                'slug': 'long-course',
                'modules': [
                    {
                        'slug': 'module-one',
                        'lessons': [
                            {
                                'slug': 'lesson-a',
                                'items': [
                                    {'type': 'Quiz', 'id': 'quiz-one', 'slug': first_slug},
                                    {'type': 'Quiz', 'id': 'quiz-two', 'slug': second_slug},
                                ],
                            }
                        ],
                    }
                ],
            }
            (cache / 'crawl.json').write_text(json.dumps(crawl), encoding='utf-8')
            first_html = course / '01@module-one' / '01@lesson-a' / ('01@' + first_slug[:40]) / ('01@' + first_slug[:40] + '.html')
            second_html = course / '01@module-one' / '01@lesson-a' / ('02@' + second_slug[:40]) / ('01@' + second_slug[:40] + '.html')
            for html_path in (first_html, second_html):
                html_path.parent.mkdir(parents=True)
                html_path.write_text('<html></html>', encoding='utf-8')

            def fake_fetch(course_id, item_id, item, item_slug):
                return qf.normalize_feedback(course_id, item_id, _state([_single_part()]))

            report = qf.enrich_archive(root, 'long-course', fetch=fake_fetch, log=lambda *_: None)
            self.assertEqual(report['summary']['enriched'], 2)
            by_id = {entry['item_id']: course / entry['sidecar'] for entry in report['items']}
            self.assertEqual(by_id['quiz-one'], qf.feedback_path_for_html(first_html))
            self.assertEqual(by_id['quiz-two'], qf.feedback_path_for_html(second_html))
            self.assertEqual(qf.load_feedback_document(by_id['quiz-one'])['item_id'], 'quiz-one')
            self.assertEqual(qf.load_feedback_document(by_id['quiz-two'])['item_id'], 'quiz-two')

    def test_enrichment_writes_sidecar_and_report_without_touching_assets(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            course, html_path = _course_archive(root)
            video_before = next(course.rglob('01@video.mp4')).read_bytes()
            reading_before = next(course.rglob('reading.txt')).read_bytes()
            html_before = html_path.read_bytes()
            calls = []

            def fake_fetch(course_id, item_id, item, item_slug):
                calls.append((course_id, item_id, item_slug))
                return qf.normalize_feedback(
                    course_id,
                    item_id,
                    _state([_single_part(), _checkbox_part(), _text_exact_part(), _numeric_part()]),
                    quiz_slug=item_slug,
                    content_type=item.get('contentType') or '',
                    submission_id='sub-1',
                )

            report = qf.enrich_archive(root, 'feedback-course', fetch=fake_fetch, log=lambda *_: None)
            self.assertEqual(calls, [('course-1', 'quiz-1', 'quiz-one')])
            summary = report['summary']
            self.assertEqual(summary['quizzes_found'], 1)
            self.assertEqual(summary['enriched'], 1)
            self.assertEqual(summary['verified_questions'], 3)
            self.assertEqual(summary['unknown_questions'], 1)
            self.assertEqual(summary['errors'], 0)

            sidecar = qf.feedback_path_for_html(html_path)
            self.assertTrue(sidecar.is_file())
            loaded = qf.load_feedback_document(sidecar)
            self.assertEqual(loaded['feedback_id'], 'feedback-xyz')
            self.assertEqual(len(loaded['questions']), 4)
            self.assertEqual(
                [q['answer_status'] for q in loaded['questions']],
                ['verified', 'verified', 'verified', 'unknown'],
            )
            report_path = course / '.cache' / qf.REPORT_NAME
            self.assertTrue(report_path.is_file())
            saved_report = json.loads(report_path.read_text(encoding='utf-8'))
            self.assertEqual(saved_report['summary']['enriched'], 1)
            self.assertEqual(saved_report['items'][0]['action'], 'enriched')
            self.assertEqual(
                saved_report['items'][0]['sidecar'],
                qf._relative_to(course, sidecar),
            )
            # Existing assets and quiz HTML are byte-identical; no course re-download occurred.
            self.assertEqual(next(course.rglob('01@video.mp4')).read_bytes(), video_before)
            self.assertEqual(next(course.rglob('reading.txt')).read_bytes(), reading_before)
            self.assertEqual(html_path.read_bytes(), html_before)

    def test_fully_verified_quiz_is_skipped_on_next_enrichment_run(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _course, _html_path = _course_archive(root)
            calls = []

            def fake_fetch(course_id, item_id, item, item_slug):
                calls.append(item_id)
                return qf.normalize_feedback(
                    course_id, item_id, _state([_single_part(), _text_exact_part()])
                )

            qf.enrich_archive(root, 'feedback-course', fetch=fake_fetch, log=lambda *_: None)
            second = qf.enrich_archive(root, 'feedback-course', fetch=fake_fetch, log=lambda *_: None)
            self.assertEqual(calls, ['quiz-1'])
            self.assertEqual(second['summary']['skipped_verified'], 1)
            self.assertEqual(second['items'][0]['action'], 'skipped_verified')

    def test_partially_verified_quiz_is_checked_again(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _course, _html_path = _course_archive(root)
            calls = []

            def fake_fetch(course_id, item_id, item, item_slug):
                calls.append(item_id)
                return qf.normalize_feedback(
                    course_id,
                    item_id,
                    _state([_single_part(), _single_part(chosen='1', correctness='INCORRECT', score=0)]),
                )

            qf.enrich_archive(root, 'feedback-course', fetch=fake_fetch, log=lambda *_: None)
            qf.enrich_archive(root, 'feedback-course', fetch=fake_fetch, log=lambda *_: None)
            self.assertEqual(calls, ['quiz-1', 'quiz-1'])

    def test_no_submission_status_is_recorded_and_retried_later(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            course, html_path = _course_archive(root)
            calls = []

            def fake_fetch(course_id, item_id, item, item_slug):
                calls.append(item_id)
                return qf.normalize_feedback(
                    course_id, item_id, {'__typename': 'Submission_SubmissionState', 'feedback': None}
                )

            report = qf.enrich_archive(root, 'feedback-course', fetch=fake_fetch, log=lambda *_: None)
            self.assertEqual(report['summary']['no_submission'], 1)
            sidecar = qf.feedback_path_for_html(html_path)
            self.assertEqual(qf.load_feedback_document(sidecar)['feedback_status'], 'no_submission')
            second = qf.enrich_archive(root, 'feedback-course', fetch=fake_fetch, log=lambda *_: None)
            self.assertEqual(calls, ['quiz-1', 'quiz-1'])
            self.assertEqual(second['summary']['no_submission'], 1)
            self.assertEqual(len(list(course.rglob('*.quiz-feedback.json'))), 1)

    def test_fetch_error_is_reported_without_writing_sidecar(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            course, html_path = _course_archive(root)

            def failing_fetch(course_id, item_id, item, item_slug):
                raise RuntimeError('network down')

            report = qf.enrich_archive(root, 'feedback-course', fetch=failing_fetch, log=lambda *_: None)
            self.assertEqual(report['summary']['errors'], 1)
            self.assertEqual(report['items'][0]['action'], 'error')
            self.assertIn('network down', report['items'][0]['error'])
            self.assertFalse(qf.feedback_path_for_html(html_path).exists())
            self.assertTrue((course / '.cache' / qf.REPORT_NAME).is_file())

    def test_missing_html_is_reported(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            course, html_path = _course_archive(root)
            html_path.unlink()

            def should_not_run(*_args, **_kwargs):
                raise AssertionError('fetch must not run when the quiz HTML is missing')

            report = qf.enrich_archive(root, 'feedback-course', fetch=should_not_run, log=lambda *_: None)
            self.assertEqual(report['summary']['missing_html'], 1)
            self.assertEqual(report['items'][0]['action'], 'missing_html')

    def test_spec_course_directories_are_mapped_by_course_slug(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            spec = root / 'spec-slug'
            cache = spec / '.cache'
            cache.mkdir(parents=True)
            course_dir = spec / '01@course-a'
            item_dir = course_dir / '01@module' / '01@lesson' / '01@quiz-a'
            item_dir.mkdir(parents=True)
            html_path = item_dir / '01@quiz-a.html'
            html_path.write_text('<html></html>', encoding='utf-8')
            crawl = {
                'type': 'Spec',
                'id': 'spec-1',
                'slug': 'spec-slug',
                'name': 'Spec',
                'courses': [
                    {
                        'type': 'Course',
                        'id': 'course-a-id',
                        'slug': 'course-a',
                        'modules': [
                            {
                                'lessons': [
                                    {
                                        'items': [
                                            {'type': 'Quiz', 'id': 'quiz-a-id', 'slug': 'quiz-a', 'name': 'Quiz A'}
                                        ]
                                    }
                                ]
                            }
                        ],
                    }
                ],
            }
            (cache / 'crawl.json').write_text(json.dumps(crawl), encoding='utf-8')
            calls = []

            def fake_fetch(course_id, item_id, item, item_slug):
                calls.append((course_id, item_id, item_slug))
                return qf.normalize_feedback(course_id, item_id, _state([_single_part()]))

            report = qf.enrich_archive(root, 'spec-slug', fetch=fake_fetch, log=lambda *_: None)
            self.assertEqual(calls, [('course-a-id', 'quiz-a-id', 'quiz-a')])
            self.assertTrue(qf.feedback_path_for_html(html_path).is_file())
            self.assertEqual(report['summary']['enriched'], 1)
            self.assertTrue((spec / '.cache' / qf.REPORT_NAME).is_file())

    def test_enrichment_rejects_missing_crawl_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(FileNotFoundError):
                qf.enrich_archive(tmpdir, 'missing-course', fetch=lambda *a: {})


class FeedbackCliTests(unittest.TestCase):
    def test_help_exposes_enrich_quiz_feedback_option(self):
        completed = subprocess.run(
            [sys.executable, SCRIPT, '--help'],
            capture_output=True,
            text=True,
            cwd=REPO,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertIn('--enrich-quiz-feedback', completed.stdout)

    def test_cli_runs_enrichment_and_reports_counts(self):
        import dl_coursera_run

        with tempfile.TemporaryDirectory() as tmpdir:
            course, html_path = _course_archive(Path(tmpdir))
            report = {
                'report_path': str(course / '.cache' / qf.REPORT_NAME),
                'summary': {
                    'quizzes_found': 1,
                    'enriched': 1,
                    'skipped_verified': 0,
                    'no_submission': 0,
                    'unavailable': 0,
                    'missing_html': 0,
                    'errors': 0,
                },
            }
            with mock.patch.object(
                qf, 'enrich_archive', return_value=report
            ) as enriched, mock.patch.object(
                sys, 'argv', [
                    'dl_coursera', '--cookies', 'cookies.txt',
                    '--outdir', tmpdir, '--enrich-quiz-feedback', 'feedback-course',
                ]
            ), self.assertRaises(SystemExit) as raised:
                dl_coursera_run.main()
            self.assertEqual(raised.exception.code, 0)
            enriched.assert_called_once_with(tmpdir, 'feedback-course', cookies_file='cookies.txt')

    def test_cli_returns_nonzero_when_enrichment_reports_errors(self):
        import dl_coursera_run

        report = {
            'report_path': 'report.json',
            'summary': {
                'quizzes_found': 1,
                'enriched': 0,
                'skipped_verified': 0,
                'no_submission': 0,
                'unavailable': 0,
                'missing_html': 0,
                'errors': 1,
            },
        }
        with mock.patch.object(
            qf, 'enrich_archive', return_value=report
        ), mock.patch.object(
            sys, 'argv', [
                'dl_coursera', '--cookies', 'cookies.txt',
                '--outdir', '/tmp/none', '--enrich-quiz-feedback', 'feedback-course',
            ]
        ), mock.patch.object(os.path, 'isdir', return_value=True), self.assertRaises(SystemExit) as raised:
            dl_coursera_run.main()
        self.assertEqual(raised.exception.code, 1)


if __name__ == '__main__':
    unittest.main()

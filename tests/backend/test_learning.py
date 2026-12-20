from __future__ import annotations

import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.backend import support  # noqa: I001  (must run before app imports to isolate the DB)

from app.models import Course, CourseState, DownloadJob, Lesson, LessonProgress
from app.services import coursera_api, downloads, importer
from tests.backend.fixtures import make_course


def _make_second_course(root: Path) -> Path:
    course = root / 'second-course'
    cache = course / '.cache'
    cache.mkdir(parents=True, exist_ok=True)
    crawl = {
        'type': 'Course',
        'id': 'course-second-id',
        'name': 'Second Course',
        'slug': 'second-course',
        'description': 'A second synthetic course for Current Learning sorting.',
        'modules': [
            {
                'id': 'module-s',
                'name': 'Module S',
                'slug': 'module-s',
                'lessons': [
                    {
                        'id': 'lesson-s',
                        'name': 'Lesson S',
                        'slug': 'lesson-s',
                        'items': [
                            {
                                'type': 'Supplement',
                                'id': 'read-s',
                                'name': 'Reading S',
                                'slug': 'reading-s',
                            }
                        ],
                    }
                ],
            }
        ],
    }
    (cache / 'crawl.json').write_text(json.dumps(crawl), encoding='utf-8')
    item = course / '01@module-s' / '01@lesson-s' / '01@reading-s'
    item.mkdir(parents=True)
    (item / '01@reading-s.html').write_text(
        '<html><body><h1>Second reading</h1></body></html>', encoding='utf-8'
    )
    return course


def _enrolled(slug: str, title: str, partner: str = 'IBM') -> dict:
    return {
        'id': 'id-' + slug,
        'slug': slug,
        'title': title,
        'description': 'Synthetic enrollment.',
        'photo_url': None,
        'partner_name': partner,
    }


class LearningApiTests(unittest.TestCase):
    def setUp(self):
        support.reset_database()
        self.root = Path(tempfile.mkdtemp(prefix='learning-test-'))
        make_course(self.root)
        _make_second_course(self.root)
        support.set_setting(library_root=str(self.root), media_root=str(self.root))
        with support.session() as db:
            importer.import_library(db, self.root)
        from fastapi.testclient import TestClient
        from app.main import create_app

        self.client = TestClient(create_app())
        with support.session() as db:
            self.demo_id = db.query(Course).filter(Course.slug == 'demo-course').one().id
            self.second_id = db.query(Course).filter(Course.slug == 'second-course').one().id
        self.demo_lessons = self._lessons(self.demo_id)
        self.video_id = next(l['id'] for l in self.demo_lessons if l['title'] == 'Intro Video')
        self.reading_id = next(l['id'] for l in self.demo_lessons if l['title'] == 'Reading One')
        self.handout_id = next(l['id'] for l in self.demo_lessons if l['title'] == 'Handout')
        self.second_lesson_id = self._lessons(self.second_id)[0]['id']

    def tearDown(self):
        coursera_api.invalidate_enrolled_cache()

    def _lessons(self, course_id: int) -> list[dict]:
        detail = self.client.get(f'/api/library/courses/{course_id}').json()
        return [lesson for module in detail['modules'] for lesson in module['lessons']]

    def _overview(self) -> dict:
        response = self.client.get('/api/learning/current')
        self.assertEqual(response.status_code, 200)
        return response.json()

    def _start(self, course_id: int) -> dict:
        response = self.client.post(f'/api/learning/courses/{course_id}/start')
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_start_registers_in_progress_without_inventing_progress(self):
        initial = self._overview()
        self.assertEqual(initial, {'continue_learning': [], 'history': []})

        started = self._start(self.demo_id)
        self.assertEqual(started['learning_status'], 'in_progress')
        self.assertEqual(started['progress_percent'], 0.0)
        self.assertEqual(started['completed_count'], 0)
        self.assertEqual(started['resume_lesson_id'], self.video_id)
        self.assertEqual(started['resume_lesson_title'], 'Intro Video')
        self.assertIsNotNone(started['started_at'])
        self.assertIsNotNone(started['last_studied_at'])

        overview = self._overview()
        self.assertEqual([c['course_id'] for c in overview['continue_learning']], [self.demo_id])
        self.assertEqual(overview['history'], [])

        # Starting again keeps the original start timestamp.
        again = self._start(self.demo_id)
        self.assertEqual(again['started_at'], started['started_at'])

    def test_lesson_activity_sets_last_studied_and_resume_priority(self):
        response = self.client.put(
            f'/api/progress/lessons/{self.video_id}', json={'position_seconds': 42.5}
        )
        self.assertEqual(response.status_code, 200)
        overview = self._overview()
        self.assertEqual(len(overview['continue_learning']), 1)
        card = overview['continue_learning'][0]
        self.assertEqual(card['learning_status'], 'in_progress')
        self.assertEqual(card['last_lesson_id'], self.video_id)
        self.assertEqual(card['last_lesson_title'], 'Intro Video')
        self.assertEqual(card['resume_lesson_id'], self.video_id)
        self.assertIsNotNone(card['last_studied_at'])
        with support.session() as db:
            progress = db.query(LessonProgress).filter_by(lesson_id=self.video_id).one()
            self.assertAlmostEqual(progress.position_seconds, 42.5)

        # Completing the active lesson makes resume advance to the next lesson.
        self.client.put(
            f'/api/progress/lessons/{self.video_id}',
            json={'completed': True, 'position_seconds': 42.5},
        )
        card = self._overview()['continue_learning'][0]
        self.assertEqual(card['completed_count'], 1)
        self.assertGreater(card['progress_percent'], 0)
        self.assertEqual(card['last_lesson_id'], self.video_id)
        self.assertEqual(card['resume_lesson_id'], self.reading_id)

    def test_pause_moves_to_history_and_resume_preserves_progress(self):
        self._start(self.demo_id)
        self.client.put(
            f'/api/progress/lessons/{self.video_id}',
            json={'completed': True, 'position_seconds': 42.5},
        )
        paused = self.client.post(f'/api/learning/courses/{self.demo_id}/pause')
        self.assertEqual(paused.status_code, 200)
        paused_body = paused.json()
        self.assertEqual(paused_body['learning_status'], 'paused')
        self.assertIsNotNone(paused_body['paused_at'])
        self.assertEqual(paused_body['completed_count'], 1)
        self.assertEqual(paused_body['last_lesson_id'], self.video_id)
        self.assertEqual(paused_body['resume_lesson_id'], self.reading_id)

        overview = self._overview()
        self.assertEqual(overview['continue_learning'], [])
        self.assertEqual([c['course_id'] for c in overview['history']], [self.demo_id])
        self.assertEqual(overview['history'][0]['learning_status'], 'paused')

        resumed = self.client.post(f'/api/learning/courses/{self.demo_id}/resume')
        self.assertEqual(resumed.status_code, 200)
        body = resumed.json()
        self.assertEqual(body['learning_status'], 'in_progress')
        self.assertIsNone(body['paused_at'])
        self.assertEqual(body['completed_count'], 1)
        self.assertEqual(body['resume_lesson_id'], self.reading_id)
        with support.session() as db:
            progress = db.query(LessonProgress).filter_by(lesson_id=self.video_id).one()
            self.assertTrue(progress.completed)
            self.assertAlmostEqual(progress.position_seconds, 42.5)
        overview = self._overview()
        self.assertEqual([c['course_id'] for c in overview['continue_learning']], [self.demo_id])
        self.assertEqual(overview['history'], [])

    def test_completed_course_stays_completed_in_history_when_reviewed(self):
        self._start(self.demo_id)
        for lesson in self.demo_lessons:
            self.client.put(
                f'/api/progress/lessons/{lesson["id"]}', json={'completed': True}
            )
        overview = self._overview()
        self.assertEqual(overview['continue_learning'], [])
        history = overview['history']
        self.assertEqual([c['course_id'] for c in history], [self.demo_id])
        self.assertEqual(history[0]['learning_status'], 'completed')
        self.assertEqual(history[0]['progress_percent'], 100.0)

        # Start, resume or pause while reviewing must not erase completion.
        self.assertEqual(self._start(self.demo_id)['learning_status'], 'completed')
        resumed = self.client.post(f'/api/learning/courses/{self.demo_id}/resume')
        self.assertEqual(resumed.json()['learning_status'], 'completed')
        paused = self.client.post(f'/api/learning/courses/{self.demo_id}/pause')
        self.assertEqual(paused.json()['learning_status'], 'completed')

        # Reopening a lesson makes it in-progress again.
        self.client.put(f'/api/progress/lessons/{self.video_id}', json={'completed': False})
        overview = self._overview()
        self.assertEqual([c['course_id'] for c in overview['continue_learning']], [self.demo_id])
        self.assertEqual(overview['continue_learning'][0]['learning_status'], 'in_progress')

    def test_learning_history_persists_across_requests_and_lists_history_endpoint(self):
        self._start(self.demo_id)
        self.client.post(f'/api/learning/courses/{self.demo_id}/pause')
        second = self._start(self.second_id)
        self.assertEqual(second['resume_lesson_id'], self.second_lesson_id)

        history = self.client.get('/api/learning/history')
        self.assertEqual(history.status_code, 200)
        self.assertEqual([item['course_id'] for item in history.json()], [self.demo_id])
        # State lives in SQLite, not browser storage: a fresh session still sees it.
        with support.session() as db:
            state = db.get(CourseState, self.demo_id)
            self.assertEqual(state.learning_status, 'paused')
            self.assertIsNotNone(state.last_studied_at)

    def test_continue_learning_sorts_most_recent_activity_first(self):
        self._start(self.demo_id)
        self._start(self.second_id)
        with support.session() as db:
            first = db.get(CourseState, self.demo_id)
            second = db.get(CourseState, self.second_id)
            first.last_studied_at = dt.datetime(2026, 12, 18, 10, 0, 0)
            second.last_studied_at = dt.datetime(2026, 12, 18, 12, 0, 0)
            db.commit()
        cards = self._overview()['continue_learning']
        self.assertEqual([c['course_id'] for c in cards], [self.second_id, self.demo_id])
        with support.session() as db:
            first = db.get(CourseState, self.demo_id)
            second = db.get(CourseState, self.second_id)
            first.last_studied_at = dt.datetime(2026, 12, 18, 14, 0, 0)
            second.last_studied_at = dt.datetime(2026, 12, 18, 12, 0, 0)
            db.commit()
        cards = self._overview()['continue_learning']
        self.assertEqual([c['course_id'] for c in cards], [self.demo_id, self.second_id])

    def test_unknown_course_transitions_return_404(self):
        self.assertEqual(self.client.post('/api/learning/courses/99999/start').status_code, 404)
        self.assertEqual(self.client.post('/api/learning/courses/99999/resume').status_code, 404)
        self.assertEqual(self.client.post('/api/learning/courses/99999/pause').status_code, 404)

    def test_record_activity_service_marks_course_in_progress(self):
        from app.services import learning

        with support.session() as db:
            lesson = db.get(Lesson, self.handout_id)
            self.assertIsNotNone(lesson)
            learning.record_activity(db, self.handout_id)
        with support.session() as db:
            state = db.get(CourseState, self.demo_id)
            self.assertEqual(state.learning_status, 'in_progress')
            self.assertEqual(state.last_lesson_id, self.handout_id)
            self.assertIsNotNone(state.last_studied_at)


class EnrollmentClassificationTests(unittest.TestCase):
    def setUp(self):
        support.reset_database()
        self.root = Path(tempfile.mkdtemp(prefix='learning-enrolled-'))
        make_course(self.root)
        support.set_setting(library_root=str(self.root), media_root=str(self.root))
        with support.session() as db:
            importer.import_library(db, self.root)
        from fastapi.testclient import TestClient
        from app.main import create_app

        self.client = TestClient(create_app())
        coursera_api.invalidate_enrolled_cache()

    def tearDown(self):
        coursera_api.invalidate_enrolled_cache()

    def test_enrolled_reports_download_status_and_persists_provider(self):
        overview = {
            'courses': [
                _enrolled('demo-course', 'Demo Course', 'IBM'),
                _enrolled('active-course', 'Active Course', 'Stanford'),
                _enrolled('failed-course', 'Failed Course'),
                _enrolled('partial-course', 'Partial Course'),
                _enrolled('fresh-course', 'Fresh Course'),
            ],
            'programs': [],
        }
        with support.session() as db:
            db.add_all(
                [
                    DownloadJob(slug='active-course', url='https://www.coursera.org/learn/active-course', status='running', progress=40),
                    DownloadJob(slug='failed-course', url='https://www.coursera.org/learn/failed-course', status='failed', progress=20),
                    DownloadJob(slug='partial-course', url='https://www.coursera.org/learn/partial-course', status='cancelled', progress=15),
                ]
            )
            db.commit()
        with patch('app.api.routes_coursera.service.fetch_enrolled', return_value=overview):
            response = self.client.get('/api/coursera/enrolled', params={'refresh': 1})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body['authenticated'])
        statuses = {course['slug']: course['download_status'] for course in body['courses']}
        self.assertEqual(
            statuses,
            {
                'demo-course': 'downloaded',
                'active-course': 'downloading',
                'failed-course': 'failed',
                'partial-course': 'partial',
                'fresh-course': 'not_downloaded',
            },
        )
        with support.session() as db:
            provider = db.query(Course).filter(Course.slug == 'demo-course').one().provider
            self.assertEqual(provider, 'IBM')

    def test_failed_refresh_preserves_last_known_enrolled_courses(self):
        cached_course = _enrolled('demo-course', 'Demo Course', 'IBM')
        coursera_api._enrolled_cache.update(
            {'courses': [cached_course], 'programs': [], 'fetched_at': 0.0}
        )
        with patch(
            'app.api.routes_coursera.service.fetch_enrolled',
            side_effect=coursera_api.CourseraAuthError('Coursera session expired'),
        ):
            response = self.client.get('/api/coursera/enrolled', params={'refresh': 1})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body['authenticated'])
        self.assertIn('expired', body['error'])
        self.assertEqual([course['slug'] for course in body['courses']], ['demo-course'])
        self.assertEqual(body['courses'][0]['download_status'], 'downloaded')

    def test_refresh_failure_without_snapshot_reports_error(self):
        with patch(
            'app.api.routes_coursera.service.fetch_enrolled',
            side_effect=coursera_api.CourseraApiError('Could not reach coursera.org'),
        ):
            response = self.client.get('/api/coursera/enrolled', params={'refresh': 1})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body['authenticated'])
        self.assertIn('Could not reach', body['error'])
        self.assertEqual(body['courses'], [])


class DownloadDeduplicationTests(unittest.TestCase):
    def setUp(self):
        support.reset_database()
        self.root = Path(tempfile.mkdtemp(prefix='learning-downloads-'))
        make_course(self.root)
        support.set_setting(library_root=str(self.root), media_root=str(self.root))
        from app.services.settings import update_settings

        with support.session() as db:
            update_settings(db, {'download_dir': str(self.root)})
        from fastapi.testclient import TestClient
        from app.main import create_app

        self.client = TestClient(create_app())
        self.patcher = patch('app.services.downloads.start_job')
        self.start_job = self.patcher.start()

    def tearDown(self):
        self.patcher.stop()

    def test_duplicate_active_download_returns_existing_job(self):
        first = self.client.post(
            '/api/downloads',
            json={'url': 'https://www.coursera.org/learn/demo-course', 'options': {}},
        )
        self.assertEqual(first.status_code, 201)
        second = self.client.post(
            '/api/downloads',
            json={'url': 'https://www.coursera.org/learn/demo-course', 'options': {}},
        )
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.json()['id'], first.json()['id'])
        self.assertEqual(self.start_job.call_count, 1)
        with support.session() as db:
            self.assertEqual(db.query(DownloadJob).count(), 1)

        # A failed job no longer blocks a new retry job.
        with support.session() as db:
            job = db.get(DownloadJob, first.json()['id'])
            job.status = 'failed'
            db.commit()
        third = self.client.post(
            '/api/downloads',
            json={'url': 'https://www.coursera.org/learn/demo-course', 'options': {}},
        )
        self.assertEqual(third.status_code, 201)
        self.assertNotEqual(third.json()['id'], first.json()['id'])
        with support.session() as db:
            self.assertEqual(db.query(DownloadJob).count(), 2)


if __name__ == '__main__':
    unittest.main()

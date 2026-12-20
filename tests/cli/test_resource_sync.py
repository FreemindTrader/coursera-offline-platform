import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import requests

from dl_coursera.lti_notebooks import _data_assets, notebook_urls_from_description
from dl_coursera_run import (
    _announce_newer_version,
    _missing_dl_tasks,
    _options_for_cache,
    _refresh_cache,
    _report_download_failures,
    _restore_prev_cache,
)


class ResourceSyncTests(unittest.TestCase):
    def test_existing_nonempty_files_are_never_redownloaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            present = Path(tmp) / 'lecture.mp4'
            present.write_bytes(b'existing video')
            empty = Path(tmp) / 'quiz.html'
            empty.write_bytes(b'')
            absent = Path(tmp) / 'quiz-2.html'
            tasks = [
                {'filename': str(present)},
                {'filename': str(empty)},
                {'filename': str(absent)},
            ]
            missing = _missing_dl_tasks(tasks)
            self.assertEqual(
                [task['filename'] for task in missing],
                [str(empty), str(absent)],
            )

    def test_repeated_sync_selects_no_completed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            quiz = Path(tmp) / 'quiz.html'
            quiz.write_bytes(b'<div class="quiz-question"></div>')
            self.assertEqual(_missing_dl_tasks([{'filename': str(quiz)}]), [])

    def test_sync_is_recorded_in_crawl_options(self):
        self.assertTrue(_options_for_cache({'sync_missing': True})['sync_missing'])
        self.assertFalse(_options_for_cache({'sync_missing': False})['sync_missing'])

    def test_lti_description_yields_distinct_notebook_urls(self):
        payload = {
            'description': (
                'Open https://cf-courses-data.static.labs.skills.network/abc/Hello%20World-v1.ipynb '
                'or https://cf-courses-data.static.labs.skills.network/abc/Hello%20World-v1.ipynb'
            )
        }
        urls = notebook_urls_from_description(payload)
        self.assertEqual(len(urls), 1)
        self.assertIn('Hello%20World-v1.ipynb', urls[0])

    def test_notebook_data_urls_are_distinct_and_named(self):
        payload = (
            b'pd.read_csv("https://example.test/data/student-mat.csv")\n'
            b'! wget https://example.test/data/regression-dataset.csv\n'
            b'pd.read_csv("https://example.test/data/student-mat.csv")'
        )
        self.assertEqual(
            _data_assets(payload),
            [
                ('https://example.test/data/student-mat.csv', 'student-mat.csv'),
                ('https://example.test/data/regression-dataset.csv', 'regression-dataset.csv'),
            ],
        )

    def test_download_failure_report_accepts_kwargs_dicts(self):
        failures = [
            {'url': 'https://example.test/file.txt', 'filename': '/tmp/file.txt'},
            ('raw-string-task', 'Traceback\nConnectionError: refused'),
        ]
        with self.assertLogs(level='ERROR') as captured:
            _report_download_failures(failures)
        joined = '\n'.join(captured.output)
        self.assertIn('/tmp/file.txt', joined)
        self.assertIn('raw-string-task', joined)

    def test_version_check_failure_does_not_block_download(self):
        with mock.patch(
            'dl_coursera_run.get_latest_app_version',
            side_effect=requests.exceptions.SSLError('offline'),
        ), mock.patch('dl_coursera_run.get_current_app_version', return_value=[1, 0]):
            with self.assertLogs(level='WARNING') as captured:
                _announce_newer_version()
        self.assertIn('Version check skipped', '\n'.join(captured.output))

    def test_failed_refresh_can_restore_previous_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / 'course' / '.cache'
            cache_dir.mkdir(parents=True)
            pkl = cache_dir / 'crawl.pkl'
            pkl.write_bytes(b'original inventory')
            (cache_dir / 'options.json').write_text(
                json.dumps({'quiz': False, 'download_reading_audio': True}),
                encoding='UTF-8',
            )
            _refresh_cache(
                tmp,
                'course',
                {'quiz': True, 'download_reading_audio': True, 'sync_missing': True},
            )
            self.assertFalse(pkl.exists())
            self.assertTrue((cache_dir / 'crawl.pkl.prev').exists())
            _restore_prev_cache(tmp, 'course')
            self.assertEqual(pkl.read_bytes(), b'original inventory')


if __name__ == '__main__':
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from dl_coursera.lti_notebooks import notebook_urls_from_description
from dl_coursera_run import (
    _missing_dl_tasks,
    _options_for_cache,
    _refresh_cache,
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

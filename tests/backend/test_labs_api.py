from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from tests.backend import support  # noqa: I001  (must run before app imports to isolate the DB)

from app.models import Course, Lesson, Resource
from app.services import importer
from tests.backend.fixtures import make_course


def _notebook(source: str) -> str:
    return json.dumps(
        {
            'cells': [{'cell_type': 'code', 'source': [source], 'outputs': [], 'execution_count': None}],
            'metadata': {},
            'nbformat': 4,
            'nbformat_minor': 5,
        }
    )


class LabApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        support.reset_database()
        from app import config

        cls.token_file = config.DATA_DIR / 'labs-token'
        cls.token_file.write_text('test-token', encoding='utf-8')
        cls.root = Path(tempfile.mkdtemp(prefix='lab-api-lib-'))
        course = make_course(cls.root)
        handout = course / '02@advanced' / '01@handout' / '01@handout'
        with zipfile.ZipFile(handout / 'lab.zip', 'w') as zf:
            zf.writestr('lab/demo.ipynb', _notebook("open('data.csv')").encode())
            zf.writestr('lab/data.csv', b'a,b\n1,2\n')
        with support.session() as db:
            importer.import_library(db, cls.root)
        with support.session() as db:
            cls.lesson_id = db.query(Lesson).filter(Lesson.title == 'Handout').one().id

    def _client(self):
        from fastapi.testclient import TestClient
        from app.main import create_app

        return TestClient(create_app())

    def test_notebook_resource_and_lesson_type_created(self):
        with support.session() as db:
            lesson = db.get(Lesson, self.lesson_id)
            self.assertEqual(lesson.lesson_type, 'notebook')
            kinds = [r.kind for r in db.query(Resource).filter(Resource.lesson_id == self.lesson_id).all()]
            self.assertIn('notebook', kinds)

    def test_lab_info_endpoint(self):
        client = self._client()
        with patch('app.api.routes_labs._jupyter_available', return_value=True):
            r = client.get(f'/api/labs/lesson/{self.lesson_id}')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body['notebook'], 'demo.ipynb')
        self.assertIn('lab/data.csv', body['assets'])
        self.assertEqual(body['missing'], [])
        self.assertEqual(body['environment'], 'ready')

    def test_lab_info_reports_unavailable_service(self):
        client = self._client()
        with patch('app.api.routes_labs._jupyter_available', return_value=False):
            r = client.get(f'/api/labs/lesson/{self.lesson_id}')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body['environment'], 'jupyter-unavailable')
        self.assertIn('not reachable', body['reason'])

    def test_start_returns_503_when_jupyter_unavailable(self):
        client = self._client()
        with patch('app.api.routes_labs._jupyter_available', return_value=False):
            r = client.post(f'/api/labs/lesson/{self.lesson_id}/start')
        self.assertEqual(r.status_code, 503)
        self.assertIn('JupyterLab', r.json()['detail'])

    def test_start_returns_tokenized_url(self):
        client = self._client()
        with patch('app.api.routes_labs._jupyter_available', return_value=True):
            r = client.post(f'/api/labs/lesson/{self.lesson_id}/start')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertIn('demo.ipynb', body['notebook'])
        self.assertIn('token=test-token', body['url'])

    def test_lesson_without_notebook_returns_404(self):
        with support.session() as db:
            other = db.query(Lesson).filter(Lesson.title == 'Intro Video').one().id
        client = self._client()
        self.assertEqual(client.get(f'/api/labs/lesson/{other}').status_code, 404)


if __name__ == '__main__':
    unittest.main()

from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from tests.backend import support  # noqa: I001  (must run before app imports to isolate the DB)

from app import config
from app.services import labs


def _notebook(source: str) -> str:
    return json.dumps(
        {
            'cells': [
                {'cell_type': 'code', 'source': [source], 'outputs': [], 'execution_count': None}
            ],
            'metadata': {},
            'nbformat': 4,
            'nbformat_minor': 5,
        }
    )


class LabExtractionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='labs-test-'))
        self.item = self.root / '01@notebook-lesson'
        self.item.mkdir(parents=True)
        self.old_data = config.DATA_DIR
        config.DATA_DIR = self.root / 'data'
        config.DATA_DIR.mkdir()

    def tearDown(self):
        config.DATA_DIR = self.old_data

    def _zip(self, name: str, files: dict[str, bytes]) -> Path:
        path = self.item / name
        with zipfile.ZipFile(path, 'w') as zf:
            for member, content in files.items():
                zf.writestr(member, content)
        return path

    def test_no_notebooks_returns_empty(self):
        self._zip('notes.zip', {'readme.txt': b'hello'})
        self.assertEqual(labs.extract_labs(self.item), [])

    def test_extracts_notebook_and_supporting_files_preserving_paths(self):
        self._zip(
            'lab.zip',
            {
                'lab/notebooks/demo.ipynb': _notebook("import pandas as pd\npd.read_csv('data.csv')").encode(),
                'lab/data/data.csv': b'a,b\n1,2\n',
                'lab/helper.py': b'def answer(): return 42\n',
            },
        )
        result = labs.extract_labs(self.item)
        self.assertEqual(len(result), 1)
        lab = result[0]
        self.assertEqual(lab.notebooks, ['lab/notebooks/demo.ipynb'])
        self.assertIn('lab/data/data.csv', lab.assets)
        self.assertIn('lab/helper.py', lab.assets)
        self.assertEqual(lab.missing, [])
        self.assertTrue((lab.directory / 'lab/notebooks/demo.ipynb').is_file())
        self.assertTrue((lab.directory / labs.INDEX_NAME).is_file())

    def test_records_missing_data_reference(self):
        self._zip(
            'lab.zip',
            {'demo.ipynb': _notebook("open('missing.csv')").encode()},
        )
        lab = labs.extract_labs(self.item)[0]
        self.assertEqual(lab.missing, ['missing.csv'])
        index = json.loads((lab.directory / labs.INDEX_NAME).read_text(encoding='utf-8'))
        self.assertEqual(index['missing'], ['missing.csv'])

    def test_remote_data_url_uses_downloaded_basename_and_ignores_examples(self):
        self._zip(
            'lab.zip',
            {
                'demo.ipynb': _notebook(
                    'pd.read_csv("https://example.test/data/student-mat.csv")\n'
                    'call_dataframe_method(file_name="data.csv")'
                ).encode(),
                'student-mat.csv': b'a,b\n1,2\n',
            },
        )
        lab = labs.extract_labs(self.item)[0]
        self.assertEqual(lab.missing, [])

    def test_write_mode_outputs_are_not_missing_inputs(self):
        self._zip(
            'lab.zip',
            {
                'demo.ipynb': _notebook(
                    "print(result, file=open(os.path.join(DATA_DIR, 'calculate-pi-out.txt'), 'w'))\n"
                    "with open(os.path.join(DATA_DIR, 'calculate-pi-out.txt')) as f:\n"
                    "    print(f.read())\n"
                    "with open('significant_tfidf.pkl', 'wb') as f:\n"
                    "    pickle.dump(model, f)\n"
                    "with open('significant_tfidf.pkl', 'rb') as f:\n"
                    "    pickle.load(f)\n"
                    "open('append.log', mode='a')\n"
                    "pd.read_csv(os.path.join(DATA_DIR, 'needed.csv'))"
                ).encode(),
            },
        )
        lab = labs.extract_labs(self.item)[0]
        self.assertEqual(lab.missing, ['needed.csv'])

    def test_rejects_zip_slip_and_ignores_non_notebook_archives(self):
        self._zip(
            'bad.zip',
            {
                '../escape.ipynb': _notebook('print(1)').encode(),
                'safe.ipynb': _notebook('print(2)').encode(),
            },
        )
        lab = labs.extract_labs(self.item)[0]
        self.assertEqual(lab.notebooks, ['safe.ipynb'])
        self.assertFalse((self.root / 'escape.ipynb').exists())

    def test_extraction_is_idempotent(self):
        archive = self._zip('lab.zip', {'demo.ipynb': _notebook('print(1)').encode()})
        first = labs.extract_labs(self.item)[0]
        notebook = first.directory / 'demo.ipynb'
        notebook.write_text(_notebook('print("edited")'), encoding='utf-8')
        second = labs.extract_labs(self.item)[0]
        self.assertEqual(first.directory, second.directory)
        self.assertIn('edited', notebook.read_text(encoding='utf-8'))

    def test_find_lab_for_notebook(self):
        self._zip('lab.zip', {'demo.ipynb': _notebook('print(1)').encode()})
        lab = labs.extract_labs(self.item)[0]
        self.assertIsNotNone(labs.find_lab_for_notebook(lab.notebook))


if __name__ == '__main__':
    unittest.main()

"""Extract Jupyter notebooks from downloaded Coursera ZIP attachments.

Notebooks are not downloaded as standalone items by dl_coursera: they arrive inside
ZIP supplements (e.g. ``AIF360-tutorial.ipynb.zip``, case-study bundles). This
service expands only those ZIPs that actually contain ``.ipynb`` files into a
stable, persistent directory under the platform data directory. The course
archive is never modified. Relative paths inside the archive are preserved, and a
JSON index records notebooks, supporting files and any missing dependencies.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .. import config

NOTEBOOK_EXT = '.ipynb'
SUPPORT_EXT = {'.py', '.csv', '.tsv', '.json', '.txt', '.md', '.db', '.sqlite', '.pkl', '.npy'}
INDEX_NAME = 'lab-index.json'
MAX_UNCOMPRESSED = 100 * 1024 * 1024  # per archive, guard against zip bombs
MISSING_REF = re.compile(r"""['"]([^'"]+\.(?:csv|tsv|json|txt|db|sqlite|py|pkl|npy))['"]""", re.I)
OPEN_MODE = re.compile(r""",\s*(?:mode\s*=\s*)?['"]([^'"]*)['"]""")


@dataclass
class LabData:
    """A lesson's extracted notebook lab."""

    directory: Path
    notebook: Path
    notebooks: list[str] = field(default_factory=list)
    assets: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)


def lab_key(item_dir: Path, archive_name: str) -> str:
    """Stable destination key for one archive in one lesson item."""
    raw = '%s|%s' % (str(item_dir).replace('\\', '/'), archive_name)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]


def lab_root() -> Path:
    return config.DATA_DIR / 'labs'


def _apply_owner(target: Path) -> None:
    """Best-effort chown of an extracted lab to a numeric UID:GID.

    Needed on NAS bind mounts where the platform runs as root but JupyterLab
    runs as a non-root user (typically 1000:100). Unset or non-root hosts
    simply skip this step.
    """
    owner = os.environ.get('OFFLINE_PLATFORM_LABS_OWNER', '').strip()
    if ':' not in owner:
        return
    uid_text, gid_text = owner.split(':', 1)
    try:
        uid, gid = int(uid_text), int(gid_text)
    except ValueError:
        return
    try:
        os.chown(target, uid, gid)
        for entry in target.rglob('*'):
            os.chown(entry, uid, gid)
    except OSError:
        pass


def _safe_member_path(target: Path, name: str) -> Path | None:
    normalised = name.replace('\\', '/').lstrip('/')
    if not normalised or normalised.startswith('..') or '/../' in normalised or ':' in normalised.split('/')[0]:
        return None
    # macOS resource-fork stubs are not notebooks; ignore the whole metadata tree.
    if normalised.startswith('__MACOSX/') or '/__MACOSX/' in normalised or Path(normalised).name.startswith('._'):
        return None
    candidate = target / normalised
    if target.resolve() not in candidate.resolve().parents and candidate.resolve() != target.resolve():
        return None
    return candidate


def _referenced_files(notebook: Path) -> set[str]:
    try:
        doc = json.loads(notebook.read_text(encoding='utf-8', errors='replace'))
    except (OSError, ValueError):
        return set()
    result: set[str] = set()
    written: set[str] = set()
    file_access = ('open(', 'read_csv(', 'read_table(', 'read_json(', 'wget', 'path(')
    for cell in doc.get('cells') or []:
        source = cell.get('source')
        text = ''.join(source) if isinstance(source, list) else str(source or '')
        for match in MISSING_REF.finditer(text):
            prefix = text[max(0, match.start() - 40):match.start()].lower()
            if not any(token in prefix for token in file_access):
                continue
            ref = match.group(1).replace('\\', '/')
            parsed = urlsplit(ref)
            if parsed.scheme in {'http', 'https'}:
                ref = Path(unquote(parsed.path)).name
            if not ref:
                continue
            if 'open(' in prefix:
                tail = text[match.end():match.end() + 100].split('\n', 1)[0]
                mode = OPEN_MODE.search(tail)
                if mode and any(flag in mode.group(1) for flag in 'wax'):
                    written.add(ref)
                    continue
            result.add(ref)
    # A file the notebook writes itself (then may read back) is an output, not a
    # missing input asset. Only files that are never written are reported.
    return result - written


def extract_labs(item_dir: Path | None) -> list[LabData]:
    """Extract notebook-bearing ZIPs found directly in ``item_dir``.

    Returns an empty list when there are no notebooks. Extraction is idempotent:
    a stable destination is reused across rescans, so progress and user edits to
    notebooks in the lab directory are preserved.
    """
    if item_dir is None or not item_dir.is_dir():
        return []
    root = lab_root()
    extracted: list[LabData] = []
    for archive in sorted(item_dir.glob('*.zip')):
        try:
            with zipfile.ZipFile(archive) as zf:
                names = zf.namelist()
                if not any(n.lower().endswith(NOTEBOOK_EXT) for n in names):
                    continue
                total = sum(info.file_size for info in zf.infolist())
                if total > MAX_UNCOMPRESSED:
                    continue
                target = root / lab_key(item_dir, archive.name)
                target.mkdir(parents=True, exist_ok=True)
                for stale in target.rglob('*'):
                    if '__MACOSX' in stale.parts or stale.name.startswith('._'):
                        if stale.is_file():
                            stale.unlink()
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    candidate = _safe_member_path(target, info.filename)
                    if candidate is None:
                        continue
                    if not candidate.exists():
                        candidate.parent.mkdir(parents=True, exist_ok=True)
                        with zf.open(info) as src, candidate.open('wb') as dst:
                            dst.write(src.read())
        except (OSError, zipfile.BadZipFile):
            continue

        notebooks = sorted(
            p for p in target.rglob('*')
            if p.is_file()
            and p.suffix.lower() == NOTEBOOK_EXT
            and '__MACOSX' not in p.parts
            and not p.name.startswith('._')
        )
        if not notebooks:
            continue
        # Prefer the largest notebook as the primary one for Launch Lab.
        notebooks.sort(key=lambda p: p.stat().st_size, reverse=True)
        assets = sorted(
            p.relative_to(target).as_posix()
            for p in target.rglob('*')
            if p.is_file() and p.suffix.lower() in SUPPORT_EXT
        )
        present = set(assets) | {p.relative_to(target).as_posix() for p in notebooks}
        missing: set[str] = set()
        for notebook in notebooks:
            for ref in _referenced_files(notebook):
                if ref not in present and not any(p.endswith('/' + ref) for p in present):
                    missing.add(ref)
        index = {
            'archive': archive.name,
            'notebooks': [p.relative_to(target).as_posix() for p in notebooks],
            'assets': assets,
            'missing': sorted(missing),
        }
        try:
            (target / INDEX_NAME).write_text(
                json.dumps(index, indent=2, ensure_ascii=False), encoding='utf-8'
            )
        except OSError:
            pass
        _apply_owner(target)
        extracted.append(
            LabData(
                directory=target,
                notebook=notebooks[0],
                notebooks=index['notebooks'],
                assets=assets,
                missing=index['missing'],
            )
        )
    return extracted


def find_lab_for_notebook(path: Path) -> LabData | None:
    """Locate the lab index for an already imported notebook path."""
    try:
        notebook = path.resolve()
    except OSError:
        return None
    root = lab_root().resolve()
    if root not in notebook.parents:
        return None
    for index in root.glob('*/' + INDEX_NAME):
        directory = index.parent
        try:
            data = json.loads(index.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        for name in data.get('notebooks') or []:
            candidate = (directory / name).resolve()
            if candidate == notebook:
                return LabData(
                    directory=directory,
                    notebook=candidate,
                    notebooks=list(data.get('notebooks') or []),
                    assets=list(data.get('assets') or []),
                    missing=list(data.get('missing') or []),
                )
    return None

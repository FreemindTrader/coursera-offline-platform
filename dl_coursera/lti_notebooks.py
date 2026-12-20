"""Discover and download Jupyter notebooks linked from Coursera LTI lab items.

Coursera marks Skills Network labs as ``ungradedLti`` items. The course material
API does not expose their payload, but the authorized LTI description endpoint
returns a launch description containing the ``.ipynb`` URL. Notebook URLs are
downloaded and stored as ZIP supplements in the owning lesson directory, so the
existing lab extractor and importer can index them without new database logic.

Only URLs returned by the authorized Coursera endpoint are followed; no URLs
are guessed and no content is fabricated. Items that return 403 (not available
for the current account) are reported and skipped.
"""
from __future__ import annotations

import io
import json
import logging
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

import requests

from .Crawler import Crawler, login
from .define import URL_COURSE_2

_DESCRIPTION_URL = (
    'https://www.coursera.org/api/onDemandLtiDescriptions.v1/'
    '{uid}~{course_id}~{item_id}'
)
_FIELDS = {'fields': 'ltiVersion,privacyLevel,toolName,description'}
_IPYNB = re.compile(r'https://[^"\\\s]+?\.ipynb', re.I)
_DATA_URL = re.compile(r'https://[^"\\\s<>]+?\.(?:csv|tsv|json|txt)', re.I)
_MAX_ASSET_BYTES = 20 * 1024 * 1024
_SHORT_SLUG = 40


def _user_id(session: requests.Session) -> str | None:
    for name in ('UAID', 'uaid'):
        value = session.cookies.get(name)
        if value and str(value).isdigit():
            return str(value)
    # The same endpoint the platform uses for its session check also exposes
    # the authenticated user's numeric id.
    try:
        response = session.get(
            'https://www.coursera.org/api/adminUserPermissions.v1',
            params={'q': 'my'},
            timeout=20,
        )
        elements = (response.json() or {}).get('elements') or []
        if elements and elements[0].get('id'):
            return str(elements[0]['id'])
    except Exception as exc:
        logging.warning('[lti-notebooks] user id lookup failed: %s', exc)
    return None


def notebook_urls_from_description(payload: dict) -> list[str]:
    """Extract distinct ``.ipynb`` URLs from an LTI description response."""
    blob = json.dumps(payload, ensure_ascii=False)
    urls = (
        match.replace('\\u0026', '&').replace('\\/', '/')
        for match in _IPYNB.findall(blob)
    )
    return list(dict.fromkeys(urls))


def _data_assets(payload: bytes) -> list[tuple[str, str]]:
    """Return distinct data-file URLs and filenames referenced by a notebook."""
    text = payload.decode('utf-8', errors='replace')
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for url in _DATA_URL.findall(text):
        url = url.replace('\\/', '/')
        name = Path(unquote(urlsplit(url).path)).name
        if not name or name in seen:
            continue
        seen.add(name)
        found.append((url, name))
    return found


def _lesson_dir(root, course_slug: str, lesson_slug: str | None):
    if not lesson_slug:
        return None
    needle = lesson_slug[:_SHORT_SLUG]
    course_needle = course_slug[:_SHORT_SLUG]
    for path in root.rglob('*'):
        if not path.is_dir():
            continue
        if path.name != needle and not path.name.endswith('@' + needle):
            continue
        if course_needle in path.as_posix():
            return path
    return None


def _item_dir(lesson_dir: Path, item_id: str, item_slug: str | None) -> Path:
    """Return a stable item folder inside the lesson for the LTI lab."""
    slug = (item_slug or ('lti-' + item_id))[:_SHORT_SLUG]
    for path in lesson_dir.iterdir():
        if path.is_dir() and (
            path.name.endswith('@' + slug) or ('lti-' + item_id) in path.name
        ):
            return path
    index = sum(1 for path in lesson_dir.iterdir() if path.is_dir()) + 1
    target = lesson_dir / ('%02d@%s' % (index, slug))
    target.mkdir(parents=True, exist_ok=True)
    return target


def _safe_name(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).strip() or 'notebook'


def sync_lti_notebooks(
    *, cookies_file: str, outdir: str, slug: str, is_spec: bool, soc: dict
) -> dict:
    """Download authorized LTI notebooks into their lesson directories.

    Returns a report with ``available``, ``downloaded``, ``skipped`` and
    ``unavailable`` counts. Re-running is idempotent: existing ZIP supplements
    are left untouched.
    """
    report = {
        'available': 0,
        'downloaded': 0,
        'skipped': 0,
        'unavailable': 0,
        'assets_downloaded': 0,
        'asset_failures': [],
        'items': [],
    }
    root = Path(outdir)
    session = requests.Session()
    login(session, cookies_file=cookies_file)
    uid = _user_id(session)
    if not uid:
        logging.warning('[lti-notebooks] no Coursera user id in cookies; skipping')
        return report

    # Crawl objects are dl_coursera.define.MyDict, which is not a dict subclass.
    courses = [
        course for course in (soc.get('courses') or [])
        if getattr(course, 'get', None) and course.get('slug')
    ] if is_spec else [soc]

    for course in courses:
        course_slug = course['slug']
        try:
            linked = Crawler._get(session, URL_COURSE_2(course_slug))['linked']
        except Exception as exc:
            logging.warning('[lti-notebooks] course inventory failed for %s: %s', course_slug, exc)
            continue
        items = linked.get('onDemandCourseMaterialItems.v2') or []
        lessons = {
            lesson.get('id'): lesson.get('slug')
            for lesson in (linked.get('onDemandCourseMaterialLessons.v1') or [])
        }
        for item in items:
            if (item.get('contentSummary') or {}).get('typeName') != 'ungradedLti':
                continue
            item_id = item.get('id')
            if not item_id:
                continue
            url = _DESCRIPTION_URL.format(uid=uid, course_id=course['id'], item_id=item_id)
            try:
                response = session.get(url, params=_FIELDS, timeout=20)
                if response.status_code != 200:
                    report['unavailable'] += 1
                    continue
                urls = notebook_urls_from_description(response.json())
            except Exception as exc:
                logging.warning('[lti-notebooks] description failed for %s: %s', item_id, exc)
                report['unavailable'] += 1
                continue
            if not urls:
                continue
            lesson_dir = _lesson_dir(root, course_slug, lessons.get(item.get('lessonId')))
            if lesson_dir is None:
                logging.warning('[lti-notebooks] no lesson directory for %s', item_id)
                report['unavailable'] += 1
                continue
            for notebook_url in urls:
                report['available'] += 1
                name = _safe_name(requests.utils.unquote(notebook_url.split('/')[-1]))
                if not name.lower().endswith('.ipynb'):
                    name += '.ipynb'
                target_dir = _item_dir(lesson_dir, item_id, item.get('slug'))
                archive = target_dir / ('lti-%s-%s.zip' % (item_id, _safe_name(name)))
                tmp = archive.with_name(archive.name + '.part')
                try:
                    existing_names: set[str] = set()
                    existing_notebook: bytes | None = None
                    if archive.exists() and archive.stat().st_size > 0:
                        try:
                            with zipfile.ZipFile(archive) as zf:
                                existing_names = set(zf.namelist())
                                if name in existing_names:
                                    existing_notebook = zf.read(name)
                        except (zipfile.BadZipFile, KeyError):
                            existing_names = set()
                    if existing_notebook is not None:
                        notebook_payload = existing_notebook
                    else:
                        payload = session.get(notebook_url, timeout=60)
                        payload.raise_for_status()
                        notebook_payload = payload.content
                    notebook = json.loads(notebook_payload.decode('utf-8'))
                    if not isinstance(notebook, dict) or 'cells' not in notebook:
                        raise ValueError('not valid notebook JSON')
                    data_assets = _data_assets(notebook_payload)
                    missing_assets = [
                        (asset_url, asset_name)
                        for asset_url, asset_name in data_assets
                        if asset_name not in existing_names
                    ]
                    if existing_notebook is not None and not missing_assets:
                        report['skipped'] += 1
                        continue
                    assets: dict[str, bytes] = {}
                    for asset_url, asset_name in missing_assets:
                        try:
                            asset_response = session.get(asset_url, timeout=60)
                            asset_response.raise_for_status()
                            if not asset_response.content or len(asset_response.content) > _MAX_ASSET_BYTES:
                                raise ValueError('unexpected asset size')
                            assets[asset_name] = asset_response.content
                        except Exception as asset_exc:
                            logging.warning(
                                '[lti-notebooks] asset failed for %s: %s', asset_url, asset_exc
                            )
                            report['asset_failures'].append(
                                {'course': course_slug, 'item': item_id, 'asset': asset_name}
                            )
                    buffer = io.BytesIO()
                    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
                        zf.writestr(name, notebook_payload)
                        if existing_names:
                            with zipfile.ZipFile(archive) as old:
                                for old_name in existing_names:
                                    if old_name == name or old_name in assets:
                                        continue
                                    zf.writestr(old_name, old.read(old_name))
                        for asset_name, content in assets.items():
                            zf.writestr(asset_name, content)
                    tmp.write_bytes(buffer.getvalue())
                    tmp.replace(archive)
                    report['downloaded'] += 1
                    report['assets_downloaded'] += len(assets)
                    report['items'].append(
                        {
                            'course': course_slug,
                            'item': item_id,
                            'notebook': name,
                            'assets': sorted(set(existing_names) - {name} | set(assets)),
                        }
                    )
                    logging.info('[lti-notebooks] saved %s', archive)
                except Exception as exc:
                    if tmp.exists():
                        tmp.unlink()
                    logging.warning('[lti-notebooks] download failed for %s: %s', notebook_url, exc)
                    report['unavailable'] += 1
    cache_dir = root / slug / '.cache'
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        (cache_dir / 'lti-notebooks.json').write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8'
        )
    except OSError as exc:
        logging.warning('[lti-notebooks] could not write report: %s', exc)
    return report

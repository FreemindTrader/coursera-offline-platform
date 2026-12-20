"""Lab discovery and JupyterLab launch API.

JupyterLab runs as its own always-on Compose service. The backend shares its
token through a persistent file, checks that the service is reachable, and
returns a tokenized URL for the requested notebook. No Docker control and no
Coursera endpoint is used by this process.
"""
from __future__ import annotations

import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import Lesson, Resource
from ..services import labs, learning

router = APIRouter(prefix='/api/labs', tags=['labs'])

LABS_URL = os.environ.get('OFFLINE_PLATFORM_LABS_URL', 'http://127.0.0.1:8888').rstrip('/')
LABS_TOKEN_FILE = Path(
    os.environ.get('OFFLINE_PLATFORM_LABS_TOKEN_FILE', str(config.DATA_DIR / 'labs-token'))
)


class LabInfo(BaseModel):
    lesson_id: int
    notebook_resource_id: int
    notebook: str
    notebooks: list[str]
    assets: list[str]
    missing: list[str]
    environment: str
    reason: str = ''


class LabLaunch(BaseModel):
    url: str
    notebook: str
    environment: str


def _notebook_resource(db: Session, lesson_id: int) -> tuple[Resource, Lesson]:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail='Lesson not found')
    resource = next(
        (
            r
            for r in db.query(Resource).filter(Resource.lesson_id == lesson_id).all()
            if r.kind == 'notebook' and Path(r.path).is_file()
        ),
        None,
    )
    if resource is None:
        raise HTTPException(status_code=404, detail='No downloaded notebook for this lesson')
    return resource, lesson


def _token() -> str:
    try:
        return LABS_TOKEN_FILE.read_text(encoding='utf-8').strip()
    except OSError:
        return ''


def _jupyter_available(token: str) -> bool:
    if not token:
        return False
    request = urllib.request.Request(
        LABS_URL + '/api/status', headers={'Authorization': 'token ' + token}
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError):
        return False


def _environment() -> tuple[str, str]:
    token = _token()
    if not token:
        return 'not-configured', 'JupyterLab token file is missing'
    if not _jupyter_available(token):
        return 'jupyter-unavailable', 'JupyterLab is not reachable at %s' % LABS_URL
    return 'ready', ''


@router.get('/lesson/{lesson_id}', response_model=LabInfo)
def lab_info(lesson_id: int, db: Session = Depends(get_db)) -> LabInfo:
    resource, _lesson = _notebook_resource(db, lesson_id)
    lab = labs.find_lab_for_notebook(Path(resource.path))
    if lab is None:
        raise HTTPException(status_code=404, detail='Lab index is missing; rescan the library')
    environment, reason = _environment()
    return LabInfo(
        lesson_id=lesson_id,
        notebook_resource_id=resource.id,
        notebook=Path(resource.path).name,
        notebooks=lab.notebooks,
        assets=lab.assets,
        missing=lab.missing,
        environment=environment,
        reason=reason,
    )


@router.post('/lesson/{lesson_id}/start', response_model=LabLaunch)
def start_lab(lesson_id: int, db: Session = Depends(get_db)) -> LabLaunch:
    resource, _lesson = _notebook_resource(db, lesson_id)
    lab = labs.find_lab_for_notebook(Path(resource.path))
    if lab is None:
        raise HTTPException(status_code=404, detail='Lab index is missing; rescan the library')
    try:
        labs_root = labs.lab_root().resolve()
        notebook = Path(resource.path).resolve()
        relative = notebook.relative_to(labs_root).as_posix()
    except (OSError, ValueError):
        raise HTTPException(status_code=403, detail='Notebook is outside the lab root')
    environment, reason = _environment()
    if environment != 'ready':
        raise HTTPException(status_code=503, detail=reason or 'JupyterLab is not ready')
    token = urllib.parse.quote(_token(), safe='')
    url = '%s/lab/tree/%s?token=%s' % (
        LABS_URL,
        urllib.parse.quote(relative, safe='/'),
        token,
    )
    # Launching a JupyterLab lesson is meaningful learning activity.
    learning.record_activity(db, lesson_id)
    return LabLaunch(url=url, notebook=relative, environment='running')

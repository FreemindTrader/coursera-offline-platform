"""Lab discovery and JupyterLab lifecycle API.

Read-only discovery needs no Docker. Starting a lab invokes the platform's own
local JupyterLab service (Docker Compose) with a per-lesson notebook mount; no
Coursera endpoint is contacted. JupyterLab is bound to loopback and protected by
a token — the browser receives a one-time URL, never the token through a public
endpoint.
"""
from __future__ import annotations

import os
import secrets
import subprocess
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import config
from ..database import SessionLocal, get_db
from ..models import Lesson, Module, Resource
from ..security import UnsafePath
from ..services import labs

router = APIRouter(prefix='/api/labs', tags=['labs'])

LABS_URL = os.environ.get('OFFLINE_PLATFORM_LABS_URL', 'http://127.0.0.1:8888')
LABS_COMPOSE = os.environ.get(
    'OFFLINE_PLATFORM_LABS_COMPOSE',
    str(config.REPO_ROOT / 'offline_platform' / 'docker' / 'docker-compose.labs.yml'),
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


def _docker_available() -> bool:
    try:
        return subprocess.run(['docker', 'info'], capture_output=True, timeout=8).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


@router.get('/lesson/{lesson_id}', response_model=LabInfo)
def lab_info(lesson_id: int, db: Session = Depends(get_db)) -> LabInfo:
    resource, _lesson = _notebook_resource(db, lesson_id)
    lab = labs.find_lab_for_notebook(Path(resource.path))
    if lab is None:
        raise HTTPException(status_code=404, detail='Lab index is missing; rescan the library')
    available = _docker_available()
    return LabInfo(
        lesson_id=lesson_id,
        notebook_resource_id=resource.id,
        notebook=Path(resource.path).name,
        notebooks=lab.notebooks,
        assets=lab.assets,
        missing=lab.missing,
        environment='ready' if available else 'docker-unavailable',
        reason='' if available else 'Docker is not running on this host',
    )


@router.post('/lesson/{lesson_id}/start', response_model=LabLaunch)
def start_lab(lesson_id: int, db: Session = Depends(get_db)) -> LabLaunch:
    resource, lesson = _notebook_resource(db, lesson_id)
    lab = labs.find_lab_for_notebook(Path(resource.path))
    if lab is None:
        raise HTTPException(status_code=404, detail='Lab index is missing; rescan the library')
    if not Path(LABS_COMPOSE).is_file():
        raise HTTPException(status_code=503, detail='JupyterLab configuration is not installed')
    try:
        labs_root = labs.lab_root().resolve()
        target = lab.directory.resolve()
        if labs_root not in target.parents:
            raise UnsafePath('lab directory is outside the lab root')
    except (OSError, UnsafePath):
        raise HTTPException(status_code=403, detail='Unsafe lab path')
    if not _docker_available():
        raise HTTPException(status_code=503, detail='Docker is not running on this host')
    token = secrets.token_urlsafe(24)
    env = dict(os.environ)
    env['LABS_NOTEBOOK_DIR'] = str(target)
    env['LABS_TOKEN'] = token
    env['LABS_NAME'] = 'coursera-lab-%s' % lesson.id
    try:
        result = subprocess.run(
            ['docker', 'compose', '-f', LABS_COMPOSE, 'up', '-d', '--remove-orphans'],
            capture_output=True,
            text=True,
            env=env,
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(status_code=503, detail='Failed to start JupyterLab: %s' % exc)
    if result.returncode != 0:
        raise HTTPException(status_code=503, detail='JupyterLab failed to start: %s' % result.stderr[-300:])
    notebook_name = Path(resource.path).relative_to(target).as_posix()
    return LabLaunch(
        url='%s/lab/tree/%s?token=%s' % (LABS_URL, notebook_name, token),
        notebook=notebook_name,
        environment='running',
    )

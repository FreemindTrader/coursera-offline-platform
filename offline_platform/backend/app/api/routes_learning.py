"""Current Learning, learning history and learning-state transitions."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import LearningCourseOut, LearningOverviewOut
from ..services import learning

router = APIRouter(prefix='/api/learning', tags=['learning'])


@router.get('/current', response_model=LearningOverviewOut)
def current_learning(db: Session = Depends(get_db)) -> LearningOverviewOut:
    return learning.overview(db)


@router.get('/history', response_model=list[LearningCourseOut])
def learning_history(db: Session = Depends(get_db)) -> list[LearningCourseOut]:
    return learning.overview(db).history


@router.post('/courses/{course_id}/start', response_model=LearningCourseOut)
def start_course(course_id: int, db: Session = Depends(get_db)) -> LearningCourseOut:
    return learning.start_learning(db, course_id)


@router.post('/courses/{course_id}/resume', response_model=LearningCourseOut)
def resume_course(course_id: int, db: Session = Depends(get_db)) -> LearningCourseOut:
    return learning.resume_learning(db, course_id)


@router.post('/courses/{course_id}/pause', response_model=LearningCourseOut)
def pause_course(course_id: int, db: Session = Depends(get_db)) -> LearningCourseOut:
    return learning.pause_learning(db, course_id)

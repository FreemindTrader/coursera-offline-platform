"""Current Learning and Learning History service.

Learning state is persisted in the existing canonical ``CourseState`` row (one per
local Course). Download status remains independent: browsing or downloading a
course never creates learning activity; only explicit start/resume or meaningful
lesson activity does. Completed status follows reliable local lesson completion
data and is never inferred from downloads.
"""
from __future__ import annotations

import datetime as dt

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..models import Course, CourseState, Lesson, LessonProgress, Module
from ..schemas import LearningCourseOut, LearningOverviewOut

STATUS_NOT_STARTED = 'not_started'
STATUS_IN_PROGRESS = 'in_progress'
STATUS_PAUSED = 'paused'
STATUS_COMPLETED = 'completed'
VALID_STATUSES = {
    STATUS_NOT_STARTED,
    STATUS_IN_PROGRESS,
    STATUS_PAUSED,
    STATUS_COMPLETED,
}


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _sort_ts(value: dt.datetime | None) -> float:
    if value is None:
        return float('-inf')
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt.timezone.utc)
    return value.timestamp()


def _load_course_tree(session: Session, course_id: int) -> Course:
    course = session.scalar(
        select(Course)
        .where(Course.id == course_id)
        .options(
            selectinload(Course.modules)
            .selectinload(Module.lessons)
            .selectinload(Lesson.progress),
            selectinload(Course.state),
        )
    )
    if course is None:
        raise HTTPException(status_code=404, detail='Course not found')
    return course


def _effective_status(
    state: CourseState | None, completed_count: int, lesson_count: int
) -> str:
    if lesson_count > 0 and completed_count >= lesson_count:
        return STATUS_COMPLETED
    if state is None:
        return STATUS_NOT_STARTED
    if state.learning_status == STATUS_PAUSED:
        return STATUS_PAUSED
    if state.learning_status == STATUS_COMPLETED:
        # Completion was explicit; if lessons were later reopened the status
        # falls back to in-progress rather than staying stale.
        if completed_count > 0 or state.started_at or state.last_studied_at:
            return STATUS_IN_PROGRESS
        return STATUS_COMPLETED
    has_activity = bool(
        state.learning_status == STATUS_IN_PROGRESS
        or state.started_at
        or state.last_studied_at
        or state.last_lesson_id
        or state.last_accessed
        or completed_count > 0
    )
    return STATUS_IN_PROGRESS if has_activity else STATUS_NOT_STARTED


def _resume_lesson(
    lessons: list[Lesson], state: CourseState | None
) -> Lesson | None:
    if not lessons:
        return None

    def completed(lesson: Lesson) -> bool:
        return bool(lesson.progress and lesson.progress.completed)

    last_id = state.last_lesson_id if state else None
    last_index = next((i for i, lesson in enumerate(lessons) if lesson.id == last_id), None)
    if last_index is not None and not completed(lessons[last_index]):
        return lessons[last_index]
    if last_index is not None:
        for lesson in lessons[last_index + 1:]:
            if lesson.available and not completed(lesson):
                return lesson

    last_completed = max(
        (i for i, lesson in enumerate(lessons) if completed(lesson)), default=None
    )
    if last_completed is not None:
        for lesson in lessons[last_completed + 1:]:
            if lesson.available and not completed(lesson):
                return lesson

    for lesson in lessons:
        if lesson.available and not completed(lesson):
            return lesson
    for lesson in lessons:
        if lesson.available:
            return lesson
    return lessons[0]


def _provider_for(course: Course) -> str:
    if course.provider:
        return course.provider
    try:
        from . import coursera_api

        return coursera_api.cached_partner_names().get(course.slug, '')
    except Exception:
        return ''


def _course_out(
    course: Course,
    state: CourseState | None,
    *,
    lessons: list[Lesson] | None = None,
) -> LearningCourseOut:
    if lessons is None:
        lessons = [
            lesson
            for module in sorted(course.modules, key=lambda item: item.position)
            for lesson in sorted(module.lessons, key=lambda item: item.position)
        ]
    lesson_count = len(lessons)
    completed_count = sum(
        1 for lesson in lessons if lesson.progress and lesson.progress.completed
    )
    status = _effective_status(state, completed_count, lesson_count)
    resume = _resume_lesson(lessons, state)
    by_id = {lesson.id: lesson for lesson in lessons}
    last_lesson = by_id.get(state.last_lesson_id) if state and state.last_lesson_id else None
    percent = (completed_count / lesson_count * 100.0) if lesson_count else 0.0
    return LearningCourseOut(
        course_id=course.id,
        slug=course.slug,
        title=course.title,
        description=course.description,
        artwork_url='/api/artwork/%s' % course.id if course.artwork_path else None,
        provider=_provider_for(course),
        collection_slug=course.collection_slug,
        collection_title=course.collection_title,
        learning_status=status,
        progress_percent=round(percent, 1),
        completed_count=completed_count,
        lesson_count=lesson_count,
        started_at=state.started_at if state else None,
        last_studied_at=(
            state.last_studied_at or state.last_accessed if state else None
        ),
        paused_at=state.paused_at if state else None,
        last_lesson_id=state.last_lesson_id if state else None,
        last_lesson_title=last_lesson.title if last_lesson else '',
        resume_lesson_id=resume.id if resume else None,
        resume_lesson_title=resume.title if resume else '',
    )


def overview(session: Session) -> LearningOverviewOut:
    courses = session.scalars(
        select(Course).options(
            selectinload(Course.modules)
            .selectinload(Module.lessons)
            .selectinload(Lesson.progress),
            selectinload(Course.state),
        )
    ).all()
    states = {
        state.course_id: state for state in session.scalars(select(CourseState)).all()
    }
    continue_learning: list[LearningCourseOut] = []
    history: list[LearningCourseOut] = []
    for course in courses:
        item = _course_out(course, states.get(course.id))
        if item.learning_status == STATUS_IN_PROGRESS:
            continue_learning.append(item)
        elif item.learning_status in {STATUS_PAUSED, STATUS_COMPLETED}:
            history.append(item)
    continue_learning.sort(
        key=lambda item: (
            -_sort_ts(item.last_studied_at or item.started_at),
            item.title.lower(),
        )
    )
    history.sort(
        key=lambda item: (
            -_sort_ts(item.last_studied_at or item.paused_at or item.started_at),
            item.title.lower(),
        )
    )
    return LearningOverviewOut(continue_learning=continue_learning, history=history)


def _state_for(session: Session, course_id: int) -> CourseState:
    state = session.get(CourseState, course_id)
    if state is None:
        state = CourseState(course_id=course_id)
        session.add(state)
    return state


def _counts(session: Session, course_id: int) -> tuple[int, int]:
    session.flush()
    lesson_count = int(
        session.scalar(
            select(func.count(Lesson.id))
            .join(Module)
            .where(Module.course_id == course_id)
        )
        or 0
    )
    completed_count = int(
        session.scalar(
            select(func.count(LessonProgress.id))
            .join(Lesson, LessonProgress.lesson_id == Lesson.id)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id, LessonProgress.completed.is_(True))
        )
        or 0
    )
    return completed_count, lesson_count


def apply_progress_status(
    session: Session,
    course: Course,
    state: CourseState,
    *,
    resume_paused: bool = False,
    now: dt.datetime | None = None,
) -> None:
    """Update the persisted status after lesson completion/progress changed."""
    completed_count, lesson_count = _counts(session, course.id)
    if lesson_count > 0 and completed_count >= lesson_count:
        state.learning_status = STATUS_COMPLETED
        state.paused_at = None
    elif state.learning_status == STATUS_PAUSED and not resume_paused:
        pass
    else:
        state.learning_status = STATUS_IN_PROGRESS
        state.paused_at = None
    if state.started_at is None and (
        completed_count > 0 or state.learning_status == STATUS_IN_PROGRESS
    ):
        state.started_at = now or _now()


def record_activity(
    session: Session, lesson_id: int, *, commit: bool = True
) -> CourseState | None:
    """Record meaningful learning activity for the course owning ``lesson_id``."""
    lesson = session.get(Lesson, lesson_id)
    if lesson is None:
        return None
    module = session.get(Module, lesson.module_id)
    course = session.get(Course, module.course_id) if module else None
    if course is None:
        return None
    state = _state_for(session, course.id)
    now = _now()
    completed_count, lesson_count = _counts(session, course.id)
    if lesson_count > 0 and completed_count >= lesson_count:
        state.learning_status = STATUS_COMPLETED
        state.paused_at = None
    else:
        state.learning_status = STATUS_IN_PROGRESS
        state.paused_at = None
    if state.started_at is None:
        state.started_at = now
    state.last_studied_at = now
    state.last_accessed = now
    state.last_lesson_id = lesson.id
    if commit:
        session.commit()
        session.refresh(state)
    return state


def start_learning(session: Session, course_id: int) -> LearningCourseOut:
    course = _load_course_tree(session, course_id)
    state = _state_for(session, course_id)
    now = _now()
    completed_count, lesson_count = _counts(session, course_id)
    if lesson_count > 0 and completed_count >= lesson_count:
        state.learning_status = STATUS_COMPLETED
    elif state.learning_status != STATUS_PAUSED:
        state.learning_status = STATUS_IN_PROGRESS
    else:
        # Explicit start resumes a paused course.
        state.learning_status = STATUS_IN_PROGRESS
        state.paused_at = None
    if state.started_at is None:
        state.started_at = now
    state.last_studied_at = now
    state.last_accessed = now
    session.commit()
    session.refresh(state)
    return _course_out(course, state)


def resume_learning(session: Session, course_id: int) -> LearningCourseOut:
    course = _load_course_tree(session, course_id)
    state = _state_for(session, course_id)
    now = _now()
    completed_count, lesson_count = _counts(session, course_id)
    if lesson_count > 0 and completed_count >= lesson_count:
        state.learning_status = STATUS_COMPLETED
    else:
        state.learning_status = STATUS_IN_PROGRESS
        state.paused_at = None
    if state.started_at is None:
        state.started_at = now
    state.last_studied_at = now
    state.last_accessed = now
    session.commit()
    session.refresh(state)
    return _course_out(course, state)


def pause_learning(session: Session, course_id: int) -> LearningCourseOut:
    course = _load_course_tree(session, course_id)
    state = _state_for(session, course_id)
    completed_count, lesson_count = _counts(session, course_id)
    now = _now()
    if lesson_count > 0 and completed_count >= lesson_count:
        # Completed courses remain completed in history when reviewed.
        state.learning_status = STATUS_COMPLETED
    else:
        state.learning_status = STATUS_PAUSED
        state.paused_at = now
        if state.started_at is None:
            state.started_at = now
    session.commit()
    session.refresh(state)
    return _course_out(course, state)

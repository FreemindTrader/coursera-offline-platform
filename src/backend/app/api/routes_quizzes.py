"""Normalized offline quiz API and local attempt handling.

Downloaded Coursera quiz files contain questions and options but no official answer keys,
grading thresholds or feedback. Responses therefore expose downloaded quizzes as ungraded
unless the database carries complete locally authored answer metadata, and even then the
grading is labelled local-deterministic rather than official Coursera grading.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import (
    Course,
    Lesson,
    Module,
    Quiz,
    QuizAttempt,
    QuizFeedbackSnapshot,
    QuizQuestion,
)
from ..schemas import (
    QuizAnswersIn,
    QuizAttemptCreateIn,
    QuizAttemptOut,
    QuizAttemptSubmitIn,
    QuizOfficialFeedbackOut,
    QuizOptionFeedbackOut,
    QuizOptionOut,
    QuizOut,
    QuizQuestionOut,
    QuizReviewOut,
)
from ..services import learning, quizzes

router = APIRouter(prefix='/api/quizzes', tags=['quizzes'])

_QUESTION_LOAD = selectinload(Quiz.questions).selectinload(QuizQuestion.options)
_FEEDBACK_LOAD = selectinload(Quiz.feedback_snapshots).selectinload(
    QuizFeedbackSnapshot.questions
)


def _user_key(value: str | None) -> str:
    cleaned = (value or '').strip()
    return (cleaned or 'local')[:120]


def _load_quiz_by_id(db: Session, quiz_id: int) -> Quiz:
    quiz = db.scalar(
        select(Quiz)
        .where(Quiz.id == quiz_id)
        .options(_QUESTION_LOAD, _FEEDBACK_LOAD)
    )
    if quiz is None:
        raise HTTPException(status_code=404, detail='Quiz not found')
    return quiz


def _load_quiz_by_lesson(db: Session, lesson_id: int) -> Quiz:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail='Lesson not found')
    quiz = db.scalar(
        select(Quiz)
        .where(Quiz.lesson_id == lesson_id)
        .options(_QUESTION_LOAD, _FEEDBACK_LOAD)
    )
    if quiz is None:
        raise HTTPException(status_code=404, detail='No parsed offline quiz for this lesson')
    return quiz


def _context(db: Session, quiz: Quiz) -> tuple[Module, Course]:
    lesson = db.get(Lesson, quiz.lesson_id)
    module = db.get(Module, lesson.module_id) if lesson else None
    course = db.get(Course, module.course_id) if module else None
    if lesson is None or module is None or course is None:
        raise HTTPException(status_code=404, detail='Quiz course not found')
    return module, course


def _resolve_course(html: str, course_id: int) -> str:
    if not html:
        return ''
    return html.replace(quizzes.COURSE_PLACEHOLDER, str(course_id))


def _warnings(quiz: Quiz) -> list[str]:
    try:
        parsed = json.loads(quiz.warnings_json or '[]')
    except (TypeError, ValueError):
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def _source_file(quiz: Quiz, course: Course) -> str:
    if not quiz.source_path:
        return ''
    path = Path(quiz.source_path)
    try:
        return path.resolve().relative_to(Path(course.local_dir).resolve()).as_posix()
    except (OSError, ValueError):
        return path.name


def _quiz_out(quiz: Quiz, module: Module, course: Course) -> QuizOut:
    info = quizzes.quiz_grading_info(quiz)
    snapshot = info['snapshot']
    official_feedback = None
    if snapshot is not None:
        official_feedback = QuizOfficialFeedbackOut(
            available=snapshot.feedback_status == 'graded',
            status=snapshot.feedback_status,
            source=snapshot.source,
            feedback_id=snapshot.feedback_id,
            submission_id=snapshot.submission_id,
            attempt_id=snapshot.attempt_id,
            latest_score=snapshot.latest_score,
            highest_score=snapshot.highest_score,
            max_score=snapshot.max_score,
            fetched_at=snapshot.fetched_at,
            verified_questions=int(info['official_verified_questions']),
            total_questions=len(quiz.questions),
            imported=True,
        )
    return QuizOut(
        id=quiz.id,
        lesson_id=quiz.lesson_id,
        module_id=module.id,
        course_id=course.id,
        title=quiz.title,
        question_count=len(quiz.questions),
        grading_available=bool(info['grading_available']),
        grading_mode=info['grading_mode'],
        grading_source=info['grading_source'],
        description_html=_resolve_course(quiz.description_html, course.id),
        warnings=_warnings(quiz),
        source_format=quiz.source_format or quizzes.SOURCE_FORMAT,
        format_version=quiz.format_version or quizzes.FORMAT_VERSION,
        source_file=_source_file(quiz, course),
        official_feedback=official_feedback,
        questions=[
            QuizQuestionOut(
                key=question.question_key,
                source_id=question.source_id,
                position=question.position,
                question_type=question.question_type,
                prompt_html=_resolve_course(question.prompt_html, course.id),
                points=float(question.points or 1.0),
                options=[
                    QuizOptionOut(
                        key=option.option_key,
                        text_html=_resolve_course(option.text_html, course.id),
                    )
                    for option in question.options
                ],
            )
            for question in quiz.questions
        ],
    )


def _review_out(items: list[dict], course_id: int) -> list[QuizReviewOut]:
    reviews: list[QuizReviewOut] = []
    for item in items:
        question_type = item.get('question_type', '')
        correct_options = (
            item.get('correct_options')
            if question_type in {'single_choice', 'multiple_choice'}
            else None
        )
        accepted_answers = (
            item.get('accepted_answers') if question_type == 'text' else None
        )
        reviews.append(
            QuizReviewOut(
                question_key=str(item.get('question_key', '')),
                position=int(item.get('position', 0)),
                question_type=question_type,
                answer=item.get('answer'),
                earned=item.get('earned'),
                points=float(item.get('points', 1.0)),
                correct=item.get('correct'),
                graded=bool(item.get('graded', False)),
                correct_options=correct_options,
                accepted_answers=accepted_answers,
                explanation_html=_resolve_course(
                    str(item.get('explanation_html') or ''), course_id
                ),
                option_feedback=[
                    QuizOptionFeedbackOut(
                        option_key=str(entry.get('option_key') or ''),
                        feedback_html=_resolve_course(
                            str(entry.get('feedback_html') or ''), course_id
                        ),
                        correct=entry.get('correct')
                        if isinstance(entry.get('correct'), bool)
                        else None,
                    )
                    for entry in item.get('option_feedback') or []
                    if isinstance(entry, dict)
                ],
                answer_status=str(item.get('answer_status') or 'unknown'),
                answer_source=str(item.get('answer_source') or ''),
                official_correctness=str(item.get('official_correctness') or ''),
            )
        )
    return reviews


def _attempt_out(quiz: Quiz, attempt: QuizAttempt, course: Course) -> QuizAttemptOut:
    answers = quizzes.load_answers(attempt.answers_json)
    review: list[QuizReviewOut] | None = None
    graded = False
    score: float | None = None
    max_score: float | None = None
    if attempt.status == 'submitted':
        result = quizzes.grade_attempt(quiz, answers)
        graded = bool(result['graded'])
        score = result['score']
        max_score = result['max_score']
        review = _review_out(result['review'], course.id)
    return QuizAttemptOut(
        id=attempt.id,
        quiz_id=attempt.quiz_id,
        user_key=attempt.user_key,
        status=attempt.status,
        answers=answers,
        score=score,
        max_score=max_score,
        graded=graded,
        started_at=attempt.started_at,
        submitted_at=attempt.submitted_at,
        updated_at=attempt.updated_at,
        review=review,
    )


def _attempt_quiz(db: Session, attempt: QuizAttempt) -> tuple[Quiz, Course]:
    quiz = _load_quiz_by_id(db, attempt.quiz_id)
    _module, course = _context(db, quiz)
    return quiz, course


@router.get('/lesson/{lesson_id}', response_model=QuizOut)
def quiz_for_lesson(lesson_id: int, db: Session = Depends(get_db)) -> QuizOut:
    quiz = _load_quiz_by_lesson(db, lesson_id)
    module, course = _context(db, quiz)
    return _quiz_out(quiz, module, course)


@router.get('/attempts/{attempt_id}', response_model=QuizAttemptOut)
def attempt_detail(attempt_id: int, db: Session = Depends(get_db)) -> QuizAttemptOut:
    attempt = db.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail='Attempt not found')
    quiz, course = _attempt_quiz(db, attempt)
    return _attempt_out(quiz, attempt, course)


@router.put('/attempts/{attempt_id}/answers', response_model=QuizAttemptOut)
def save_answers(
    attempt_id: int,
    payload: QuizAnswersIn,
    db: Session = Depends(get_db),
) -> QuizAttemptOut:
    attempt = db.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail='Attempt not found')
    if _user_key(payload.user) != attempt.user_key:
        raise HTTPException(status_code=403, detail='Attempt belongs to another user')
    if attempt.status != 'in_progress':
        raise HTTPException(status_code=409, detail='Attempt has already been submitted')
    quiz, course = _attempt_quiz(db, attempt)
    try:
        normalized = quizzes.normalize_answers(quiz, payload.answers)
    except quizzes.AnswerValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    attempt.answers_json = json.dumps(normalized, ensure_ascii=False)
    attempt.updated_at = dt.datetime.now(dt.timezone.utc)
    db.commit()
    db.refresh(attempt)
    return _attempt_out(quiz, attempt, course)


@router.post('/attempts/{attempt_id}/submit', response_model=QuizAttemptOut)
def submit_attempt(
    attempt_id: int,
    payload: QuizAttemptSubmitIn,
    db: Session = Depends(get_db),
) -> QuizAttemptOut:
    attempt = db.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail='Attempt not found')
    if _user_key(payload.user) != attempt.user_key:
        raise HTTPException(status_code=403, detail='Attempt belongs to another user')
    if attempt.status != 'in_progress':
        raise HTTPException(status_code=409, detail='Attempt has already been submitted')
    quiz, course = _attempt_quiz(db, attempt)
    raw = payload.answers if payload.answers is not None else quizzes.load_answers(
        attempt.answers_json
    )
    try:
        normalized = quizzes.normalize_answers(quiz, raw)
    except quizzes.AnswerValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    result = quizzes.grade_attempt(quiz, normalized)
    attempt.answers_json = json.dumps(normalized, ensure_ascii=False)
    attempt.status = 'submitted'
    attempt.graded = bool(result['graded'])
    attempt.score = result['score']
    attempt.max_score = result['max_score']
    attempt.submitted_at = dt.datetime.now(dt.timezone.utc)
    attempt.updated_at = attempt.submitted_at
    db.commit()
    db.refresh(attempt)
    # Submitting a quiz is meaningful learning activity for the course.
    learning.record_activity(db, quiz.lesson_id)
    return _attempt_out(quiz, attempt, course)


@router.get('/{quiz_id}/attempts', response_model=list[QuizAttemptOut])
def list_attempts(
    quiz_id: int,
    user: str = Query(default='local'),
    db: Session = Depends(get_db),
) -> list[QuizAttemptOut]:
    quiz = _load_quiz_by_id(db, quiz_id)
    _module, course = _context(db, quiz)
    rows = db.scalars(
        select(QuizAttempt)
        .where(QuizAttempt.quiz_id == quiz.id, QuizAttempt.user_key == _user_key(user))
        .order_by(QuizAttempt.id.desc())
    ).all()
    return [_attempt_out(quiz, attempt, course) for attempt in rows]


@router.post('/{quiz_id}/attempts', response_model=QuizAttemptOut)
def create_attempt(
    quiz_id: int,
    payload: QuizAttemptCreateIn,
    db: Session = Depends(get_db),
) -> QuizAttemptOut:
    quiz = _load_quiz_by_id(db, quiz_id)
    _module, course = _context(db, quiz)
    user_key = _user_key(payload.user)
    latest = db.scalar(
        select(QuizAttempt)
        .where(QuizAttempt.quiz_id == quiz.id, QuizAttempt.user_key == user_key)
        .order_by(QuizAttempt.id.desc())
        .limit(1)
    )
    if not payload.retry and latest is not None and latest.status == 'in_progress':
        return _attempt_out(quiz, latest, course)
    if payload.retry and latest is not None and latest.status == 'in_progress':
        latest.status = 'abandoned'
        latest.updated_at = dt.datetime.now(dt.timezone.utc)
    attempt = QuizAttempt(
        quiz_id=quiz.id,
        user_key=user_key,
        status='in_progress',
        answers_json='{}',
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return _attempt_out(quiz, attempt, course)

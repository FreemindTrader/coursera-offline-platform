"""Database models.

Lesson progress is attached to a lesson row that the importer upserts by a stable key, so a
library rescan keeps completion state instead of recreating lessons with new identities.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class Course(Base):
    __tablename__ = 'courses'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[str] = mapped_column(String(160), default='')
    slug: Mapped[str] = mapped_column(String(320), default='', index=True)
    title: Mapped[str] = mapped_column(String(500), default='')
    description: Mapped[str] = mapped_column(Text, default='')
    artwork_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str] = mapped_column(String(600), default='')
    local_dir: Mapped[str] = mapped_column(Text, unique=True)
    kind: Mapped[str] = mapped_column(String(24), default='course')
    position: Mapped[int] = mapped_column(Integer, default=0)
    collection_slug: Mapped[str] = mapped_column(String(320), default='', index=True)
    collection_title: Mapped[str] = mapped_column(String(500), default='')
    provider: Mapped[str] = mapped_column(String(300), default='')
    imported_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow
    )

    modules: Mapped[list['Module']] = relationship(
        back_populates='course',
        cascade='all, delete-orphan',
        order_by='Module.position',
    )
    state: Mapped['CourseState | None'] = relationship(
        back_populates='course', cascade='all, delete-orphan', uselist=False
    )


class Module(Base):
    __tablename__ = 'modules'
    __table_args__ = (UniqueConstraint('course_id', 'position', name='uq_module_position'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey('courses.id', ondelete='CASCADE'), index=True
    )
    source_id: Mapped[str] = mapped_column(String(160), default='')
    title: Mapped[str] = mapped_column(String(500), default='')
    description: Mapped[str] = mapped_column(Text, default='')
    position: Mapped[int] = mapped_column(Integer, default=1)

    course: Mapped[Course] = relationship(back_populates='modules')
    lessons: Mapped[list['Lesson']] = relationship(
        back_populates='module',
        cascade='all, delete-orphan',
        order_by='Lesson.position',
    )


class Lesson(Base):
    __tablename__ = 'lessons'
    __table_args__ = (UniqueConstraint('module_id', 'position', name='uq_lesson_position'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    module_id: Mapped[int] = mapped_column(
        ForeignKey('modules.id', ondelete='CASCADE'), index=True
    )
    source_id: Mapped[str] = mapped_column(String(160), default='')
    stable_key: Mapped[str] = mapped_column(String(700), default='', index=True)
    title: Mapped[str] = mapped_column(String(700), default='')
    group_title: Mapped[str] = mapped_column(String(700), default='')
    lesson_type: Mapped[str] = mapped_column(String(24), default='reading')
    position: Mapped[int] = mapped_column(Integer, default=1)
    duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    available: Mapped[bool] = mapped_column(Boolean, default=True)

    module: Mapped[Module] = relationship(back_populates='lessons')
    resources: Mapped[list['Resource']] = relationship(
        back_populates='lesson',
        cascade='all, delete-orphan',
        order_by='Resource.position',
    )
    progress: Mapped['LessonProgress | None'] = relationship(
        back_populates='lesson', cascade='all, delete-orphan', uselist=False
    )
    quiz: Mapped['Quiz | None'] = relationship(
        back_populates='lesson', cascade='all, delete-orphan', uselist=False
    )


class Quiz(Base):
    """A normalized offline quiz parsed from a downloaded dl_coursera quiz page.

    Raw quiz HTML remains on disk at ``source_path`` for traceability; this row and its
    questions hold the versioned normalized representation. ``grading_available`` is only
    true when local answer metadata exists for every question; downloaded Coursera quiz
    pages never contain official answer keys.
    """

    __tablename__ = 'quizzes'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey('lessons.id', ondelete='CASCADE'), unique=True, index=True
    )
    title: Mapped[str] = mapped_column(String(700), default='')
    description_html: Mapped[str] = mapped_column(Text, default='')
    source_path: Mapped[str] = mapped_column(Text, default='')
    source_format: Mapped[str] = mapped_column(String(64), default='dl_coursera-html-v1')
    format_version: Mapped[str] = mapped_column(String(24), default='quiz-v1')
    source_hash: Mapped[str] = mapped_column(String(64), default='')
    grading_available: Mapped[bool] = mapped_column(Boolean, default=False)
    grading_mode: Mapped[str] = mapped_column(String(24), default='ungraded')
    warnings_json: Mapped[str] = mapped_column(Text, default='[]')
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow
    )

    lesson: Mapped[Lesson] = relationship(back_populates='quiz')
    questions: Mapped[list['QuizQuestion']] = relationship(
        back_populates='quiz',
        cascade='all, delete-orphan',
        order_by='QuizQuestion.position',
    )
    attempts: Mapped[list['QuizAttempt']] = relationship(
        back_populates='quiz', cascade='all, delete-orphan'
    )
    feedback_snapshots: Mapped[list['QuizFeedbackSnapshot']] = relationship(
        back_populates='quiz',
        cascade='all, delete-orphan',
        order_by='QuizFeedbackSnapshot.id',
    )


class QuizQuestion(Base):
    __tablename__ = 'quiz_questions'
    __table_args__ = (
        UniqueConstraint('quiz_id', 'question_key', name='uq_quiz_question_key'),
        UniqueConstraint('quiz_id', 'position', name='uq_quiz_question_position'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quiz_id: Mapped[int] = mapped_column(
        ForeignKey('quizzes.id', ondelete='CASCADE'), index=True
    )
    question_key: Mapped[str] = mapped_column(String(160), default='')
    source_id: Mapped[str] = mapped_column(String(160), default='')
    position: Mapped[int] = mapped_column(Integer, default=1)
    question_type: Mapped[str] = mapped_column(String(32), default='text')
    prompt_html: Mapped[str] = mapped_column(Text, default='')
    points: Mapped[float] = mapped_column(Float, default=1.0)
    # Local answer metadata only; imported Coursera HTML never provides these.
    # Official verified Coursera answers are stored per snapshot in quiz_feedback_questions.
    correct_options_json: Mapped[str] = mapped_column(Text, default='[]')
    accepted_answers_json: Mapped[str] = mapped_column(Text, default='[]')
    numeric_tolerance: Mapped[float | None] = mapped_column(Float, nullable=True)
    explanation_html: Mapped[str] = mapped_column(Text, default='')

    quiz: Mapped[Quiz] = relationship(back_populates='questions')
    options: Mapped[list['QuizOption']] = relationship(
        back_populates='question',
        cascade='all, delete-orphan',
        order_by='QuizOption.position',
    )


class QuizOption(Base):
    __tablename__ = 'quiz_options'
    __table_args__ = (
        UniqueConstraint('question_id', 'option_key', name='uq_quiz_option_key'),
        UniqueConstraint('question_id', 'position', name='uq_quiz_option_position'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey('quiz_questions.id', ondelete='CASCADE'), index=True
    )
    option_key: Mapped[str] = mapped_column(String(64), default='')
    position: Mapped[int] = mapped_column(Integer, default=1)
    text_html: Mapped[str] = mapped_column(Text, default='')

    question: Mapped[QuizQuestion] = relationship(back_populates='options')


class QuizAttempt(Base):
    __tablename__ = 'quiz_attempts'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quiz_id: Mapped[int] = mapped_column(
        ForeignKey('quizzes.id', ondelete='CASCADE'), index=True
    )
    user_key: Mapped[str] = mapped_column(String(120), default='local', index=True)
    status: Mapped[str] = mapped_column(String(24), default='in_progress')
    answers_json: Mapped[str] = mapped_column(Text, default='{}')
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    graded: Mapped[bool] = mapped_column(Boolean, default=False)
    started_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)
    submitted_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow
    )

    quiz: Mapped[Quiz] = relationship(back_populates='attempts')


class QuizFeedbackSnapshot(Base):
    """One imported official Coursera post-submission feedback document.

    Snapshots are kept per quiz so a newer submission never overwrites earlier evidence;
    exactly one snapshot per quiz is marked current for grading and API display.
    """

    __tablename__ = 'quiz_feedback_snapshots'
    __table_args__ = (
        UniqueConstraint('quiz_id', 'snapshot_key', name='uq_quiz_feedback_snapshot_key'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quiz_id: Mapped[int] = mapped_column(
        ForeignKey('quizzes.id', ondelete='CASCADE'), index=True
    )
    snapshot_key: Mapped[str] = mapped_column(String(160), default='')
    source: Mapped[str] = mapped_column(String(64), default='coursera_attempt_review')
    source_path: Mapped[str] = mapped_column(Text, default='')
    source_hash: Mapped[str] = mapped_column(String(64), default='')
    feedback_status: Mapped[str] = mapped_column(String(24), default='unavailable')
    feedback_id: Mapped[str] = mapped_column(String(160), default='')
    submission_id: Mapped[str] = mapped_column(String(160), default='')
    attempt_id: Mapped[str] = mapped_column(String(160), default='')
    latest_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    highest_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    verified_question_count: Mapped[int] = mapped_column(Integer, default=0)
    total_question_count: Mapped[int] = mapped_column(Integer, default=0)
    fetched_at: Mapped[str] = mapped_column(String(64), default='')
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    document_json: Mapped[str] = mapped_column(Text, default='{}')
    imported_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow
    )

    quiz: Mapped[Quiz] = relationship(back_populates='feedback_snapshots')
    questions: Mapped[list['QuizFeedbackQuestion']] = relationship(
        back_populates='snapshot',
        cascade='all, delete-orphan',
        order_by='QuizFeedbackQuestion.part_position',
    )


class QuizFeedbackQuestion(Base):
    """Normalized official feedback for one question inside a snapshot."""

    __tablename__ = 'quiz_feedback_questions'
    __table_args__ = (
        UniqueConstraint(
            'snapshot_id', 'question_key', name='uq_quiz_feedback_question_key'
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey('quiz_feedback_snapshots.id', ondelete='CASCADE'), index=True
    )
    question_key: Mapped[str] = mapped_column(String(160), default='')
    part_id: Mapped[str] = mapped_column(String(320), default='')
    part_position: Mapped[int] = mapped_column(Integer, default=0)
    question_type: Mapped[str] = mapped_column(String(160), default='')
    kind: Mapped[str] = mapped_column(String(32), default='unknown')
    correctness: Mapped[str] = mapped_column(String(32), default='')
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    answer_status: Mapped[str] = mapped_column(String(24), default='unknown')
    # Local option keys mapped by option position, never guessed from a rejected pick.
    correct_options_json: Mapped[str] = mapped_column(Text, default='[]')
    accepted_answers_json: Mapped[str] = mapped_column(Text, default='[]')
    selected_option_ids_json: Mapped[str] = mapped_column(Text, default='[]')
    selected_option_keys_json: Mapped[str] = mapped_column(Text, default='[]')
    selected_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    options_json: Mapped[str] = mapped_column(Text, default='[]')
    feedback_html: Mapped[str] = mapped_column(Text, default='')
    feedback_text: Mapped[str] = mapped_column(Text, default='')
    feedback_source: Mapped[str] = mapped_column(String(64), default='coursera_attempt_review')

    snapshot: Mapped[QuizFeedbackSnapshot] = relationship(back_populates='questions')


class Resource(Base):
    __tablename__ = 'resources'
    __table_args__ = (UniqueConstraint('lesson_id', 'kind', 'path', name='uq_resource'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey('lessons.id', ondelete='CASCADE'), index=True
    )
    kind: Mapped[str] = mapped_column(String(32), default='attachment')
    path: Mapped[str] = mapped_column(Text, default='')
    language: Mapped[str] = mapped_column(String(24), default='')
    mime: Mapped[str] = mapped_column(String(160), default='')
    available: Mapped[bool] = mapped_column(Boolean, default=True)
    position: Mapped[int] = mapped_column(Integer, default=0)

    lesson: Mapped[Lesson] = relationship(back_populates='resources')


class LessonProgress(Base):
    __tablename__ = 'lesson_progress'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey('lessons.id', ondelete='CASCADE'), unique=True, index=True
    )
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    position_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow
    )

    lesson: Mapped[Lesson] = relationship(back_populates='progress')


class CourseState(Base):
    __tablename__ = 'course_state'

    course_id: Mapped[int] = mapped_column(
        ForeignKey('courses.id', ondelete='CASCADE'), primary_key=True
    )
    last_lesson_id: Mapped[int | None] = mapped_column(
        ForeignKey('lessons.id', ondelete='SET NULL'), nullable=True
    )
    last_accessed: Mapped[dt.datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow
    )
    # Explicit learning lifecycle; NOT_STARTED courses have no row or no activity.
    learning_status: Mapped[str] = mapped_column(String(24), default='not_started')
    started_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    last_studied_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    paused_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)

    course: Mapped[Course] = relationship(back_populates='state')


class DownloadJob(Base):
    __tablename__ = 'download_jobs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(320), default='')
    url: Mapped[str] = mapped_column(String(600), default='')
    spec: Mapped[bool] = mapped_column(Boolean, default=False)
    destination: Mapped[str] = mapped_column(Text, default='')
    options_json: Mapped[str] = mapped_column(Text, default='{}')
    status: Mapped[str] = mapped_column(String(24), default='queued', index=True)
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    message: Mapped[str] = mapped_column(Text, default='')
    error: Mapped[str] = mapped_column(Text, default='')
    log_path: Mapped[str] = mapped_column(Text, default='')
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)
    started_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class Setting(Base):
    __tablename__ = 'settings'

    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default='')


class Device(Base):
    """A paired client holding the private half of a server-generated ECDSA key pair."""

    __tablename__ = 'devices'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default='')
    public_key_pem: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)
    last_used_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)

    sessions: Mapped[list['DeviceSession']] = relationship(
        back_populates='device', cascade='all, delete-orphan'
    )


class DeviceSession(Base):
    """A bearer token issued after a successful challenge-signature verification."""

    __tablename__ = 'device_sessions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey('devices.id', ondelete='CASCADE'), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime)

    device: Mapped[Device] = relationship(back_populates='sessions')

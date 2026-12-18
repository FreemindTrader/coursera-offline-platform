import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import {
  fetchLearningOverview,
  pauseLearning,
  resumeLearning,
  type LearningCourse,
} from '../api';
import { EmptyState, ErrorPanel, ProgressBar, Spinner } from '../components/ui';

function formatTimestamp(value: string | null): string {
  if (!value) return 'Not studied yet';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

function LearningThumb({ course }: { course: LearningCourse }) {
  const initials =
    course.title.split(/\s+/).filter(Boolean).slice(0, 3).map((word) => word[0]?.toUpperCase()).join('') || 'C';
  const src = course.artwork_url ?? `/api/coursera/poster/${encodeURIComponent(course.slug)}`;
  return (
    <Link
      to={`/courses/${course.course_id}`}
      className="block aspect-[16/9] overflow-hidden bg-slate-100 dark:bg-slate-800"
    >
      <div className="relative h-full w-full bg-gradient-to-br from-brand-800 to-brand-500">
        <span className="absolute inset-0 flex items-center justify-center text-2xl font-semibold tracking-wide text-white/90">
          {initials}
        </span>
        <img
          src={src}
          alt=""
          referrerPolicy="no-referrer"
          className="absolute inset-0 h-full w-full object-cover"
          onError={(event) => {
            (event.currentTarget as HTMLImageElement).style.display = 'none';
          }}
        />
      </div>
    </Link>
  );
}

function StatusBadge({ status }: { status: LearningCourse['learning_status'] }) {
  const labels: Record<LearningCourse['learning_status'], string> = {
    not_started: 'Not started',
    in_progress: 'In progress',
    paused: 'Paused',
    completed: 'Completed',
  };
  const tones: Record<LearningCourse['learning_status'], string> = {
    not_started: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
    in_progress: 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300',
    paused: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300',
    completed: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
  };
  return (
    <span className={`inline-flex w-fit rounded px-2 py-0.5 text-[11px] font-semibold ${tones[status]}`}>
      {labels[status]}
    </span>
  );
}

function LearningMeta({ course }: { course: LearningCourse }) {
  return (
    <dl className="mt-3 space-y-1 text-xs text-slate-500 dark:text-slate-400">
      <div>
        <dt className="sr-only">Last studied</dt>
        <dd>
          Last studied{' '}
          {course.last_studied_at ? (
            <time dateTime={course.last_studied_at}>{formatTimestamp(course.last_studied_at)}</time>
          ) : (
            'Not studied yet'
          )}
        </dd>
      </div>
      <div>
        <dt className="sr-only">Last accessed lesson</dt>
        <dd className="break-words">
          Last accessed lesson: {course.last_lesson_title || 'No lesson accessed yet'}
        </dd>
      </div>
      <div>
        <dt className="sr-only">Lessons completed</dt>
        <dd>
          {course.completed_count} of {course.lesson_count} lessons completed
        </dd>
      </div>
    </dl>
  );
}

function Progress({ course }: { course: LearningCourse }) {
  return (
    <div className="mt-3">
      <p className="text-xs text-slate-500 dark:text-slate-400">
        Learning progress: {Math.round(course.progress_percent)}%
      </p>
      <div className="mt-2 flex items-center gap-2">
        <ProgressBar value={course.progress_percent} />
        <span className="w-9 shrink-0 text-right text-xs font-medium text-slate-500 dark:text-slate-400">
          {Math.round(course.progress_percent)}%
        </span>
      </div>
    </div>
  );
}

export function CurrentLearningPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const overview = useQuery({
    queryKey: ['learning', 'current'],
    queryFn: fetchLearningOverview,
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ['learning'] });
    void queryClient.invalidateQueries({ queryKey: ['courses'] });
    void queryClient.invalidateQueries({ queryKey: ['programs'] });
  };

  const resume = useMutation({
    mutationFn: (course: LearningCourse) => resumeLearning(course.course_id),
    onSuccess: (updated) => {
      invalidate();
      const lesson = updated.resume_lesson_id;
      navigate(
        lesson
          ? `/courses/${updated.course_id}/learn/${lesson}`
          : `/courses/${updated.course_id}`,
      );
    },
  });

  const pause = useMutation({
    mutationFn: (course: LearningCourse) => pauseLearning(course.course_id),
    onSuccess: invalidate,
  });

  if (overview.isLoading) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
        <Spinner label="Loading your learning…" />
      </div>
    );
  }
  if (overview.isError) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
        <ErrorPanel error={overview.error} retry={() => overview.refetch()} />
      </div>
    );
  }

  const active = overview.data?.continue_learning ?? [];
  const history = overview.data?.history ?? [];
  const actionError = resume.isError ? resume.error : pause.isError ? pause.error : null;

  return (
    <div className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
          Current Learning
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Continue where you left off and track your learning journey.
        </p>
      </div>

      {actionError ? (
        <p
          role="alert"
          className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-sm text-rose-800 dark:border-rose-900 dark:bg-rose-950 dark:text-rose-300"
        >
          {actionError instanceof Error ? actionError.message : 'Could not update learning status.'}
        </p>
      ) : null}

      <section className="mt-8" aria-labelledby="continue-learning-heading">
        <div>
          <h2
            id="continue-learning-heading"
            className="text-lg font-semibold text-slate-900 dark:text-slate-100"
          >
            Continue Learning
          </h2>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Courses you are actively studying, most recently studied first.
          </p>
        </div>
        {active.length === 0 ? (
          <div className="mt-4">
            <EmptyState
              title="No courses in progress yet."
              action={
                <Link to="/my-courses" className="btn-primary">
                  Browse My Courses
                </Link>
              }
            >
              Start a downloaded course from My Courses and it will appear here.
            </EmptyState>
          </div>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {active.map((course) => {
              const resuming = resume.isPending && resume.variables?.course_id === course.course_id;
              const pausing = pause.isPending && pause.variables?.course_id === course.course_id;
              return (
                <article
                  key={course.course_id}
                  className="card group flex min-w-0 flex-col overflow-hidden transition-shadow hover:shadow-lg"
                >
                  <LearningThumb course={course} />
                  <div className="flex min-w-0 flex-1 flex-col p-4">
                    <p className="line-clamp-1 text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
                      {course.provider || 'Provider not listed'}
                    </p>
                    <Link
                      to={`/courses/${course.course_id}`}
                      className="break-words text-base font-semibold leading-snug text-slate-900 group-hover:text-brand-700 dark:text-slate-100 dark:group-hover:text-brand-300"
                    >
                      {course.title}
                    </Link>
                    <div className="mt-2">
                      <StatusBadge status={course.learning_status} />
                    </div>
                    <Progress course={course} />
                    <LearningMeta course={course} />
                    <div className="mt-auto space-y-2 pt-4">
                      <button
                        className="btn-primary w-full"
                        onClick={() => resume.mutate(course)}
                        disabled={resuming || pausing}
                      >
                        {resuming ? 'Resuming…' : 'Resume Learning'}
                      </button>
                      <button
                        className="btn-secondary w-full"
                        onClick={() => pause.mutate(course)}
                        disabled={resuming || pausing}
                      >
                        {pausing ? 'Pausing…' : 'Pause Learning'}
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>

      <section className="mt-12" aria-labelledby="learning-history-heading">
        <div>
          <h2
            id="learning-history-heading"
            className="text-lg font-semibold text-slate-900 dark:text-slate-100"
          >
            Learning History
          </h2>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Paused and completed courses, most recently studied first.
          </p>
        </div>
        {history.length === 0 ? (
          <div className="mt-4">
            <EmptyState title="No learning history yet">
              Your learning history will appear here after you start studying.
            </EmptyState>
          </div>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {history.map((course) => {
              const resuming = resume.isPending && resume.variables?.course_id === course.course_id;
              const completed = course.learning_status === 'completed';
              return (
                <article
                  key={course.course_id}
                  className="card group flex min-w-0 flex-col overflow-hidden transition-shadow hover:shadow-lg"
                >
                  <LearningThumb course={course} />
                  <div className="flex min-w-0 flex-1 flex-col p-4">
                    <p className="line-clamp-1 text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
                      {course.provider || 'Provider not listed'}
                    </p>
                    <Link
                      to={`/courses/${course.course_id}`}
                      className="break-words text-base font-semibold leading-snug text-slate-900 group-hover:text-brand-700 dark:text-slate-100 dark:group-hover:text-brand-300"
                    >
                      {course.title}
                    </Link>
                    <div className="mt-2">
                      <StatusBadge status={course.learning_status} />
                    </div>
                    <Progress course={course} />
                    <LearningMeta course={course} />
                    <div className="mt-auto space-y-2 pt-4">
                      {completed ? (
                        <Link to={`/courses/${course.course_id}`} className="btn-primary w-full">
                          Review Course
                        </Link>
                      ) : (
                        <button
                          className="btn-primary w-full"
                          onClick={() => resume.mutate(course)}
                          disabled={resuming}
                        >
                          {resuming ? 'Resuming…' : 'Resume Learning'}
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}

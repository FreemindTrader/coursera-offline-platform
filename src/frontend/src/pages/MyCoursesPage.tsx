import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  cancelDownload,
  createDownload,
  fetchAuthStatus,
  fetchCourses,
  fetchDownloads,
  fetchEnrolledCourses,
  fetchLearningOverview,
  fetchPrograms,
  fetchSettings,
  resumeLearning as apiResumeLearning,
  retryDownload,
  startLearning as apiStartLearning,
  type AuthStatus,
  type CourseSummary,
  type DownloadJob,
  type EnrolledCourse,
  type EnrolledProgram,
  type LearningCourse,
  type Program,
  type Settings,
} from '../api';
import { DashboardCard } from '../components/DashboardCard';
import { EmptyState, ProgressBar, Spinner } from '../components/ui';
import { buildCourseCards } from '../lib/courseStates';

export const SPECIALIZATIONS_STORAGE_KEY = 'project-ian:my-courses:specializations-expanded';

function readSpecializationsExpanded(): boolean {
  try {
    return window.localStorage.getItem(SPECIALIZATIONS_STORAGE_KEY) === 'true';
  } catch {
    return false;
  }
}

function persistSpecializationsExpanded(expanded: boolean): void {
  try {
    window.localStorage.setItem(SPECIALIZATIONS_STORAGE_KEY, expanded ? 'true' : 'false');
  } catch {
    // localStorage can be unavailable or full; the toggle still works for this session.
  }
}

function downloadOptions(settings: Settings | undefined) {
  return {
    quizzes: settings?.download_quizzes === 'true',
    reading_audio: settings?.download_reading_audio === 'true',
    subtitles: settings?.subtitle_languages || 'en',
  };
}

function ProgramCard({ program }: { program: Program }) {
  const to = `/programs/${encodeURIComponent(program.collection_slug)}`;
  const initials = program.title.split(/\s+/).slice(0, 3).map((word) => word[0]?.toUpperCase()).join('') || 'C';
  const src = program.artwork_url ?? `/api/coursera/poster/${encodeURIComponent(program.collection_slug)}?type=program`;
  return (
    <article className="card group flex min-w-0 flex-col overflow-hidden transition-shadow hover:shadow-lg">
      <Link to={to} className="block aspect-[16/9] overflow-hidden bg-slate-100 dark:bg-slate-800">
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
      <div className="flex min-w-0 flex-1 flex-col p-4">
        <p className="text-xs font-medium uppercase tracking-wide text-brand-700 dark:text-brand-300">
          Specialization · {program.course_count} courses
        </p>
        <Link to={to} className="break-words text-base font-semibold leading-snug text-slate-900 group-hover:text-brand-700 dark:text-slate-100 dark:group-hover:text-brand-300">
          {program.title}
        </Link>
        <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Learning Progress: {Math.round(program.progress_percent)}%
        </p>
        <div className="mt-2 flex items-center gap-2">
          <ProgressBar value={program.progress_percent} />
        </div>
        <div className="mt-auto pt-4">
          <Link to={to} className="btn-primary w-full">
            View Courses
          </Link>
        </div>
      </div>
    </article>
  );
}

const ACTIVE_JOB_STATES = new Set(['queued', 'running', 'importing']);

function OnlineProgramCard({
  program,
  job,
  onDownloadAll,
  onRetry,
  pending,
  error,
}: {
  program: EnrolledProgram;
  job?: DownloadJob;
  onDownloadAll: (slug: string) => void;
  onRetry: (jobId: number) => void;
  pending: boolean;
  error?: string | null;
}) {
  const initials = program.title.split(/\s+/).slice(0, 3).map((word) => word[0]?.toUpperCase()).join('') || 'C';
  // Never hotlink Coursera's CDN: the poster endpoint caches the cover on the server.
  const src = `/api/coursera/poster/${encodeURIComponent(program.slug)}?type=program`;
  const allInLibrary = program.course_count > 0 && program.in_library_courses >= program.course_count;
  const active = Boolean(job && ACTIVE_JOB_STATES.has(job.status));
  const failed = job?.status === 'failed';
  return (
    <article className="card group flex min-w-0 flex-col overflow-hidden transition-shadow hover:shadow-lg">
      <div className="block aspect-[16/9] overflow-hidden bg-slate-100 dark:bg-slate-800">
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
      </div>
      <div className="flex min-w-0 flex-1 flex-col p-4">
        {program.partner_name ? (
          <p className="line-clamp-1 text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
            {program.partner_name}
          </p>
        ) : null}
        <p className="break-words text-base font-semibold leading-snug text-slate-900 dark:text-slate-100">{program.title}</p>
        {program.description ? (
          <p className="mt-1 line-clamp-2 text-sm text-slate-600 dark:text-slate-400">{program.description}</p>
        ) : null}
        <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Specialization · {program.course_count} courses
          {program.in_library_courses > 0
            ? ` · ${program.in_library_courses} of ${program.course_count} in your library`
            : ''}
        </p>
        {active ? (
          <>
            <div className="mt-2 flex items-center gap-2">
              <ProgressBar value={job?.progress ?? 0} />
              <span className="w-9 shrink-0 text-right text-xs font-medium text-slate-500 dark:text-slate-400">
                {Math.round(job?.progress ?? 0)}%
              </span>
            </div>
            {job?.status === 'importing' ? (
              <p className="mt-1 text-xs text-amber-700 dark:text-amber-300">Preparing course…</p>
            ) : null}
          </>
        ) : null}
        {error ? (
          <p className="mt-2 break-words text-xs text-rose-700 dark:text-rose-400">{error}</p>
        ) : null}
        <div className="mt-auto space-y-2 pt-4">
          {active ? (
            <Link to="/downloads" className="btn-secondary w-full">View Progress</Link>
          ) : failed && job ? (
            <>
              {job.error ? (
                <p className="line-clamp-1 text-xs text-rose-700 dark:text-rose-400" title={job.error}>
                  {job.error}
                </p>
              ) : null}
              <button className="btn-primary w-full" onClick={() => onRetry(job.id)}>Retry Download</button>
            </>
          ) : allInLibrary ? (
            <span className="inline-flex w-full items-center justify-center rounded-lg bg-emerald-100 px-3 py-2 text-sm font-medium text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
              All courses in your library
            </span>
          ) : (
            <button className="btn-primary w-full" disabled={pending} onClick={() => onDownloadAll(program.slug)}>
              {pending ? 'Starting…' : program.in_library_courses > 0 ? 'Download remaining courses' : 'Download all courses'}
            </button>
          )}
        </div>
      </div>
    </article>
  );
}

function AuthBanner({ auth }: { auth: AuthStatus | undefined }) {
  const navigate = useNavigate();
  if (!auth || auth.authenticated || auth.login_in_progress) return null;
  return (
    <div className="mt-6 rounded-xl border border-amber-300 bg-amber-50 p-5 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-200">
      <p className="font-semibold">
        {auth.cookies_exists ? 'Your Coursera session has expired' : 'Coursera is not connected'}
      </p>
      <p className="mt-1">
        {auth.error ?? 'Log in to see your enrolled courses and download new ones.'} Downloaded
        courses below remain fully available offline.
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <button className="btn-primary" onClick={() => navigate('/login')}>
          {auth.cookies_exists ? 'Reconnect to Coursera' : 'Login to Coursera'}
        </button>
        <Link to="/slug-dl" className="btn-secondary">Download by slug instead</Link>
      </div>
    </div>
  );
}

function cardMatches(card: { title: string; slug: string; provider: string; partner_name: string | null; program_titles: string[] }, needle: string) {
  return `${card.title} ${card.slug} ${card.provider} ${card.partner_name ?? ''} ${card.program_titles.join(' ')}`
    .toLowerCase()
    .includes(needle);
}

export function MyCoursesPage() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [specializationsExpanded, setSpecializationsExpanded] = useState(readSpecializationsExpanded);

  const auth = useQuery<AuthStatus>({
    queryKey: ['auth'],
    queryFn: () => fetchAuthStatus(true),
    refetchInterval: 15_000,
  });
  const enrolled = useQuery({
    queryKey: ['coursera', 'enrolled'],
    // Revalidate against Coursera on every visit so new subscriptions made on
    // coursera.org show up immediately (cached data is shown while it runs).
    queryFn: () => fetchEnrolledCourses('', true),
    refetchOnMount: 'always',
  });
  const courses = useQuery({ queryKey: ['courses'], queryFn: () => fetchCourses() });
  const programs = useQuery({ queryKey: ['programs'], queryFn: fetchPrograms });
  const settings = useQuery({ queryKey: ['settings'], queryFn: fetchSettings });
  const learning = useQuery({
    queryKey: ['learning', 'current'],
    queryFn: fetchLearningOverview,
  });
  const jobs = useQuery<DownloadJob[]>({
    queryKey: ['downloads'],
    queryFn: fetchDownloads,
    refetchInterval: 4000,
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ['coursera', 'enrolled'] });
    void queryClient.invalidateQueries({ queryKey: ['downloads'] });
    void queryClient.invalidateQueries({ queryKey: ['courses'] });
    void queryClient.invalidateQueries({ queryKey: ['programs'] });
    void queryClient.invalidateQueries({ queryKey: ['health'] });
    void queryClient.invalidateQueries({ queryKey: ['learning'] });
  };

  const download = useMutation({
    mutationFn: (slug: string) =>
      createDownload({
        url: `https://www.coursera.org/learn/${slug}`,
        options: downloadOptions(settings.data),
      }),
    onSuccess: invalidate,
  });
  const downloadAll = useMutation({
    mutationFn: (slug: string) =>
      createDownload({
        url: `https://www.coursera.org/specializations/${slug}`,
        options: downloadOptions(settings.data),
      }),
    onSuccess: invalidate,
  });
  const cancel = useMutation({
    mutationFn: (jobId: number) => cancelDownload(jobId),
    onSuccess: invalidate,
  });
  const retry = useMutation({
    mutationFn: (jobId: number) => retryDownload(jobId),
    onSuccess: invalidate,
  });

  const openLearning = (course: LearningCourse) => {
    const lesson = course.resume_lesson_id;
    navigate(
      lesson ? `/courses/${course.course_id}/learn/${lesson}` : `/courses/${course.course_id}`,
    );
  };

  const startCourse = useMutation({
    mutationFn: (courseId: number) => apiStartLearning(courseId),
    onSuccess: (updated) => {
      invalidate();
      openLearning(updated);
    },
  });
  const resumeCourse = useMutation({
    mutationFn: (courseId: number) => apiResumeLearning(courseId),
    onSuccess: (updated) => {
      invalidate();
      openLearning(updated);
    },
  });

  // When a download finishes importing, refresh the library without a page reload.
  const previousJobStatuses = useRef<Map<number, string>>(new Map());
  useEffect(() => {
    const list = jobs.data;
    if (!list) return;
    const previous = previousJobStatuses.current;
    let libraryChanged = false;
    for (const job of list) {
      const before = previous.get(job.id);
      if (before && before !== job.status && (job.status === 'importing' || job.status === 'completed')) {
        libraryChanged = true;
      }
      previous.set(job.id, job.status);
    }
    if (libraryChanged) {
      void queryClient.invalidateQueries({ queryKey: ['courses'] });
      void queryClient.invalidateQueries({ queryKey: ['programs'] });
      void queryClient.invalidateQueries({ queryKey: ['coursera', 'enrolled'] });
      void queryClient.invalidateQueries({ queryKey: ['health'] });
      void queryClient.invalidateQueries({ queryKey: ['learning'] });
    }
  }, [jobs.data, queryClient]);

  const learningCourses = useMemo<LearningCourse[]>(
    () => [
      ...(learning.data?.continue_learning ?? []),
      ...(learning.data?.history ?? []),
    ],
    [learning.data],
  );

  const { available, managing, downloaded } = useMemo(
    () =>
      buildCourseCards(
        (enrolled.data?.courses ?? []) as EnrolledCourse[],
        (courses.data?.courses ?? []) as CourseSummary[],
        jobs.data ?? [],
        {
          programs: enrolled.data?.programs ?? [],
          learning: learningCourses,
        },
      ),
    [enrolled.data, courses.data, jobs.data, learningCourses],
  );

  const needle = query.trim().toLowerCase();
  const filteredAvailable = useMemo(
    () => (needle ? available.filter((card) => cardMatches(card, needle)) : available),
    [available, needle],
  );
  const filteredManaging = useMemo(
    () => (needle ? managing.filter((card) => cardMatches(card, needle)) : managing),
    [managing, needle],
  );
  const filteredDownloaded = useMemo(
    () => (needle ? downloaded.filter((card) => cardMatches(card, needle)) : downloaded),
    [downloaded, needle],
  );

  const programCards = useMemo(() => {
    const list = programs.data?.programs ?? [];
    return needle
      ? list.filter((program) => `${program.title} ${program.collection_slug}`.toLowerCase().includes(needle))
      : list;
  }, [programs.data, needle]);

  // Enrolled specializations/certificates from Coursera that are not in the local
  // library yet. Coursera only reports one course membership for progressive ("subscribe
  // to the certificate") enrollments, so the backend expands each enrolled course into
  // its containing programs. To avoid flooding the dashboard with programs that merely
  // contain a well-known course, only programs whose entry (first) course is one the
  // user is enrolled in are shown, without duplicates of local programs or titles.
  const localProgramSlugs = useMemo(
    () => new Set((programs.data?.programs ?? []).map((program) => program.collection_slug)),
    [programs.data],
  );
  const localProgramTitles = useMemo(
    () => new Set((programs.data?.programs ?? []).map((program) => program.title.trim().toLowerCase())),
    [programs.data],
  );
  const enrolledSlugs = useMemo(
    () => new Set((enrolled.data?.courses ?? []).map((course) => course.slug)),
    [enrolled.data],
  );
  const onlinePrograms = useMemo(() => {
    const candidates = (enrolled.data?.programs ?? [])
      .filter((program) => !localProgramSlugs.has(program.slug))
      .filter((program) => program.in_library_courses < program.course_count)
      .filter((program) => program.courses.length > 0 && enrolledSlugs.has(program.courses[0].slug))
      .sort((a, b) => b.in_library_courses - a.in_library_courses || b.course_count - a.course_count);
    const seenTitles = new Set(localProgramTitles);
    const unique = candidates.filter((program) => {
      const title = program.title.trim().toLowerCase();
      if (seenTitles.has(title)) return false;
      seenTitles.add(title);
      return true;
    });
    return needle
      ? unique.filter((program) =>
          `${program.title} ${program.slug} ${program.partner_name ?? ''}`.toLowerCase().includes(needle),
        )
      : unique;
  }, [enrolled.data, localProgramSlugs, localProgramTitles, enrolledSlugs, needle]);

  const programCount = programCards.length + onlinePrograms.length;

  // Latest download job per slug so program cards can show live download state.
  const latestJobBySlug = useMemo(() => {
    const map = new Map<string, DownloadJob>();
    for (const job of jobs.data ?? []) {
      const existing = map.get(job.slug);
      if (!existing || job.id > existing.id) map.set(job.slug, job);
    }
    return map;
  }, [jobs.data]);

  const toggleSpecializations = () => {
    setSpecializationsExpanded((current) => {
      const next = !current;
      persistSpecializationsExpanded(next);
      return next;
    });
  };

  if (enrolled.isLoading || courses.isLoading || programs.isLoading) {
    return <div className="mx-auto max-w-7xl px-4 py-8"><Spinner label="Loading your courses…" /></div>;
  }

  const syncError = enrolled.data?.error ?? (enrolled.isError ? (enrolled.error instanceof Error ? enrolled.error.message : 'Could not refresh enrollments.') : null);
  const actionError = startCourse.isError
    ? startCourse.error
    : resumeCourse.isError
      ? resumeCourse.error
      : download.isError
        ? download.error
        : cancel.isError
          ? cancel.error
          : retry.isError
            ? retry.error
            : null;

  return (
    <div className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">My Courses</h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Your learning programs, enrolled courses and downloads — download and continue learning offline.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search courses and programs"
            aria-label="Search courses and programs"
            className="w-56 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
          />
          <button
            className="btn-secondary"
            onClick={() => {
              void queryClient.invalidateQueries({ queryKey: ['coursera', 'enrolled'] });
              void queryClient.invalidateQueries({ queryKey: ['courses'] });
              void queryClient.invalidateQueries({ queryKey: ['programs'] });
              void queryClient.invalidateQueries({ queryKey: ['learning'] });
              void queryClient.invalidateQueries({ queryKey: ['auth'] });
            }}
          >
            Refresh
          </button>
        </div>
      </div>

      <AuthBanner auth={auth.data} />

      {syncError ? (
        <div
          role="alert"
          className="mt-6 rounded-xl border border-rose-300 bg-rose-50 p-5 text-sm text-rose-900 dark:border-rose-800 dark:bg-rose-950 dark:text-rose-200"
        >
          <p className="font-semibold">Could not refresh Coursera enrollments</p>
          <p className="mt-1 break-words">{syncError}</p>
          <p className="mt-1">Showing the last known course list.</p>
        </div>
      ) : null}

      {actionError ? (
        <p
          role="alert"
          className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-sm text-rose-800 dark:border-rose-900 dark:bg-rose-950 dark:text-rose-300"
        >
          {actionError instanceof Error ? actionError.message : 'The action could not be completed.'}
        </p>
      ) : null}

      <section id="available-to-download" className="mt-8 scroll-mt-4" aria-labelledby="available-heading">
        <h2 id="available-heading" className="text-lg font-semibold text-slate-900 dark:text-slate-100">
          Available to Download ({available.length})
        </h2>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Courses in your Coursera account that are ready to download for offline learning.
        </p>
        {available.length === 0 ? (
          <div className="mt-4">
            {enrolled.data?.authenticated ? (
              <EmptyState title="All discovered courses are already downloaded." />
            ) : (
              <EmptyState title="No courses available to download yet">
                Connect to Coursera and refresh enrollments to discover courses you can download.
              </EmptyState>
            )}
          </div>
        ) : filteredAvailable.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500 dark:text-slate-400">No courses match your search.</p>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {filteredAvailable.map((card) => (
              <DashboardCard
                key={card.slug}
                card={card}
                onDownload={(slug) => download.mutate(slug)}
                onCancel={(jobId) => cancel.mutate(jobId)}
                onRetry={(jobId) => retry.mutate(jobId)}
              />
            ))}
          </div>
        )}
      </section>

      {programCount > 0 ? (
        <section className="mt-10" aria-labelledby="specializations-heading">
          <h2 id="specializations-heading" className="text-lg font-semibold text-slate-900 dark:text-slate-100">
            <button
              type="button"
              className="flex w-full items-center gap-2 text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 dark:focus-visible:ring-offset-slate-950 sm:w-auto"
              aria-expanded={specializationsExpanded}
              aria-controls="specializations-panel"
              onClick={toggleSpecializations}
            >
              <span>Specializations &amp; Certificates ({programCount})</span>
              <svg
                className={`h-4 w-4 shrink-0 text-slate-400 transition-transform ${specializationsExpanded ? 'rotate-180' : ''}`}
                viewBox="0 0 20 20"
                fill="currentColor"
                aria-hidden
              >
                <path d="M5.3 7.3a1 1 0 0 1 1.4 0L10 10.6l3.3-3.3a1 1 0 1 1 1.4 1.4l-4 4a1 1 0 0 1-1.4 0l-4-4a1 1 0 0 1 0-1.4Z" />
              </svg>
            </button>
          </h2>
          {specializationsExpanded ? (
            <div
              id="specializations-panel"
              className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
            >
              {programCards.map((program) => (
                <ProgramCard key={program.collection_slug} program={program} />
              ))}
              {onlinePrograms.map((program) => (
                <OnlineProgramCard
                  key={program.slug}
                  program={program}
                  job={latestJobBySlug.get(program.slug)}
                  onDownloadAll={(slug) => downloadAll.mutate(slug)}
                  onRetry={(jobId) => retry.mutate(jobId)}
                  pending={downloadAll.isPending}
                  error={downloadAll.isError ? String(downloadAll.error) : null}
                />
              ))}
            </div>
          ) : null}
        </section>
      ) : null}

      {managing.length > 0 ? (
        <section className="mt-10" aria-labelledby="enrolled-heading">
          <h2 id="enrolled-heading" className="text-lg font-semibold text-slate-900 dark:text-slate-100">
            Enrolled Courses
          </h2>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Courses with active, partial, or failed downloads that need attention.
          </p>
          {filteredManaging.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500 dark:text-slate-400">No courses match your search.</p>
          ) : (
            <div className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {filteredManaging.map((card) => (
                <DashboardCard
                  key={card.slug}
                  card={card}
                  onDownload={(slug) => download.mutate(slug)}
                  onCancel={(jobId) => cancel.mutate(jobId)}
                  onRetry={(jobId) => retry.mutate(jobId)}
                />
              ))}
            </div>
          )}
        </section>
      ) : null}

      <section className="mt-10" aria-labelledby="downloaded-heading">
        <h2 id="downloaded-heading" className="text-lg font-semibold text-slate-900 dark:text-slate-100">
          Downloaded Courses
        </h2>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Courses in your local library. They stay fully accessible without a Coursera connection.
        </p>
        {downloaded.length === 0 ? (
          <div className="mt-4">
            <EmptyState
              title="No courses downloaded yet."
              action={
                <a href="#available-to-download" className="btn-primary">
                  Available to Download
                </a>
              }
            >
              Download a course from Available to Download to study it offline.
            </EmptyState>
          </div>
        ) : filteredDownloaded.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500 dark:text-slate-400">No downloaded courses match your search.</p>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {filteredDownloaded.map((card) => (
              <DashboardCard
                key={card.slug}
                card={card}
                onDownload={(slug) => download.mutate(slug)}
                onCancel={(jobId) => cancel.mutate(jobId)}
                onRetry={(jobId) => retry.mutate(jobId)}
                onStartLearning={(item) => {
                  if (item.local_course_id) startCourse.mutate(item.local_course_id);
                }}
                onContinueLearning={(item) => {
                  if (item.local_course_id) resumeCourse.mutate(item.local_course_id);
                }}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

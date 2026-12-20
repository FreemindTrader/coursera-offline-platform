import type {
  CourseSummary,
  DownloadJob,
  EnrolledCourse,
  EnrolledProgram,
  LearningCourse,
} from '../api';

export type CourseCardState =
  | 'available'
  | 'downloading'
  | 'preparing'
  | 'partial'
  | 'failed'
  | 'not-started'
  | 'in-progress'
  | 'completed';

export type CourseCard = {
  slug: string;
  title: string;
  description: string;
  photo_url: string | null;
  partner_name: string | null;
  provider: string;
  program_titles: string[];
  state: CourseCardState;
  download_progress: number;
  learning_progress: number;
  local_course_id: number | null;
  last_lesson_id: number | null;
  job_id: number | null;
  job_status: string | null;
  job_message: string | null;
  enrolled: boolean;
};

export type CourseCardOptions = {
  programs?: EnrolledProgram[];
  learning?: LearningCourse[];
};

const ACTIVE_STATUSES = new Set(['queued', 'running']);
const MANAGE_STATES = new Set<CourseCardState>(['downloading', 'preparing', 'partial', 'failed']);

function findJob(slug: string, jobs: DownloadJob[]): DownloadJob | null {
  let latest: DownloadJob | null = null;
  for (const job of jobs) {
    if (job.slug === slug && (!latest || job.id > latest.id)) latest = job;
  }
  return latest;
}

function programTitlesBySlug(programs: EnrolledProgram[]): Map<string, string[]> {
  const map = new Map<string, string[]>();
  for (const program of programs) {
    for (const course of program.courses ?? []) {
      const titles = map.get(course.slug) ?? [];
      if (program.title && !titles.includes(program.title)) titles.push(program.title);
      map.set(course.slug, titles);
    }
  }
  return map;
}

function learningState(
  course: CourseSummary | null,
  learning: LearningCourse | undefined,
): CourseCardState {
  if (learning) {
    if (learning.learning_status === 'completed') return 'completed';
    if (learning.learning_status === 'in_progress' || learning.learning_status === 'paused') {
      return 'in-progress';
    }
    return 'not-started';
  }
  if (!course) return 'not-started';
  if (course.progress_percent >= 100) return 'completed';
  if (course.completed_count > 0) return 'in-progress';
  return 'not-started';
}

function downloadStateFromEnrolled(
  enrolled: EnrolledCourse,
  job: DownloadJob | null,
): CourseCardState {
  if (job) {
    if (ACTIVE_STATUSES.has(job.status)) return 'downloading';
    if (job.status === 'importing' || job.status === 'completed') return 'preparing';
    if (job.status === 'failed') return 'failed';
    if (job.status === 'cancelled') return 'partial';
  }
  switch (enrolled.download_status) {
    case 'downloading':
      return 'downloading';
    case 'partial':
      return 'partial';
    case 'failed':
      return 'failed';
    // The server only reports "downloaded" when the slug exists in the local
    // library; if the local list has not caught up yet, show it as preparing.
    case 'downloaded':
      return 'preparing';
    default:
      return 'available';
  }
}

function cardFromEnrolled(
  enrolled: EnrolledCourse,
  courses: CourseSummary[],
  jobs: DownloadJob[],
  programsBySlug: Map<string, string[]>,
  learningBySlug: Map<string, LearningCourse>,
): CourseCard {
  const local = courses.find((course) => course.slug === enrolled.slug) ?? null;
  const job = findJob(enrolled.slug, jobs);
  const learning = learningBySlug.get(enrolled.slug);
  const learningProgress = learning
    ? learning.progress_percent
    : local
      ? local.progress_percent
      : 0;

  const state: CourseCardState = local
    ? learningState(local, learning)
    : downloadStateFromEnrolled(enrolled, job);

  const provider = enrolled.partner_name || local?.provider || '';
  return {
    slug: enrolled.slug,
    title: enrolled.title,
    description: enrolled.description,
    // Only a downloaded course gets a local image URL here. Online-only cards
    // fall back to the server-side poster cache in Thumb so Coursera's CDN is
    // never hotlinked from the dashboard.
    photo_url: local ? local.artwork_url : null,
    partner_name: provider || null,
    provider,
    program_titles: programsBySlug.get(enrolled.slug) ?? [],
    state,
    download_progress: job ? job.progress : 0,
    learning_progress: learningProgress,
    local_course_id: local ? local.id : null,
    last_lesson_id: local ? local.last_lesson_id : null,
    job_id: job ? job.id : null,
    job_status: job ? job.status : null,
    job_message: job ? job.message : null,
    enrolled: true,
  };
}

function cardFromLocal(course: CourseSummary, learning?: LearningCourse): CourseCard {
  return {
    slug: course.slug,
    title: course.title,
    description: course.description,
    photo_url: course.artwork_url,
    partner_name: course.provider || course.collection_title || null,
    provider: course.provider,
    program_titles: [],
    state: learningState(course, learning),
    download_progress: 100,
    learning_progress: course.progress_percent,
    local_course_id: course.id,
    last_lesson_id: course.last_lesson_id,
    job_id: null,
    job_status: null,
    job_message: null,
    enrolled: false,
  };
}

export function buildCourseCards(
  enrolled: EnrolledCourse[],
  courses: CourseSummary[],
  jobs: DownloadJob[],
  options: CourseCardOptions = {},
): {
  cards: CourseCard[];
  localOnly: CourseCard[];
  available: CourseCard[];
  managing: CourseCard[];
  downloaded: CourseCard[];
} {
  const programsBySlug = programTitlesBySlug(options.programs ?? []);
  const learningBySlug = new Map<string, LearningCourse>();
  for (const item of options.learning ?? []) {
    if (!learningBySlug.has(item.slug)) learningBySlug.set(item.slug, item);
  }

  // Stable canonical identity is the Coursera slug. Deduplicate enrolled and
  // local lists by slug so the same course never produces two actionable cards.
  const seenEnrolled = new Set<string>();
  const cards: CourseCard[] = [];
  for (const course of enrolled) {
    if (seenEnrolled.has(course.slug)) continue;
    seenEnrolled.add(course.slug);
    cards.push(
      cardFromEnrolled(course, courses, jobs, programsBySlug, learningBySlug),
    );
  }

  const seenLocal = new Set<string>();
  const localCards: CourseCard[] = [];
  for (const course of courses) {
    if (seenLocal.has(course.slug)) continue;
    seenLocal.add(course.slug);
    localCards.push(cardFromLocal(course, learningBySlug.get(course.slug)));
  }
  const localOnly = localCards.filter((card) => !seenEnrolled.has(card.slug));

  const available = cards.filter((card) => card.state === 'available');
  const managing = cards.filter((card) => MANAGE_STATES.has(card.state));
  // Every local course is downloaded; matched enrolled courses move here from
  // the available/managing lists so they are not shown twice.
  const downloaded = localCards;

  return { cards, localOnly, available, managing, downloaded };
}

export const stateLabels: Record<CourseCardState, string> = {
  available: 'Not Downloaded',
  downloading: 'Downloading',
  preparing: 'Preparing course…',
  partial: 'Partial download',
  failed: 'Download failed',
  'not-started': 'Downloaded',
  'in-progress': 'Downloaded',
  completed: 'Completed',
};

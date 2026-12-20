import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../api';
import { MyCoursesPage, SPECIALIZATIONS_STORAGE_KEY } from './MyCoursesPage';

vi.mock('../api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api')>();
  return {
    ...actual,
    cancelDownload: vi.fn(),
    createDownload: vi.fn(),
    fetchAuthStatus: vi.fn(),
    fetchCourses: vi.fn(),
    fetchDownloads: vi.fn(),
    fetchEnrolledCourses: vi.fn(),
    fetchLearningOverview: vi.fn(),
    fetchPrograms: vi.fn(),
    fetchSettings: vi.fn(),
    resumeLearning: vi.fn(),
    retryDownload: vi.fn(),
    startLearning: vi.fn(),
  };
});

const cancelDownload = vi.mocked(api.cancelDownload);
const createDownload = vi.mocked(api.createDownload);
const fetchAuthStatus = vi.mocked(api.fetchAuthStatus);
const fetchCourses = vi.mocked(api.fetchCourses);
const fetchDownloads = vi.mocked(api.fetchDownloads);
const fetchEnrolledCourses = vi.mocked(api.fetchEnrolledCourses);
const fetchLearningOverview = vi.mocked(api.fetchLearningOverview);
const fetchPrograms = vi.mocked(api.fetchPrograms);
const fetchSettings = vi.mocked(api.fetchSettings);
const resumeLearning = vi.mocked(api.resumeLearning);
const retryDownload = vi.mocked(api.retryDownload);
const startLearning = vi.mocked(api.startLearning);

const authConnected: api.AuthStatus = {
  cookies_path: 'C:/Coursera/CourseraCookies.txt',
  cookies_exists: true,
  authenticated: true,
  user_id: 'user-1',
  error: null,
  login_in_progress: false,
  phase: 'idle',
  login_error: null,
  validated_at: '2026-12-18T10:00:00Z',
  expires_at: null,
};

const settings: api.Settings = {
  library_root: 'C:/Coursera',
  media_root: 'C:/Coursera/Jellyfin',
  cookies_path: 'C:/Coursera/CourseraCookies.txt',
  cookies_exists: true,
  download_dir: 'C:/Coursera/Archive',
  downloader_python: 'python',
  subtitle_languages: 'en',
  download_quizzes: 'false',
  download_reading_audio: 'false',
  playback_speed: '1.0',
};

function enrolledCourse(
  slug: string,
  overrides: Partial<api.EnrolledCourse> = {},
): api.EnrolledCourse {
  return {
    id: `id-${slug}`,
    slug,
    title: `Course ${slug}`,
    description: 'A synthetic enrollment.',
    photo_url: null,
    partner_name: 'IBM',
    in_library: false,
    download_status: 'not_downloaded',
    ...overrides,
  };
}

function localCourse(
  slug: string,
  id: number,
  overrides: Partial<api.CourseSummary> = {},
): api.CourseSummary {
  return {
    id,
    slug,
    title: `Course ${slug}`,
    description: 'A downloaded synthetic course.',
    kind: 'course',
    collection_slug: '',
    collection_title: '',
    provider: 'IBM',
    artwork_url: null,
    source_url: `https://www.coursera.org/learn/${slug}`,
    module_count: 2,
    lesson_count: 4,
    group_count: 0,
    completed_count: 0,
    progress_percent: 0,
    last_lesson_id: null,
    last_accessed: null,
    ...overrides,
  };
}

function learningCourse(
  courseId: number,
  slug: string,
  overrides: Partial<api.LearningCourse> = {},
): api.LearningCourse {
  return {
    course_id: courseId,
    slug,
    title: `Course ${slug}`,
    description: '',
    artwork_url: null,
    provider: 'IBM',
    collection_slug: '',
    collection_title: '',
    learning_status: 'in_progress',
    progress_percent: 0,
    completed_count: 0,
    lesson_count: 4,
    started_at: '2026-12-18T10:00:00',
    last_studied_at: '2026-12-18T10:05:00',
    paused_at: null,
    last_lesson_id: null,
    last_lesson_title: '',
    resume_lesson_id: 101,
    resume_lesson_title: 'Lesson 101',
    ...overrides,
  };
}

function job(slug: string, id: number, status: string, progress: number): api.DownloadJob {
  return {
    id,
    slug,
    url: `https://www.coursera.org/learn/${slug}`,
    spec: false,
    destination: 'C:/Coursera/Archive',
    status,
    progress,
    message: status === 'running' ? 'Downloading: module 1' : `Status ${status}`,
    error: status === 'failed' ? 'exit code 1' : '',
    created_at: '2026-12-18T10:00:00Z',
    started_at: null,
    finished_at: null,
  };
}

function program(overrides: Partial<api.Program> = {}): api.Program {
  return {
    collection_slug: 'local-program',
    title: 'Local Program',
    course_count: 2,
    artwork_url: null,
    lesson_count: 8,
    completed_count: 0,
    progress_percent: 0,
    last_accessed: null,
    courses: [],
    ...overrides,
  };
}

function enrolledOverview(
  courses: api.EnrolledCourse[],
  programs: api.EnrolledProgram[] = [],
  overrides: Partial<api.EnrolledCourses> = {},
): api.EnrolledCourses {
  return { authenticated: true, error: null, courses, programs, ...overrides };
}

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: 0 } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/my-courses']}>
        <Routes>
          <Route path="/my-courses" element={<MyCoursesPage />} />
          <Route path="/courses/:courseId/learn/:lessonId" element={<div>Lesson route</div>} />
          <Route path="/courses/:courseId" element={<div>Course route</div>} />
          <Route path="/programs/:collectionSlug" element={<div>Program route</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

function headingOrder(): string[] {
  return screen
    .getAllByRole('heading', { level: 2 })
    .map((heading) => heading.textContent?.replace(/\s+/g, ' ').trim() ?? '');
}

beforeEach(() => {
  window.localStorage.clear();
  vi.clearAllMocks();
  fetchAuthStatus.mockResolvedValue(authConnected);
  fetchEnrolledCourses.mockResolvedValue(enrolledOverview([]));
  fetchCourses.mockResolvedValue({ courses: [], total: 0 });
  fetchPrograms.mockResolvedValue({ programs: [], total: 0 });
  fetchSettings.mockResolvedValue(settings);
  fetchDownloads.mockResolvedValue([]);
  fetchLearningOverview.mockResolvedValue({ continue_learning: [], history: [] });
  createDownload.mockResolvedValue(job('alpha', 1, 'queued', 0));
  cancelDownload.mockResolvedValue(job('active', 2, 'cancelled', 10));
  retryDownload.mockResolvedValue(job('failed', 3, 'queued', 0));
  startLearning.mockImplementation(async (courseId) =>
    learningCourse(courseId, 'alpha', { resume_lesson_id: 101, progress_percent: 0 }),
  );
  resumeLearning.mockImplementation(async (courseId) =>
    learningCourse(courseId, 'alpha', { resume_lesson_id: 102 }),
  );
});

describe('MyCoursesPage sections', () => {
  it('places Available to Download first, classifies download statuses and avoids duplicates', async () => {
    const alpha = enrolledCourse('alpha', { partner_name: 'IBM' });
    const beta = enrolledCourse('beta', { partner_name: 'Stanford' });
    const gamma = enrolledCourse('gamma', { partner_name: 'Google' });
    const downloaded = enrolledCourse('downloaded', {
      title: 'Downloaded Enrolled Course',
      in_library: true,
      download_status: 'downloaded',
    });
    const active = enrolledCourse('active', { title: 'Active Course', download_status: 'downloading' });
    const partial = enrolledCourse('partial', { title: 'Partial Course', download_status: 'partial' });
    const failed = enrolledCourse('failed', { title: 'Failed Course', download_status: 'failed' });
    const onlineProgram: api.EnrolledProgram = {
      slug: 'ai-specialization',
      title: 'AI Specialization',
      description: 'A synthetic program.',
      photo_url: null,
      partner_name: 'IBM',
      course_count: 2,
      in_library_courses: 0,
      courses: [alpha],
    };
    fetchEnrolledCourses.mockResolvedValue(
      enrolledOverview(
        [alpha, beta, gamma, downloaded, active, partial, failed],
        [onlineProgram],
      ),
    );
    fetchPrograms.mockResolvedValue({
      programs: [program({ collection_slug: 'data-program', title: 'Data Program' })],
      total: 1,
    });
    fetchCourses.mockResolvedValue({
      courses: [localCourse('downloaded', 11, { title: 'Downloaded Enrolled Course' })],
      total: 1,
    });
    fetchDownloads.mockResolvedValue([
      job('active', 2, 'running', 40),
      job('partial', 4, 'cancelled', 15),
      job('failed', 5, 'failed', 20),
    ]);

    renderPage();

    await screen.findByText('Course alpha');
    expect(headingOrder()).toEqual([
      'Available to Download (3)',
      'Specializations & Certificates (2)',
      'Enrolled Courses',
      'Downloaded Courses',
    ]);

    const availableSection = screen.getByRole('heading', { name: 'Available to Download (3)' }).closest('section')!;
    expect(within(availableSection).getByText('Course alpha')).toBeInTheDocument();
    expect(within(availableSection).getByText('Course beta')).toBeInTheDocument();
    expect(within(availableSection).getByText('Course gamma')).toBeInTheDocument();
    expect(within(availableSection).getByText('Stanford')).toBeInTheDocument();
    expect(within(availableSection).getByText('AI Specialization')).toBeInTheDocument();
    expect(within(availableSection).getAllByText('Not Downloaded')).toHaveLength(3);
    expect(within(availableSection).getAllByRole('button', { name: 'Download Course' })).toHaveLength(3);
    expect(within(availableSection).queryByText('Downloaded Enrolled Course')).toBeNull();
    expect(within(availableSection).queryByText('Active Course')).toBeNull();
    expect(within(availableSection).queryByText('Partial Course')).toBeNull();
    expect(within(availableSection).queryByText('Failed Course')).toBeNull();

    const managingSection = screen.getByRole('heading', { name: 'Enrolled Courses' }).closest('section')!;
    expect(within(managingSection).getByText('Active Course')).toBeInTheDocument();
    expect(within(managingSection).getByText('Partial Course')).toBeInTheDocument();
    expect(within(managingSection).getByText('Failed Course')).toBeInTheDocument();
    expect(within(managingSection).getByText('Downloading')).toBeInTheDocument();
    expect(within(managingSection).getByText('40%')).toBeInTheDocument();
    expect(within(managingSection).getByText('Partial download')).toBeInTheDocument();
    expect(within(managingSection).getByText('Download failed')).toBeInTheDocument();
    expect(within(managingSection).getByRole('link', { name: 'View Progress' })).toHaveAttribute('href', '/downloads');
    expect(within(managingSection).getByRole('button', { name: 'Cancel download' })).toBeInTheDocument();
    expect(within(managingSection).getByRole('button', { name: 'Resume Download' })).toBeInTheDocument();
    expect(within(managingSection).getByRole('button', { name: 'Retry Download' })).toBeInTheDocument();

    const downloadedSection = screen.getByRole('heading', { name: 'Downloaded Courses' }).closest('section')!;
    expect(within(downloadedSection).getByText('Downloaded Enrolled Course')).toBeInTheDocument();
    expect(within(downloadedSection).getByRole('button', { name: 'Start Learning' })).toBeInTheDocument();
  });

  it('shows active download progress and resume/retry actions', async () => {
    fetchEnrolledCourses.mockResolvedValue(
      enrolledOverview([
        enrolledCourse('active', { title: 'Active Course', download_status: 'downloading' }),
        enrolledCourse('partial', { title: 'Partial Course', download_status: 'partial' }),
      ]),
    );
    fetchDownloads.mockResolvedValue([
      job('active', 2, 'running', 40),
      job('partial', 4, 'cancelled', 15),
    ]);

    renderPage();
    await screen.findByText('Active Course');
    const managingSection = screen.getByRole('heading', { name: 'Enrolled Courses' }).closest('section')!;
    expect(within(managingSection).getByText('40%')).toBeInTheDocument();
    expect(within(managingSection).getByText('Downloading: module 1')).toBeInTheDocument();

    fireEvent.click(within(managingSection).getByRole('button', { name: 'Resume Download' }));
    await waitFor(() => expect(retryDownload).toHaveBeenCalledWith(4));
    fireEvent.click(within(managingSection).getByRole('button', { name: 'Cancel download' }));
    await waitFor(() => expect(cancelDownload).toHaveBeenCalledWith(2));
  });
});

describe('MyCoursesPage Available to Download', () => {
  it('shows the required empty states after successful discovery', async () => {
    renderPage();

    expect(await screen.findByText('All discovered courses are already downloaded.')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Available to Download (0)' })).toBeInTheDocument();
    expect(screen.getByText('No courses downloaded yet.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Available to Download' })).toHaveAttribute(
      'href',
      '#available-to-download',
    );
  });

  it('does not confuse authentication failure with an empty course list', async () => {
    fetchAuthStatus.mockResolvedValue({
      ...authConnected,
      authenticated: false,
      error: 'The Coursera session cookie is invalid or expired.',
    });
    fetchEnrolledCourses.mockResolvedValue(
      enrolledOverview([], [], {
        authenticated: false,
        error: 'The Coursera session cookie is invalid or expired.',
      }),
    );
    renderPage();

    expect(await screen.findByText('Your Coursera session has expired')).toBeInTheDocument();
    expect(screen.getByText('Could not refresh Coursera enrollments')).toBeInTheDocument();
    expect(screen.getAllByText(/invalid or expired/).length).toBeGreaterThan(0);
    expect(screen.queryByText('All discovered courses are already downloaded.')).toBeNull();
  });

  it('preserves the last known course list when enrollment refresh fails', async () => {
    fetchEnrolledCourses.mockResolvedValue(
      enrolledOverview([enrolledCourse('alpha')], [], {
        authenticated: false,
        error: 'Coursera session expired',
      }),
    );
    renderPage();

    await screen.findByText('Course alpha');
    expect(screen.getByRole('heading', { name: 'Available to Download (1)' })).toBeInTheDocument();
    expect(screen.getByText('Could not refresh Coursera enrollments')).toBeInTheDocument();
    expect(screen.getByText('Coursera session expired')).toBeInTheDocument();
    expect(screen.getByText('Showing the last known course list.')).toBeInTheDocument();
  });

  it('starts a canonical download job and refreshes the UI when status changes', async () => {
    const alpha = enrolledCourse('alpha');
    fetchEnrolledCourses
      .mockResolvedValueOnce(enrolledOverview([alpha]))
      .mockResolvedValue(enrolledOverview([{ ...alpha, download_status: 'downloading' }]));
    fetchDownloads
      .mockResolvedValueOnce([])
      .mockResolvedValue([job('alpha', 9, 'running', 45)]);

    renderPage();
    await screen.findByText('Course alpha');
    fireEvent.click(screen.getByRole('button', { name: 'Download Course' }));

    await waitFor(() =>
      expect(createDownload).toHaveBeenCalledWith({
        url: 'https://www.coursera.org/learn/alpha',
        options: { quizzes: false, reading_audio: false, subtitles: 'en' },
      }),
    );
    expect(await screen.findByText('Downloading')).toBeInTheDocument();
    expect(screen.getByText('45%')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Available to Download (0)' })).toBeInTheDocument();
  });

  it('refreshes the Available to Download count on enrollment refresh', async () => {
    fetchEnrolledCourses
      .mockResolvedValueOnce(
        enrolledOverview([enrolledCourse('one'), enrolledCourse('two'), enrolledCourse('three')]),
      )
      .mockResolvedValue(enrolledOverview([enrolledCourse('one')]));
    renderPage();

    await screen.findByRole('heading', { name: 'Available to Download (3)' });
    fireEvent.click(screen.getByRole('button', { name: 'Refresh' }));
    await screen.findByRole('heading', { name: 'Available to Download (1)' });
    expect(screen.getByText('Course one')).toBeInTheDocument();
    expect(screen.queryByText('Course two')).toBeNull();
  });
});

describe('MyCoursesPage collapsible specializations', () => {
  beforeEach(() => {
    fetchPrograms.mockResolvedValue({
      programs: [program({ collection_slug: 'data-program', title: 'Data Program' })],
      total: 1,
    });
  });

  it('is collapsed by default with correct aria state and expands/collapses on click', async () => {
    renderPage();

    const toggle = await screen.findByRole('button', {
      name: 'Specializations & Certificates (1)',
    });
    expect(toggle.tagName).toBe('BUTTON');
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(toggle).toHaveAttribute('aria-controls', 'specializations-panel');
    expect(screen.queryByText('Data Program')).toBeNull();

    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('Data Program')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'View Courses' })).toHaveAttribute(
      'href',
      '/programs/data-program',
    );
    expect(window.localStorage.getItem(SPECIALIZATIONS_STORAGE_KEY)).toBe('true');

    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText('Data Program')).toBeNull();
    expect(window.localStorage.getItem(SPECIALIZATIONS_STORAGE_KEY)).toBe('false');
  });

  it('restores the persisted preference and handles corrupted localStorage', async () => {
    window.localStorage.setItem(SPECIALIZATIONS_STORAGE_KEY, 'true');
    const first = renderPage();
    const toggle = await screen.findByRole('button', {
      name: 'Specializations & Certificates (1)',
    });
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('Data Program')).toBeInTheDocument();
    first.unmount();

    window.localStorage.setItem(SPECIALIZATIONS_STORAGE_KEY, '{corrupted');
    renderPage();
    const collapsed = await screen.findByRole('button', {
      name: 'Specializations & Certificates (1)',
    });
    expect(collapsed).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText('Data Program')).toBeNull();
  });

  it('does not refetch data when toggling the section', async () => {
    renderPage();
    const toggle = await screen.findByRole('button', {
      name: 'Specializations & Certificates (1)',
    });
    const programCalls = fetchPrograms.mock.calls.length;
    const enrolledCalls = fetchEnrolledCourses.mock.calls.length;
    fireEvent.click(toggle);
    fireEvent.click(toggle);
    expect(fetchPrograms.mock.calls.length).toBe(programCalls);
    expect(fetchEnrolledCourses.mock.calls.length).toBe(enrolledCalls);
  });
});

describe('MyCoursesPage learning actions', () => {
  it('starts learning for a downloaded course and opens the resume lesson', async () => {
    fetchEnrolledCourses.mockResolvedValue(enrolledOverview([]));
    fetchCourses.mockResolvedValue({ courses: [localCourse('alpha', 11)], total: 1 });
    renderPage();

    fireEvent.click(await screen.findByRole('button', { name: 'Start Learning' }));
    await waitFor(() => expect(startLearning).toHaveBeenCalledWith(11));
    expect(await screen.findByText('Lesson route')).toBeInTheDocument();
  });

  it('continues an in-progress course using the learning resume target', async () => {
    fetchEnrolledCourses.mockResolvedValue(enrolledOverview([]));
    fetchCourses.mockResolvedValue({
      courses: [localCourse('alpha', 11, { completed_count: 1, progress_percent: 25 })],
      total: 1,
    });
    fetchLearningOverview.mockResolvedValue({
      continue_learning: [learningCourse(11, 'alpha', { resume_lesson_id: 102 })],
      history: [],
    });
    renderPage();

    fireEvent.click(await screen.findByRole('button', { name: 'Continue Learning' }));
    await waitFor(() => expect(resumeLearning).toHaveBeenCalledWith(11));
    expect(await screen.findByText('Lesson route')).toBeInTheDocument();
  });
});

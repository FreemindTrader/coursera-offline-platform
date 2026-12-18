import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../api';
import { CurrentLearningPage } from './CurrentLearningPage';

vi.mock('../api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api')>();
  return {
    ...actual,
    fetchLearningOverview: vi.fn(),
    resumeLearning: vi.fn(),
    pauseLearning: vi.fn(),
  };
});

const fetchOverview = vi.mocked(api.fetchLearningOverview);
const resumeLearning = vi.mocked(api.resumeLearning);
const pauseLearning = vi.mocked(api.pauseLearning);

function learningCourse(overrides: Partial<api.LearningCourse> = {}): api.LearningCourse {
  return {
    course_id: 1,
    slug: 'demo-course',
    title: 'Demo Course',
    description: 'A synthetic course.',
    artwork_url: null,
    provider: 'IBM',
    collection_slug: '',
    collection_title: '',
    learning_status: 'in_progress',
    progress_percent: 50,
    completed_count: 2,
    lesson_count: 4,
    started_at: '2026-12-18T09:00:00',
    last_studied_at: '2026-12-18T10:30:00',
    paused_at: null,
    last_lesson_id: 11,
    last_lesson_title: 'Intro Video',
    resume_lesson_id: 11,
    resume_lesson_title: 'Intro Video',
    ...overrides,
  };
}

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/current-learning']}>
        <Routes>
          <Route path="/current-learning" element={<CurrentLearningPage />} />
          <Route path="/my-courses" element={<div>My Courses route</div>} />
          <Route path="/courses/:courseId/learn/:lessonId" element={<div>Lesson route</div>} />
          <Route path="/courses/:courseId" element={<div>Course route</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('CurrentLearningPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    resumeLearning.mockImplementation(async (courseId) =>
      learningCourse({ course_id: courseId, learning_status: 'in_progress', paused_at: null }),
    );
    pauseLearning.mockImplementation(async (courseId) =>
      learningCourse({ course_id: courseId, learning_status: 'paused', paused_at: '2026-12-18T11:00:00' }),
    );
  });

  it('shows active learning with provider, progress, last studied and lesson details', async () => {
    fetchOverview.mockResolvedValue({ continue_learning: [learningCourse()], history: [] });
    renderPage();

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Current Learning' }),
    ).toBeInTheDocument();
    expect(
      screen.getByText('Continue where you left off and track your learning journey.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Demo Course')).toBeInTheDocument();
    expect(screen.getByText('IBM')).toBeInTheDocument();
    expect(screen.getAllByText('50%').length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Last studied/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Last accessed lesson: Intro Video/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Resume Learning' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Pause Learning' })).toBeInTheDocument();
    expect(screen.queryByText('No courses in progress yet.')).toBeNull();
  });

  it('shows paused and completed courses in Learning History with their actions', async () => {
    fetchOverview.mockResolvedValue({
      continue_learning: [learningCourse()],
      history: [
        learningCourse({
          course_id: 2,
          slug: 'paused-course',
          title: 'Paused Course',
          learning_status: 'paused',
          paused_at: '2026-12-17T12:00:00',
          progress_percent: 25,
          completed_count: 1,
          resume_lesson_id: 22,
        }),
        learningCourse({
          course_id: 3,
          slug: 'done-course',
          title: 'Completed Course',
          learning_status: 'completed',
          progress_percent: 100,
          completed_count: 4,
        }),
      ],
    });
    renderPage();

    await screen.findByRole('heading', { name: 'Learning History' });
    const historySection = screen.getByRole('heading', { name: 'Learning History' }).closest('section')!;
    const activeSection = screen.getByRole('heading', { name: 'Continue Learning' }).closest('section')!;
    expect(within(activeSection).getByText('Demo Course')).toBeInTheDocument();
    expect(within(activeSection).queryByText('Paused Course')).toBeNull();
    expect(within(historySection).getByText('Paused Course')).toBeInTheDocument();
    expect(within(historySection).getByText('Paused')).toBeInTheDocument();
    expect(within(historySection).getByText('Completed Course')).toBeInTheDocument();
    expect(within(historySection).getByText('Completed')).toBeInTheDocument();
    expect(within(historySection).getByRole('button', { name: 'Resume Learning' })).toBeInTheDocument();
    const review = within(historySection).getByRole('link', { name: 'Review Course' });
    expect(review).toHaveAttribute('href', '/courses/3');
    // Cards are not duplicated between the two sections.
    expect(within(historySection).queryByText('Demo Course')).toBeNull();
  });

  it('resumes a course at its saved lesson', async () => {
    fetchOverview.mockResolvedValue({
      continue_learning: [learningCourse({ resume_lesson_id: 42 })],
      history: [],
    });
    renderPage();

    fireEvent.click(await screen.findByRole('button', { name: 'Resume Learning' }));
    await waitFor(() => expect(resumeLearning).toHaveBeenCalledWith(1));
    expect(await screen.findByText('Lesson route')).toBeInTheDocument();
  });

  it('pauses an active course and moves it to Learning History after invalidation', async () => {
    fetchOverview
      .mockResolvedValueOnce({ continue_learning: [learningCourse()], history: [] })
      .mockResolvedValue({
        continue_learning: [],
        history: [
          learningCourse({
            learning_status: 'paused',
            paused_at: '2026-12-18T11:00:00',
          }),
        ],
      });
    renderPage();

    fireEvent.click(await screen.findByRole('button', { name: 'Pause Learning' }));
    await waitFor(() => expect(pauseLearning).toHaveBeenCalledWith(1));
    await waitFor(() => expect(screen.getByText('No courses in progress yet.')).toBeInTheDocument());
    const historySection = screen.getByRole('heading', { name: 'Learning History' }).closest('section')!;
    expect(within(historySection).getByText('Demo Course')).toBeInTheDocument();
    expect(within(historySection).getByText('Paused')).toBeInTheDocument();
  });

  it('shows the required empty states', async () => {
    fetchOverview.mockResolvedValue({ continue_learning: [], history: [] });
    renderPage();

    expect(await screen.findByText('No courses in progress yet.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Browse My Courses' })).toHaveAttribute(
      'href',
      '/my-courses',
    );
    expect(
      screen.getByText('Your learning history will appear here after you start studying.'),
    ).toBeInTheDocument();
  });

  it('reports a load failure with a retry control', async () => {
    fetchOverview.mockRejectedValueOnce(new Error('Backend unavailable'));
    fetchOverview.mockResolvedValueOnce({ continue_learning: [], history: [] });
    renderPage();

    expect(await screen.findByText('Could not load this content')).toBeInTheDocument();
    expect(screen.getByText('Backend unavailable')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('No courses in progress yet.')).toBeInTheDocument();
  });
});

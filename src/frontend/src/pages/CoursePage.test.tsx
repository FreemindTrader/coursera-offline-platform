import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../api';
import type { CourseDetail } from '../api';
import { CoursePage } from './CoursePage';

vi.mock('../api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api')>();
  return {
    ...actual,
    fetchCourse: vi.fn(),
    syncCourseResources: vi.fn(),
  };
});

const fetchCourse = vi.mocked(api.fetchCourse);
const syncCourseResources = vi.mocked(api.syncCourseResources);

const course: CourseDetail = {
  id: 7,
  slug: 'ibm-rag-and-agentic-ai',
  title: 'IBM RAG and Agentic AI',
  description: '',
  kind: 'course',
  collection_slug: 'ibm-rag-and-agentic-ai',
  collection_title: '',
  provider: '',
  artwork_url: null,
  source_url: 'https://www.coursera.org/specializations/ibm-rag-and-agentic-ai',
  module_count: 10,
  lesson_count: 220,
  group_count: 220,
  completed_count: 0,
  progress_percent: 0,
  last_lesson_id: null,
  last_accessed: null,
  modules: [],
};

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/courses/7']}>
        <Routes>
          <Route path="/courses/:courseId" element={<CoursePage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  fetchCourse.mockResolvedValue(course);
  syncCourseResources.mockResolvedValue({} as unknown as api.DownloadJob);
});

describe('CoursePage resource sync', () => {
  it('exposes the action and posts the current course URL', async () => {
    renderPage();
    const button = await screen.findByRole('button', { name: 'Sync missing resources' });
    fireEvent.click(button);
    await waitFor(() => {
      expect(syncCourseResources).toHaveBeenCalledWith({ url: course.source_url });
    });
    expect(await screen.findByText(/Resource sync started/)).toBeTruthy();
  });
});

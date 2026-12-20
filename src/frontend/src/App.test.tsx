import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from './api';
import { App } from './App';
import { links } from './components/AppShell';

vi.mock('./api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./api')>();
  return {
    ...actual,
    apiGet: vi.fn(),
    fetchAuthStatus: vi.fn(),
    fetchLearningOverview: vi.fn(),
  };
});

const apiGet = vi.mocked(api.apiGet);
const fetchAuthStatus = vi.mocked(api.fetchAuthStatus);
const fetchLearningOverview = vi.mocked(api.fetchLearningOverview);

beforeEach(() => {
  vi.clearAllMocks();
  apiGet.mockResolvedValue({
    status: 'ok',
    version: '0.1.0',
    database: true,
    library_root: 'C:/Coursera',
    library_root_exists: true,
    courses: 1,
    lessons: 4,
  });
  fetchAuthStatus.mockResolvedValue({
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
  });
  fetchLearningOverview.mockResolvedValue({ continue_learning: [], history: [] });
});

describe('navigation', () => {
  it('places Current Learning above My Courses and Active Downloads', () => {
    const labels = links.map((link) => link.label);
    expect(labels.indexOf('Current Learning')).toBeGreaterThanOrEqual(0);
    expect(labels.indexOf('Current Learning')).toBeLessThan(labels.indexOf('My Courses'));
    expect(labels.indexOf('My Courses')).toBeLessThan(labels.indexOf('Active Downloads'));
    expect(labels.slice(0, 3)).toEqual(['Current Learning', 'My Courses', 'Active Downloads']);
    expect(labels).toEqual([
      'Current Learning',
      'My Courses',
      'Active Downloads',
      'Course Slug DL',
      'Settings',
      'Library',
    ]);
  });

  it('renders the /current-learning route inside the shell with active nav highlighting', async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={client}>
        <MemoryRouter initialEntries={['/current-learning']}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Current Learning' }),
    ).toBeInTheDocument();
    const mainNav = screen.getByRole('navigation', { name: 'Main' });
    const navLabels = within(mainNav)
      .getAllByRole('link')
      .map((link) => link.textContent?.replace(/\s+/g, ' ').trim());
    expect(navLabels).toEqual([
      'Current Learning',
      'My Courses',
      'Active Downloads',
      'Course Slug DL',
      'Settings',
      'Library',
    ]);
    expect(within(mainNav).getByRole('link', { name: 'Current Learning' })).toHaveAttribute(
      'aria-current',
      'page',
    );
  });
});

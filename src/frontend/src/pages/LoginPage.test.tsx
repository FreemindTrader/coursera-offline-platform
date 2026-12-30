import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../api';
import { LoginPage } from './LoginPage';

vi.mock('../api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api')>();
  return {
    ...actual,
    cancelLogin: vi.fn(),
    fetchAuthStatus: vi.fn(),
    startLogin: vi.fn(),
  };
});

const fetchAuthStatus = vi.mocked(api.fetchAuthStatus);
const startLogin = vi.mocked(api.startLogin);

const failedLogin: api.AuthStatus = {
  cookies_path: 'C:/Coursera/CourseraCookies.txt',
  cookies_exists: true,
  authenticated: false,
  user_id: 'user-1',
  error: 'session cookie is invalid or expired',
  login_in_progress: false,
  phase: 'failed',
  login_error:
    "Playwright is not installed: No module named 'playwright'. Install the desktop login dependencies into the backend Python interpreter: \"python.exe\" -m pip install -r src/backend/requirements-desktop.txt",
  validated_at: '2026-12-13T18:52:19Z',
  expires_at: null,
};

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('LoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('shows a sign-in error with the actionable Playwright message', async () => {
    fetchAuthStatus.mockResolvedValue(failedLogin);
    renderPage();

    expect(await screen.findByText('Could not sign in to Coursera')).toBeInTheDocument();
    expect(screen.getByText(/Playwright is not installed/)).toBeInTheDocument();
    expect(screen.getByText(/requirements-desktop\.txt/)).toBeInTheDocument();
    expect(screen.queryByText('Could not load this content')).not.toBeInTheDocument();
  });

  it('retries the login from the error panel', async () => {
    fetchAuthStatus.mockResolvedValue(failedLogin);
    startLogin.mockResolvedValue({ ...failedLogin, phase: 'opening', login_error: null, login_in_progress: true });
    renderPage();

    fireEvent.click(await screen.findByRole('button', { name: 'Try again' }));
    await waitFor(() => expect(startLogin).toHaveBeenCalledTimes(1));
  });
});

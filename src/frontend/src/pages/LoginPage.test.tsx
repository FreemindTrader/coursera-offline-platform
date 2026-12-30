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
    importCourseraCookies: vi.fn(),
    startLogin: vi.fn(),
  };
});

const fetchAuthStatus = vi.mocked(api.fetchAuthStatus);
const importCourseraCookies = vi.mocked(api.importCourseraCookies);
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
  interactive_login_available: true,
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

  it('shows cookie import instead of the Playwright button on headless/Docker servers', async () => {
    fetchAuthStatus.mockResolvedValue({
      ...failedLogin,
      interactive_login_available: false,
    });
    renderPage();

    expect(await screen.findByText(/headless\/Docker server/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Import & verify cookies' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Reconnect to Coursera' })).not.toBeInTheDocument();
    expect(screen.queryByText(/Playwright is not installed/)).not.toBeInTheDocument();
  });

  it('imports cookies, clears the input, and re-validates on headless/Docker servers', async () => {
    fetchAuthStatus
      .mockResolvedValueOnce({ ...failedLogin, interactive_login_available: false, phase: 'idle', login_error: null })
      .mockResolvedValueOnce({
        ...failedLogin,
        interactive_login_available: false,
        phase: 'idle',
        login_error: null,
        authenticated: false,
        error: 'The Coursera session cookie is invalid or expired.',
      });
    importCourseraCookies.mockResolvedValue({
      cookies_path: '/data/app/CourseraCookies.txt',
      cookies_exists: true,
      authenticated: false,
      user_id: null,
      error: null,
    });
    renderPage();

    await screen.findByText(/headless\/Docker server/i);
    const textarea = screen.getByLabelText(/Or paste Netscape cookies\.txt/i);
    fireEvent.change(textarea, { target: { value: 'CAUTH=test-cookie' } });
    fireEvent.click(screen.getByRole('button', { name: 'Import & verify cookies' }));

    await waitFor(() => expect(importCourseraCookies).toHaveBeenCalledWith('CAUTH=test-cookie'));
    await waitFor(() => expect(textarea).toHaveValue(''));
    expect(await screen.findByText('Imported session is not valid')).toBeInTheDocument();
  });
});

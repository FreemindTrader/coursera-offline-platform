import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  cancelLogin,
  fetchAuthStatus,
  importCourseraCookies,
  startLogin,
  type AuthStatus,
} from '../api';
import { ErrorPanel } from '../components/ui';

const phaseMessages: Record<string, string> = {
  opening: 'Opening the Coursera login window…',
  waiting: 'Waiting for you to sign in — complete any MFA or verification in the window that opened.',
  verifying: 'Verifying your Coursera session…',
  success: 'Connected to Coursera.',
};

export function LoginPage() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [cookieText, setCookieText] = useState('');
  const [cookieFileError, setCookieFileError] = useState<string | null>(null);
  const [verifyFeedback, setVerifyFeedback] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const auth = useQuery<AuthStatus>({
    queryKey: ['auth'],
    // Validating mode: the backend serves cached verdicts (invalidated whenever the cookie
    // file changes), so this reflects the real connection state and redirects on success.
    queryFn: () => fetchAuthStatus(true),
  });

  const login = useMutation({
    mutationFn: startLogin,
    onSuccess: (data) => queryClient.setQueryData(['auth'], data),
  });

  const cancel = useMutation({
    mutationFn: cancelLogin,
    onSuccess: (data) => queryClient.setQueryData(['auth'], data),
  });

  const importCookies = useMutation({
    mutationFn: async (content: string) => {
      await importCourseraCookies(content);
      return fetchAuthStatus(true);
    },
    onMutate: () => {
      setVerifyFeedback(null);
      setCookieFileError(null);
    },
    onSuccess: (status) => {
      // Never retain pasted cookie contents in component state after submission.
      setCookieText('');
      if (fileInputRef.current) fileInputRef.current.value = '';
      queryClient.setQueryData(['auth'], status);
      if (status.authenticated) {
        void queryClient.invalidateQueries({ queryKey: ['coursera', 'enrolled'] });
      } else {
        setVerifyFeedback(
          status.error ?? 'Cookies were saved, but Coursera did not accept the session. Export fresh cookies and try again.',
        );
      }
    },
  });

  // Poll while a login flow is running; redirect as soon as the session is validated.
  const inFlight = auth.data?.login_in_progress ?? false;
  useEffect(() => {
    if (!inFlight) return;
    const timer = setInterval(() => {
      void queryClient.invalidateQueries({ queryKey: ['auth'] });
    }, 1500);
    return () => clearInterval(timer);
  }, [inFlight, queryClient]);

  useEffect(() => {
    if (auth.data?.authenticated) {
      void queryClient.invalidateQueries({ queryKey: ['coursera', 'enrolled'] });
      navigate('/my-courses', { replace: true });
    }
  }, [auth.data?.authenticated, navigate, queryClient]);

  const phase = auth.data?.phase ?? 'idle';
  const busy = phase === 'opening' || phase === 'waiting' || phase === 'verifying';
  const browserLoginAvailable = auth.data?.interactive_login_available !== false;
  const error = auth.data?.login_error ?? (auth.data?.error && !auth.data.cookies_exists ? auth.data.error : null);

  async function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setCookieFileError(null);
    setVerifyFeedback(null);
    try {
      const text = await file.text();
      if (!text.trim()) {
        setCookieFileError('The selected file is empty.');
        return;
      }
      setCookieText(text);
    } catch {
      setCookieFileError('Could not read the selected file.');
    }
  }

  const cookieImportForm = (
    <form
      className="space-y-3"
      onSubmit={(event) => {
        event.preventDefault();
        if (!cookieText.trim() || importCookies.isPending) return;
        importCookies.mutate(cookieText);
      }}
    >
      <div>
        <label className="block text-xs font-medium text-slate-700 dark:text-slate-200" htmlFor="login-cookie-file">
          Upload cookies file (optional)
        </label>
        <input
          ref={fileInputRef}
          id="login-cookie-file"
          type="file"
          accept=".txt,.cookies,text/plain"
          onChange={handleFileChange}
          className="mt-1 block w-full text-xs text-slate-600 file:mr-3 file:rounded-md file:border file:border-slate-300 file:bg-white file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-slate-700 hover:file:bg-slate-50 dark:text-slate-300 dark:file:border-slate-600 dark:file:bg-slate-800 dark:file:text-slate-200"
        />
      </div>

      <div>
        <label className="block text-xs font-medium text-slate-700 dark:text-slate-200" htmlFor="login-cookie-text">
          Or paste Netscape cookies.txt / Cookie header
        </label>
        <textarea
          id="login-cookie-text"
          value={cookieText}
          onChange={(event) => setCookieText(event.target.value)}
          rows={4}
          autoComplete="off"
          spellCheck={false}
          placeholder="Paste Netscape cookies.txt contents or a Cookie header containing CAUTH."
          className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100"
        />
      </div>

      <button
        className={browserLoginAvailable ? 'btn-secondary w-full' : 'btn-primary w-full'}
        type="submit"
        disabled={!cookieText.trim() || importCookies.isPending}
      >
        {importCookies.isPending ? 'Importing & verifying…' : 'Import & verify cookies'}
      </button>

      {cookieFileError ? (
        <ErrorPanel error={new Error(cookieFileError)} title="Could not read cookies file" />
      ) : null}
      {importCookies.isError ? (
        <ErrorPanel error={importCookies.error} title="Could not import cookies" />
      ) : null}
      {verifyFeedback ? (
        <ErrorPanel error={new Error(verifyFeedback)} title="Imported session is not valid" />
      ) : null}

      <p className="text-xs text-slate-500 dark:text-slate-400">
        Sign in to coursera.org in your browser, export cookies in Netscape format (or copy the{' '}
        <code className="font-mono">CAUTH=…</code> cookie), and import them here. Cookie values are
        cleared from this form on submit and are never displayed or logged.
      </p>
    </form>
  );

  return (
    <div className="mx-auto flex w-full max-w-xl flex-col items-center px-4 py-12 sm:px-6">
      <div className="flex items-center gap-3">
        <span className="grid h-12 w-12 place-items-center rounded-xl bg-brand-600 text-lg font-bold text-white">OC</span>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">Coursera Offline</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">Download and learn Coursera courses offline.</p>
        </div>
      </div>

      <div className="card mt-8 w-full p-6">
        <div className="flex items-center gap-2 text-sm font-medium text-slate-700 dark:text-slate-200">
          <span
            className={`h-2.5 w-2.5 rounded-full ${
              auth.data?.authenticated
                ? 'bg-emerald-500'
                : busy
                  ? 'bg-blue-500 animate-pulse'
                  : auth.data?.cookies_exists
                    ? 'bg-amber-500'
                    : 'bg-slate-400'
            }`}
            aria-hidden
          />
          {auth.data?.authenticated
            ? `Connected${auth.data.user_id ? ` — user ${auth.data.user_id}` : ''}`
            : auth.data?.cookies_exists
              ? 'Stored session exists but is not valid — reconnect to Coursera.'
              : 'Coursera is not connected on this device.'}
        </div>

        {auth.data?.validated_at ? (
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Last validated: {new Date(auth.data.validated_at).toLocaleString()}
          </p>
        ) : null}

        {auth.isLoading ? (
          <p className="mt-5 text-sm text-slate-500 dark:text-slate-400">Checking connection status…</p>
        ) : !browserLoginAvailable ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-800/60 dark:text-slate-300">
              Interactive browser sign-in is not available on this headless/Docker server. Import
              fresh Coursera cookies below to connect downloads and enrollment sync.
            </div>
            {cookieImportForm}
          </div>
        ) : !busy ? (
          <>
            <button
              className="btn-primary mt-5 w-full"
              onClick={() => login.mutate()}
              disabled={login.isPending}
            >
              {auth.data?.cookies_exists ? 'Reconnect to Coursera' : 'Login to Coursera'}
            </button>
            <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
              A secure browser window opens at coursera.org. Sign in normally (including any MFA) — the
              application picks up the session automatically. Your password never passes through this app.
            </p>
          </>
        ) : (
          <>
            <div className="mt-5 rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-900 dark:border-blue-800 dark:bg-blue-950 dark:text-blue-200">
              <p className="flex items-center gap-2 font-medium">
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-blue-300 border-t-blue-600" aria-hidden />
                {phaseMessages[phase] ?? 'Working…'}
              </p>
              {phase === 'waiting' ? (
                <p className="mt-2 text-xs">
                  The Coursera login window is open on your desktop. It closes automatically once the
                  session is detected (timeout after 6 minutes).
                </p>
              ) : null}
            </div>
            <button
              className="btn-secondary mt-4 w-full"
              onClick={() => cancel.mutate()}
              disabled={cancel.isPending}
            >
              {cancel.isPending ? 'Cancelling…' : 'Cancel login'}
            </button>
          </>
        )}

        {!auth.isLoading && browserLoginAvailable && phase === 'failed' && error ? (
          <div className="mt-4">
            <ErrorPanel
              error={new Error(error)}
              retry={() => login.mutate()}
              title="Could not sign in to Coursera"
            />
          </div>
        ) : null}

        {!auth.isLoading && browserLoginAvailable && phase === 'cancelled' ? (
          <p className="mt-4 rounded-lg bg-slate-100 p-3 text-sm text-slate-600 dark:bg-slate-800 dark:text-slate-300">
            Login cancelled. You can try again at any time.
          </p>
        ) : null}

        {!auth.isLoading && browserLoginAvailable ? (
          <details className="mt-5 border-t border-slate-100 pt-4 dark:border-slate-800">
            <summary className="cursor-pointer text-xs font-medium text-slate-500 dark:text-slate-400">
              Or import Coursera cookies manually
            </summary>
            <div className="mt-3">{cookieImportForm}</div>
          </details>
        ) : null}
      </div>

      <p className="mt-6 text-xs text-slate-500 dark:text-slate-400">
        Not now?{' '}
        <Link to="/my-courses" className="underline">
          Continue with downloaded courses only
        </Link>{' '}
        — offline learning never requires a Coursera connection.
      </p>
    </div>
  );
}

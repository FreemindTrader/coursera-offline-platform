import { useState } from 'react';
import { fetchLab, startLab } from '../api';

type Props = { lessonId: number };

export function LaunchLab({ lessonId }: Props) {
  const [state, setState] = useState<'idle' | 'checking' | 'starting' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [missing, setMissing] = useState<string[]>([]);

  async function launch() {
    setState('checking');
    setMessage('');
    try {
      const info = await fetchLab(lessonId);
      setMissing(info.missing);
      setState('starting');
      const launched = await startLab(lessonId);
      window.open(launched.url, '_blank', 'noopener,noreferrer');
      setState('idle');
    } catch (error) {
      setState('error');
      setMessage(error instanceof Error ? error.message : 'Unable to launch the lab');
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600">
      <div className="flex flex-wrap items-center gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Jupyter notebook lab</h2>
          <p className="mt-1 text-xs text-slate-500">
            Open this lesson's notebook in a private, local JupyterLab container. Your edits are
            saved in the notebook lab folder.
          </p>
        </div>
        <button className="btn-primary ml-auto !px-3 !py-1.5 text-xs" onClick={launch} disabled={state === 'checking' || state === 'starting'}>
          {state === 'checking' ? 'Checking…' : state === 'starting' ? 'Starting…' : 'Launch Lab'}
        </button>
      </div>
      {state === 'error' ? (
        <p className="mt-3 rounded bg-rose-50 p-2 text-xs text-rose-800">{message}</p>
      ) : null}
      {missing.length ? (
        <p className="mt-3 text-xs text-amber-700">
          Some referenced data files are not in the downloaded archive: {missing.join(', ')}.
          Run the notebook cells that do not depend on them, or supply the files in the lab folder.
        </p>
      ) : null}
    </div>
  );
}

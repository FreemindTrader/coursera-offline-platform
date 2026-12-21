import { useEffect, useMemo, useState } from 'react';
import {
  createQuizAttempt,
  fetchQuizAttempts,
  fetchQuizForLesson,
  saveQuizAnswers,
  submitQuizAttempt,
  type Quiz,
  type QuizAnswerValue,
  type QuizAttempt,
  type QuizQuestion,
  type QuizReview,
} from '../api';

const promptClass =
  'text-sm leading-relaxed text-slate-800 [&_p]:my-1 [&_ul]:my-1 [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:my-1 [&_ol]:list-decimal [&_ol]:pl-5 [&_img]:my-2 [&_img]:max-w-full [&_img]:rounded [&_a]:font-medium [&_a]:text-brand-700 [&_a]:underline';

type Props = { lessonId: number };

export function QuizView({ lessonId }: Props) {
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [attempts, setAttempts] = useState<QuizAttempt[]>([]);
  const [current, setCurrent] = useState<QuizAttempt | null>(null);
  const [answers, setAnswers] = useState<Record<string, QuizAnswerValue>>({});
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<'' | 'saving' | 'submitting' | 'retrying'>('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError('');
      setNotice('');
      try {
        const quizData = await fetchQuizForLesson(lessonId);
        const attemptList = await fetchQuizAttempts(quizData.id);
        if (cancelled) return;
        setQuiz(quizData);
        setAttempts(attemptList);
        const initial =
          attemptList.find((item) => item.status === 'in_progress') ??
          attemptList.find((item) => item.status === 'submitted') ??
          null;
        setCurrent(initial);
        setAnswers(initial?.answers ?? {});
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Unable to load the offline quiz');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [lessonId]);

  const submitted = current?.status === 'submitted';
  const draft = attempts.find((item) => item.status === 'in_progress') ?? null;
  const history = attempts.filter((item) => item.status === 'submitted');
  const reviewByKey = useMemo(() => {
    const map = new Map<string, QuizReview>();
    for (const item of current?.review ?? []) map.set(item.question_key, item);
    return map;
  }, [current]);

  function replaceAttempt(updated: QuizAttempt) {
    setAttempts((previous) => {
      const exists = previous.some((item) => item.id === updated.id);
      const next = exists
        ? previous.map((item) => (item.id === updated.id ? updated : item))
        : [updated, ...previous];
      return next.sort((a, b) => b.id - a.id);
    });
  }

  async function refreshAttempts(quizId: number) {
    const list = await fetchQuizAttempts(quizId);
    setAttempts(list);
    return list;
  }

  function setSingle(key: string, value: string) {
    setAnswers((previous) => ({ ...previous, [key]: value }));
  }

  function toggleMulti(key: string, optionKey: string, checked: boolean) {
    setAnswers((previous) => {
      const existing = Array.isArray(previous[key]) ? (previous[key] as string[]) : [];
      const next = checked
        ? Array.from(new Set([...existing, optionKey]))
        : existing.filter((item) => item !== optionKey);
      const copy = { ...previous };
      if (next.length) copy[key] = next;
      else delete copy[key];
      return copy;
    });
  }

  function setText(key: string, value: string) {
    setAnswers((previous) => {
      const copy = { ...previous };
      if (value) copy[key] = value;
      else delete copy[key];
      return copy;
    });
  }

  async function ensureAttempt(): Promise<QuizAttempt> {
    if (!quiz) throw new Error('Quiz is not loaded');
    if (current && current.status === 'in_progress') return current;
    const created = await createQuizAttempt(quiz.id, { user: 'local', retry: false });
    setCurrent(created);
    setAnswers(created.answers);
    replaceAttempt(created);
    return created;
  }

  async function handleSave() {
    if (!quiz) return;
    setBusy('saving');
    setError('');
    setNotice('');
    try {
      const attempt = await ensureAttempt();
      const saved = await saveQuizAnswers(attempt.id, { user: 'local', answers });
      setCurrent(saved);
      setAnswers(saved.answers);
      replaceAttempt(saved);
      await refreshAttempts(quiz.id);
      setNotice('Draft saved.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save this draft');
    } finally {
      setBusy('');
    }
  }

  async function handleSubmit() {
    if (!quiz) return;
    setBusy('submitting');
    setError('');
    setNotice('');
    try {
      const attempt = await ensureAttempt();
      const result = await submitQuizAttempt(attempt.id, { user: 'local', answers });
      setCurrent(result);
      setAnswers(result.answers);
      replaceAttempt(result);
      await refreshAttempts(quiz.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to submit this attempt');
    } finally {
      setBusy('');
    }
  }

  async function handleRetry() {
    if (!quiz) return;
    setBusy('retrying');
    setError('');
    setNotice('');
    try {
      const created = await createQuizAttempt(quiz.id, { user: 'local', retry: true });
      setCurrent(created);
      setAnswers(created.answers);
      replaceAttempt(created);
      await refreshAttempts(quiz.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start a new attempt');
    } finally {
      setBusy('');
    }
  }

  function viewAttempt(attempt: QuizAttempt) {
    setCurrent(attempt);
    setAnswers(attempt.answers);
    setError('');
    setNotice('');
  }

  if (loading) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
        Loading offline quiz…
      </div>
    );
  }

  if (!quiz) {
    return (
      <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
        {error || 'This lesson has no parsed offline quiz.'}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {quiz.grading_mode === 'coursera-verified' ? (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
          <p className="font-semibold">Verified Coursera quiz feedback</p>
          <p className="mt-1">
            Official correctness, explanations and verified answer keys captured from a submitted
            Coursera attempt are available for every question. Offline submissions are scored
            from these verified answers; retaking here does not submit to Coursera.
          </p>
          {quiz.official_feedback?.latest_score != null &&
          quiz.official_feedback?.max_score != null ? (
            <p className="mt-1">
              Official Coursera attempt outcome: {quiz.official_feedback.latest_score} /{' '}
              {quiz.official_feedback.max_score}
            </p>
          ) : null}
        </div>
      ) : quiz.grading_mode === 'coursera-partial' ? (
        <div className="rounded-lg border border-violet-200 bg-violet-50 p-3 text-xs text-violet-900">
          <p className="font-semibold">Partially verified quiz</p>
          <p className="mt-1">
            Official Coursera post-submission feedback is available for this quiz, with verified
            correct answers for {quiz.official_feedback?.verified_questions ?? 0} of{' '}
            {quiz.question_count} questions. Answers without verification are explicitly marked
            unavailable; no answer is invented and no overall score is shown until every
            question can be verified.
          </p>
        </div>
      ) : quiz.grading_available ? (
        <div className="rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
          <p className="font-semibold">Locally graded quiz</p>
          <p className="mt-1">
            Scores are computed by the platform&apos;s local deterministic grader from locally
            authored answer metadata. This is not official Coursera grading.
          </p>
        </div>
      ) : (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
          <p className="font-semibold">Offline practice quiz — ungraded</p>
          <p className="mt-1">
            Official Coursera answer keys, grading thresholds and feedback are not present in the
            downloaded quiz file. This quiz runs as ungraded practice; no score is invented.
          </p>
          {quiz.official_feedback?.status === 'no_submission' ? (
            <p className="mt-1">
              No submitted Coursera attempt was found for this quiz, so official post-submission
              feedback could not be captured.
            </p>
          ) : quiz.official_feedback?.status === 'graded' ? (
            <p className="mt-1">
              Official Coursera feedback was captured, but it did not expose a verified correct
              answer for any question. Answer verification is unavailable.
            </p>
          ) : quiz.official_feedback?.status === 'unavailable' ? (
            <p className="mt-1">
              Official Coursera feedback was unavailable when the archive was enriched.
            </p>
          ) : null}
        </div>
      )}

      {quiz.warnings.length ? (
        <ul className="list-disc space-y-1 rounded-lg border border-slate-200 bg-white px-5 py-3 text-xs text-slate-600">
          {quiz.warnings.map((warning, index) => (
            <li key={index}>{warning}</li>
          ))}
        </ul>
      ) : null}

      {quiz.description_html ? (
        <div
          className={`rounded-xl border border-slate-200 bg-white p-4 ${promptClass}`}
          dangerouslySetInnerHTML={{ __html: quiz.description_html }}
        />
      ) : null}

      {error ? (
        <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
          {error}
        </div>
      ) : null}

      {submitted ? (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-card">
          <h2 className="text-base font-semibold text-slate-900">Attempt submitted</h2>
          {current?.graded && current.score != null && current.max_score != null ? (
            quiz.grading_mode === 'coursera-verified' ? (
              <p className="mt-2 text-sm text-slate-700">
                Score from verified Coursera answers:{' '}
                <strong>
                  {current.score} / {current.max_score}
                </strong>
                . Calculated offline from official Coursera feedback; this is not a new Coursera
                submission.
              </p>
            ) : (
              <p className="mt-2 text-sm text-slate-700">
                Local score: <strong>{current.score} / {current.max_score}</strong>. Scored by the
                local deterministic grader, not official Coursera grading.
              </p>
            )
          ) : quiz.grading_mode === 'coursera-partial' ? (
            <p className="mt-2 text-sm text-slate-700">
              Some answers were verified by official Coursera feedback; the remaining answers are
              unknown, so no overall score is shown.
            </p>
          ) : (
            <p className="mt-2 text-sm text-slate-700">
              This quiz is ungraded. Your answers are saved for self-review; no score or official
              answer key is available.
            </p>
          )}
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <button
              className="btn-primary !px-3 !py-1.5 text-xs"
              onClick={() => void handleRetry()}
              disabled={busy !== ''}
            >
              {busy === 'retrying' ? 'Starting…' : 'Retry quiz'}
            </button>
            {draft && current?.id !== draft.id ? (
              <button
                className="btn-secondary !px-3 !py-1.5 text-xs"
                onClick={() => viewAttempt(draft)}
                disabled={busy !== ''}
              >
                Resume draft
              </button>
            ) : null}
          </div>
        </div>
      ) : null}

      {!submitted && quiz.questions.length > 0 ? (
        <div className="flex flex-wrap items-center gap-2">
          <button
            className="btn-primary !px-3 !py-1.5 text-xs"
            onClick={() => void handleSubmit()}
            disabled={busy !== ''}
          >
            {busy === 'submitting'
              ? 'Submitting…'
              : quiz.grading_available
                ? 'Submit quiz'
                : 'Submit for self-review'}
          </button>
          <button
            className="btn-secondary !px-3 !py-1.5 text-xs"
            onClick={() => void handleSave()}
            disabled={busy !== ''}
          >
            {busy === 'saving' ? 'Saving…' : 'Save draft'}
          </button>
          {notice ? (
            <span role="status" className="text-xs text-emerald-700">
              {notice}
            </span>
          ) : null}
        </div>
      ) : null}

      {quiz.questions.map((question, index) => (
        <QuestionCard
          key={question.key}
          question={question}
          index={index}
          answer={answers[question.key]}
          review={reviewByKey.get(question.key) ?? null}
          submitted={Boolean(submitted)}
          gradingMode={quiz.grading_mode}
          onSingle={setSingle}
          onToggleMulti={toggleMulti}
          onText={setText}
        />
      ))}

      {!submitted && quiz.questions.length === 0 ? (
        <p className="text-sm text-slate-600">
          No usable questions were found in this downloaded quiz page.
        </p>
      ) : null}

      {history.length > 0 ? (
        <section className="pt-2">
          <h2 className="text-sm font-semibold text-slate-800">Attempt history</h2>
          <ul className="mt-2 divide-y divide-slate-100 rounded-lg border border-slate-200 bg-white text-sm">
            {history.map((attempt) => (
              <li key={attempt.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-2">
                <span className="text-xs text-slate-700">
                  Attempt #{attempt.id}
                  {attempt.submitted_at ? ` · ${new Date(attempt.submitted_at).toLocaleString()}` : ''}
                  {attempt.graded && attempt.score != null && attempt.max_score != null
                    ? quiz.grading_mode === 'coursera-verified'
                      ? ` · score ${attempt.score}/${attempt.max_score}`
                      : ` · local score ${attempt.score}/${attempt.max_score}`
                    : quiz.grading_mode === 'coursera-partial'
                      ? ' · partially verified'
                      : ' · ungraded'}
                </span>
                {current?.id === attempt.id ? (
                  <span className="text-xs text-slate-400">Viewing</span>
                ) : (
                  <button
                    className="text-xs font-medium text-brand-700 hover:underline"
                    onClick={() => viewAttempt(attempt)}
                  >
                    View
                  </button>
                )}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}

type QuestionProps = {
  question: QuizQuestion;
  index: number;
  answer: QuizAnswerValue | undefined;
  review: QuizReview | null;
  submitted: boolean;
  gradingMode: string;
  onSingle: (key: string, value: string) => void;
  onToggleMulti: (key: string, optionKey: string, checked: boolean) => void;
  onText: (key: string, value: string) => void;
};

function VerifiedAnswer({
  question,
  review,
}: {
  question: QuizQuestion;
  review: QuizReview;
}) {
  const verified =
    review.answer_status === 'verified' || review.answer_source === 'coursera_attempt_review';
  const correctKeys = review.correct_options ?? [];
  const accepted = review.accepted_answers ?? [];
  if (!review.graded) return null;
  if (question.question_type === 'single_choice' || question.question_type === 'multiple_choice') {
    if (!correctKeys.length) return null;
    const labels = correctKeys.map((key) => {
      const option = question.options.find((item) => item.key === key);
      return option ? option.text_html : key;
    });
    return (
      <div className="mt-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-700">
        <p className="font-medium">
          {verified ? 'Verified correct answer' : 'Correct answer (local metadata)'}
          {labels.length > 1 ? 's' : ''}:
        </p>
        <div className="mt-1 space-y-1">
          {labels.map((label, index) => (
            <div
              key={index}
              className={promptClass}
              dangerouslySetInnerHTML={{ __html: label }}
            />
          ))}
        </div>
      </div>
    );
  }
  if (question.question_type === 'text' && accepted.length) {
    return (
      <div className="mt-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-700">
        <span className="font-medium">
          {verified ? 'Verified accepted answer' : 'Accepted answer'}
          {accepted.length > 1 ? 's' : ''}:
        </span>{' '}
        {accepted.join(' / ')}
      </div>
    );
  }
  return null;
}

function OptionFeedback({
  question,
  review,
}: {
  question: QuizQuestion;
  review: QuizReview;
}) {
  const items = review.option_feedback ?? [];
  if (!items.length) return null;
  const explanation = (review.explanation_html || '').trim();
  const groups: { html: string; optionKeys: string[] }[] = [];
  for (const item of items) {
    const html = (item.feedback_html || '').trim();
    if (!html || html === explanation) continue;
    const existing = groups.find((group) => group.html === html);
    if (existing) {
      existing.optionKeys.push(item.option_key);
    } else {
      groups.push({ html, optionKeys: [item.option_key] });
    }
  }
  if (!groups.length) return null;
  const optionCount = question.options.length;
  return (
    <div className="mt-2 space-y-2">
      {groups.map((group) => {
        const options = group.optionKeys
          .map((key) => question.options.find((option) => option.key === key))
          .filter((option): option is NonNullable<typeof option> => Boolean(option));
        if (!options.length) return null;
        const shared = optionCount > 1 && options.length === optionCount;
        return (
          <div
            key={group.html}
            className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600"
          >
            <p className="font-medium text-slate-700">
              {shared
                ? 'Official Coursera feedback:'
                : options.length > 1
                  ? 'Official Coursera feedback for the options:'
                  : 'Official Coursera feedback for the option:'}
            </p>
            {shared ? null : (
              <div className="mt-1 space-y-1">
                {options.map((option) => (
                  <div
                    key={option.key}
                    className={promptClass}
                    dangerouslySetInnerHTML={{ __html: option.text_html }}
                  />
                ))}
              </div>
            )}
            <div
              className={`mt-1 ${promptClass}`}
              dangerouslySetInnerHTML={{ __html: group.html }}
            />
          </div>
        );
      })}
    </div>
  );
}

function QuestionCard({
  question,
  index,
  answer,
  review,
  submitted,
  gradingMode,
  onSingle,
  onToggleMulti,
  onText,
}: QuestionProps) {
  const number = index + 1;
  const selectedMulti = Array.isArray(answer) ? answer : [];
  const textValue = typeof answer === 'string' ? answer : '';

  return (
    <section
      className="rounded-xl border border-slate-200 bg-white p-5 shadow-card"
      aria-label={`Question ${number}`}
    >
      <div className="flex items-start gap-3">
        <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-slate-100 text-xs font-semibold text-slate-600">
          {number}
        </span>
        <div className="min-w-0 flex-1">
          <div className={promptClass} dangerouslySetInnerHTML={{ __html: question.prompt_html }} />

          {question.question_type === 'single_choice' ? (
            <fieldset className="mt-4 space-y-2" disabled={submitted}>
              <legend className="sr-only">Question {number} options</legend>
              {question.options.map((option) => (
                <label
                  key={option.key}
                  className="flex cursor-pointer items-start gap-2 rounded-lg border border-slate-200 p-3 text-sm hover:bg-slate-50"
                >
                  <input
                    type="radio"
                    name={`quiz-${question.key}`}
                    value={option.key}
                    checked={answer === option.key}
                    onChange={() => onSingle(question.key, option.key)}
                    className="mt-0.5"
                  />
                  <span
                    className={`min-w-0 flex-1 ${promptClass}`}
                    dangerouslySetInnerHTML={{ __html: option.text_html }}
                  />
                </label>
              ))}
            </fieldset>
          ) : null}

          {question.question_type === 'multiple_choice' ? (
            <fieldset className="mt-4 space-y-2" disabled={submitted}>
              <legend className="sr-only">Question {number} options (select all that apply)</legend>
              {question.options.map((option) => (
                <label
                  key={option.key}
                  className="flex cursor-pointer items-start gap-2 rounded-lg border border-slate-200 p-3 text-sm hover:bg-slate-50"
                >
                  <input
                    type="checkbox"
                    value={option.key}
                    checked={selectedMulti.includes(option.key)}
                    onChange={(event) => onToggleMulti(question.key, option.key, event.target.checked)}
                    className="mt-0.5"
                  />
                  <span
                    className={`min-w-0 flex-1 ${promptClass}`}
                    dangerouslySetInnerHTML={{ __html: option.text_html }}
                  />
                </label>
              ))}
            </fieldset>
          ) : null}

          {question.question_type === 'text' ? (
            <div className="mt-4">
              <label className="sr-only" htmlFor={`quiz-answer-${question.key}`}>
                Answer for question {number}
              </label>
              <textarea
                id={`quiz-answer-${question.key}`}
                rows={3}
                value={textValue}
                disabled={submitted}
                onChange={(event) => onText(question.key, event.target.value)}
                placeholder="Write your answer here"
                className="w-full rounded-lg border border-slate-300 bg-white p-3 text-sm text-slate-800 focus:border-brand-500 focus:outline-none disabled:bg-slate-50"
              />
            </div>
          ) : null}

          {question.question_type === 'unknown' ? (
            <p className="mt-4 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-900">
              This question uses an unsupported input type and cannot be answered offline.
            </p>
          ) : null}

          {review ? (
            <div className="mt-3">
              {review.graded ? (
                <>
                  <p
                    className={`rounded-lg px-3 py-2 text-xs font-medium ${
                      review.correct
                        ? 'bg-emerald-50 text-emerald-800'
                        : review.earned && review.earned > 0
                          ? 'bg-amber-50 text-amber-900'
                          : 'bg-rose-50 text-rose-800'
                    }`}
                  >
                    {review.correct
                      ? `Correct (${review.earned} / ${review.points})`
                      : review.earned && review.earned > 0
                        ? `Partially correct (${review.earned} / ${review.points})`
                        : `Incorrect (0 / ${review.points})`}
                  </p>
                  <VerifiedAnswer question={question} review={review} />
                </>
              ) : gradingMode === 'ungraded' ? (
                <p className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600">
                  Not graded. Compare your answer with the course material.
                </p>
              ) : (
                <p className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600">
                  Verification unavailable — Coursera did not expose a verified correct answer for
                  this question. Your answer was saved for self-review.
                </p>
              )}
              {review.explanation_html ? (
                <div
                  className={`mt-2 text-xs text-slate-600 ${promptClass}`}
                  dangerouslySetInnerHTML={{ __html: review.explanation_html }}
                />
              ) : null}
              <OptionFeedback question={question} review={review} />
            </div>
          ) : null}
        </div>
      </div>
    </section>
  );
}

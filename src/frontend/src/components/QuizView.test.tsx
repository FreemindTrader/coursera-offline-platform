import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../api';
import type { Lesson, Quiz, QuizAttempt } from '../api';
import { LessonView } from './LessonView';
import { QuizView } from './QuizView';

vi.mock('../api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api')>();
  return {
    ...actual,
    fetchQuizForLesson: vi.fn(),
    fetchQuizAttempts: vi.fn(),
    createQuizAttempt: vi.fn(),
    saveQuizAnswers: vi.fn(),
    submitQuizAttempt: vi.fn(),
  };
});

const fetchQuizForLesson = vi.mocked(api.fetchQuizForLesson);
const fetchQuizAttempts = vi.mocked(api.fetchQuizAttempts);
const createQuizAttempt = vi.mocked(api.createQuizAttempt);
const saveQuizAnswers = vi.mocked(api.saveQuizAnswers);
const submitQuizAttempt = vi.mocked(api.submitQuizAttempt);

const quiz: Quiz = {
  id: 7,
  lesson_id: 12,
  module_id: 3,
  course_id: 1,
  title: 'Readiness Quiz',
  question_count: 3,
  grading_available: false,
  grading_mode: 'ungraded',
  description_html: '<p>Answer all questions.</p>',
  warnings: [
    'Official answer key, grading metadata and feedback are not present in downloaded Coursera quiz files; this quiz runs as ungraded practice.',
  ],
  source_format: 'dl_coursera-html-v1',
  format_version: 'quiz-v1',
  source_file: '01@module/01@quiz/01@quiz.html',
  questions: [
    {
      key: 'q-1',
      source_id: '',
      position: 1,
      question_type: 'text',
      prompt_html: '<p>Explain loops.</p>',
      options: [],
      points: 1,
    },
    {
      key: 'single',
      source_id: 'single',
      position: 2,
      question_type: 'single_choice',
      prompt_html: '<p>Which option?</p>',
      options: [
        { key: 'opt-1', text_html: '<p>First</p>' },
        { key: 'opt-2', text_html: '<p>Second</p>' },
      ],
      points: 1,
    },
    {
      key: 'multi',
      source_id: 'multi',
      position: 3,
      question_type: 'multiple_choice',
      prompt_html: '<p>Select all.</p>',
      options: [
        { key: 'opt-1', text_html: '<p>Alpha</p>' },
        { key: 'opt-2', text_html: '<p>Beta</p>' },
      ],
      points: 1,
    },
  ],
};

function makeAttempt(overrides: Partial<QuizAttempt> = {}): QuizAttempt {
  return {
    id: 21,
    quiz_id: 7,
    user_key: 'local',
    status: 'in_progress',
    answers: {},
    score: null,
    max_score: null,
    graded: false,
    started_at: '2026-12-18T10:00:00Z',
    submitted_at: null,
    updated_at: '2026-12-18T10:00:00Z',
    review: null,
    ...overrides,
  };
}

const lesson: Lesson = {
  id: 12,
  module_id: 3,
  title: 'Readiness Quiz',
  group_title: '',
  lesson_type: 'quiz',
  position: 1,
  duration: null,
  available: true,
  has_subtitles: false,
  has_quiz: true,
  progress: { completed: false, position_seconds: 0, updated_at: null },
  resources: [
    {
      id: 40,
      kind: 'reading',
      name: '01@quiz.html',
      language: '',
      mime: 'text/html',
      available: true,
    },
  ],
};

beforeEach(() => {
  vi.resetAllMocks();
  fetchQuizForLesson.mockResolvedValue(quiz);
  fetchQuizAttempts.mockResolvedValue([]);
});

describe('QuizView', () => {
  it('renders an ungraded downloaded quiz with honest messaging and all question types', async () => {
    render(<QuizView lessonId={12} />);

    expect(await screen.findByText(/Offline practice quiz — ungraded/)).toBeInTheDocument();
    expect(screen.getByText('Explain loops.')).toBeInTheDocument();
    expect(screen.getByText('Answer all questions.')).toBeInTheDocument();
    expect(screen.getByRole('textbox')).toBeInTheDocument();
    expect(screen.getAllByRole('radio')).toHaveLength(2);
    expect(screen.getAllByRole('checkbox')).toHaveLength(2);
    expect(screen.getByRole('button', { name: 'Submit for self-review' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Save draft' })).toBeInTheDocument();
    expect(screen.queryByText(/Local score/)).toBeNull();
    expect(screen.queryByText(/Correct \(/)).toBeNull();
  });

  it('saves a draft by creating an attempt and sending the selected answers', async () => {
    const created = makeAttempt();
    const saved = makeAttempt({ answers: { 'q-1': 'my answer' } });
    createQuizAttempt.mockResolvedValue(created);
    saveQuizAnswers.mockResolvedValue(saved);
    fetchQuizAttempts.mockResolvedValueOnce([]).mockResolvedValue([saved]);
    render(<QuizView lessonId={12} />);

    const textarea = await screen.findByRole('textbox');
    fireEvent.change(textarea, { target: { value: 'my answer' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save draft' }));

    await waitFor(() => expect(createQuizAttempt).toHaveBeenCalledWith(7, { user: 'local', retry: false }));
    await waitFor(() =>
      expect(saveQuizAnswers).toHaveBeenCalledWith(21, {
        user: 'local',
        answers: { 'q-1': 'my answer' },
      }),
    );
    expect(await screen.findByText('Draft saved.')).toBeInTheDocument();
  });

  it('submits answers without inventing a score or correctness', async () => {
    const created = makeAttempt();
    const submitted = makeAttempt({
      status: 'submitted',
      answers: { single: 'opt-2', multi: ['opt-1'] },
      submitted_at: '2026-12-18T10:05:00Z',
      review: [
        {
          question_key: 'q-1',
          position: 1,
          question_type: 'text',
          answer: null,
          earned: null,
          points: 1,
          correct: null,
          graded: false,
          correct_options: null,
          accepted_answers: null,
          explanation_html: '',
        },
        {
          question_key: 'single',
          position: 2,
          question_type: 'single_choice',
          answer: 'opt-2',
          earned: null,
          points: 1,
          correct: null,
          graded: false,
          correct_options: null,
          accepted_answers: null,
          explanation_html: '',
        },
        {
          question_key: 'multi',
          position: 3,
          question_type: 'multiple_choice',
          answer: ['opt-1'],
          earned: null,
          points: 1,
          correct: null,
          graded: false,
          correct_options: null,
          accepted_answers: null,
          explanation_html: '',
        },
      ],
    });
    createQuizAttempt.mockResolvedValue(created);
    submitQuizAttempt.mockResolvedValue(submitted);
    fetchQuizAttempts.mockResolvedValueOnce([]).mockResolvedValue([submitted]);
    render(<QuizView lessonId={12} />);

    await screen.findByText(/Offline practice quiz — ungraded/);
    fireEvent.click(screen.getByRole('radio', { name: 'Second' }));
    fireEvent.click(screen.getByRole('checkbox', { name: 'Alpha' }));
    fireEvent.click(screen.getByRole('button', { name: 'Submit for self-review' }));

    await waitFor(() =>
      expect(submitQuizAttempt).toHaveBeenCalledWith(21, {
        user: 'local',
        answers: { single: 'opt-2', multi: ['opt-1'] },
      }),
    );
    expect(await screen.findByText('Attempt submitted')).toBeInTheDocument();
    expect(
      screen.getByText(/This quiz is ungraded\. Your answers are saved for self-review/),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/Not graded\. Compare your answer/)).toHaveLength(3);
    expect(screen.queryByText(/Local score/)).toBeNull();
    expect(screen.queryByText(/Correct \(/)).toBeNull();
    expect(screen.getByRole('button', { name: 'Retry quiz' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Second' })).toBeDisabled();
    expect(screen.getByText(/Attempt #21/)).toBeInTheDocument();
  });

  it('shows local deterministic grading clearly labelled as not official', async () => {
    const gradedQuiz: Quiz = {
      ...quiz,
      grading_available: true,
      grading_mode: 'local-deterministic',
    };
    fetchQuizForLesson.mockResolvedValue(gradedQuiz);
    const submitted = makeAttempt({
      status: 'submitted',
      graded: true,
      score: 1,
      max_score: 2,
      submitted_at: '2026-12-18T10:05:00Z',
      review: [
        {
          question_key: 'single',
          position: 2,
          question_type: 'single_choice',
          answer: 'opt-2',
          earned: 1,
          points: 1,
          correct: true,
          graded: true,
          correct_options: ['opt-2'],
          accepted_answers: null,
          explanation_html: '<p>Local explanation.</p>',
        },
        {
          question_key: 'multi',
          position: 3,
          question_type: 'multiple_choice',
          answer: ['opt-1'],
          earned: 0,
          points: 1,
          correct: false,
          graded: true,
          correct_options: ['opt-2'],
          accepted_answers: null,
          explanation_html: '',
        },
      ],
    });
    fetchQuizAttempts.mockResolvedValue([submitted]);
    render(<QuizView lessonId={12} />);

    expect(await screen.findByText('Locally graded quiz')).toBeInTheDocument();
    expect(screen.getAllByText(/not official Coursera grading/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Local score:/)).toBeInTheDocument();
    expect(screen.getByText('1 / 2')).toBeInTheDocument();
    expect(screen.getByText('Correct (1 / 1)')).toBeInTheDocument();
    expect(screen.getByText('Incorrect (0 / 1)')).toBeInTheDocument();
    expect(screen.getByText('Local explanation.')).toBeInTheDocument();
  });

  it('shows verified Coursera feedback, correct answers and offline score', async () => {
    const verifiedQuiz: Quiz = {
      ...quiz,
      grading_available: true,
      grading_mode: 'coursera-verified',
      grading_source: 'coursera_attempt_review',
      warnings: [],
      official_feedback: {
        available: true,
        status: 'graded',
        source: 'coursera_attempt_review',
        feedback_id: 'feedback-1',
        submission_id: 'submission-1',
        attempt_id: 'submission-1',
        latest_score: 2,
        highest_score: 2,
        max_score: 3,
        fetched_at: '2026-12-21T00:00:00Z',
        verified_questions: 3,
        total_questions: 3,
        imported: true,
      },
    };
    fetchQuizForLesson.mockResolvedValue(verifiedQuiz);
    const submitted = makeAttempt({
      status: 'submitted',
      graded: true,
      score: 2,
      max_score: 3,
      answers: { 'q-1': 'State the difference.', single: 'opt-2', multi: ['opt-1'] },
      submitted_at: '2026-12-21T10:05:00Z',
      review: [
        {
          question_key: 'q-1',
          position: 1,
          question_type: 'text',
          answer: 'State the difference.',
          earned: 1,
          points: 1,
          correct: true,
          graded: true,
          correct_options: [],
          accepted_answers: ['State the difference.'],
          explanation_html: '<p>Official text explanation.</p>',
          answer_status: 'verified',
          answer_source: 'coursera_attempt_review',
          official_correctness: 'CORRECT',
        },
        {
          question_key: 'single',
          position: 2,
          question_type: 'single_choice',
          answer: 'opt-2',
          earned: 1,
          points: 1,
          correct: true,
          graded: true,
          correct_options: ['opt-2'],
          accepted_answers: null,
          explanation_html: '<p>Because the second option is correct.</p>',
          answer_status: 'verified',
          answer_source: 'coursera_attempt_review',
          official_correctness: 'CORRECT',
        },
        {
          question_key: 'multi',
          position: 3,
          question_type: 'multiple_choice',
          answer: ['opt-1'],
          earned: 0,
          points: 1,
          correct: false,
          graded: true,
          correct_options: ['opt-1'],
          accepted_answers: null,
          explanation_html: '<p>Select every correct option.</p>',
          answer_status: 'verified',
          answer_source: 'coursera_attempt_review',
          official_correctness: 'INCORRECT',
        },
      ],
    });
    fetchQuizAttempts.mockResolvedValue([submitted]);
    render(<QuizView lessonId={12} />);

    expect(await screen.findByText('Verified Coursera quiz feedback')).toBeInTheDocument();
    expect(screen.getByText('Official Coursera attempt outcome: 2 / 3')).toBeInTheDocument();
    expect(screen.getByText(/Score from verified Coursera answers:/)).toBeInTheDocument();
    expect(screen.getByText('2 / 3')).toBeInTheDocument();
    expect(screen.getByText('Verified accepted answer:')).toBeInTheDocument();
    expect(screen.getAllByText('Verified correct answer:').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('Official text explanation.').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Because the second option is correct.').length).toBeGreaterThan(0);
    expect(screen.getByRole('button', { name: 'Retry quiz' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Second' })).toBeDisabled();
    expect(screen.queryByText(/Locally graded quiz/)).toBeNull();
  });

  it('shows shared checkbox option feedback once as official Coursera feedback', async () => {
    const sharedQuiz: Quiz = {
      ...quiz,
      question_count: 1,
      grading_available: true,
      grading_mode: 'coursera-verified',
      grading_source: 'coursera_attempt_review',
      warnings: [],
      official_feedback: {
        available: true,
        status: 'graded',
        source: 'coursera_attempt_review',
        feedback_id: 'feedback-2',
        submission_id: 'submission-2',
        attempt_id: 'submission-2',
        latest_score: 1,
        highest_score: 1,
        max_score: 1,
        fetched_at: '2026-12-21T00:00:00Z',
        verified_questions: 1,
        total_questions: 1,
        imported: true,
      },
      questions: [quiz.questions[2]],
    };
    fetchQuizForLesson.mockResolvedValue(sharedQuiz);
    const submitted = makeAttempt({
      status: 'submitted',
      graded: true,
      score: 1,
      max_score: 1,
      answers: { multi: ['opt-1'] },
      submitted_at: '2026-12-21T10:05:00Z',
      review: [
        {
          question_key: 'multi',
          position: 1,
          question_type: 'multiple_choice',
          answer: ['opt-1'],
          earned: 1,
          points: 1,
          correct: true,
          graded: true,
          correct_options: ['opt-1'],
          accepted_answers: null,
          explanation_html: '',
          option_feedback: [
            { option_key: 'opt-1', feedback_html: '<p>Shared rationale.</p>', correct: true },
            { option_key: 'opt-2', feedback_html: '<p>Shared rationale.</p>', correct: false },
          ],
          answer_status: 'verified',
          answer_source: 'coursera_attempt_review',
          official_correctness: 'CORRECT',
        },
      ],
    });
    fetchQuizAttempts.mockResolvedValue([submitted]);
    render(<QuizView lessonId={12} />);

    expect(await screen.findByText('Official Coursera feedback:')).toBeInTheDocument();
    expect(screen.getAllByText('Shared rationale.')).toHaveLength(1);
  });

  it('labels distinct per-option feedback and skips text already shown as the explanation', async () => {
    const distinctQuiz: Quiz = {
      ...quiz,
      question_count: 1,
      grading_available: true,
      grading_mode: 'coursera-verified',
      grading_source: 'coursera_attempt_review',
      warnings: [],
      official_feedback: {
        available: true,
        status: 'graded',
        source: 'coursera_attempt_review',
        feedback_id: 'feedback-3',
        submission_id: 'submission-3',
        attempt_id: 'submission-3',
        latest_score: 1,
        highest_score: 1,
        max_score: 1,
        fetched_at: '2026-12-21T00:00:00Z',
        verified_questions: 1,
        total_questions: 1,
        imported: true,
      },
      questions: [quiz.questions[2]],
    };
    fetchQuizForLesson.mockResolvedValue(distinctQuiz);
    const submitted = makeAttempt({
      status: 'submitted',
      graded: true,
      score: 1,
      max_score: 1,
      answers: { multi: ['opt-1'] },
      submitted_at: '2026-12-21T10:05:00Z',
      review: [
        {
          question_key: 'multi',
          position: 1,
          question_type: 'multiple_choice',
          answer: ['opt-1'],
          earned: 1,
          points: 1,
          correct: true,
          graded: true,
          correct_options: ['opt-1'],
          accepted_answers: null,
          explanation_html: '<p>Question explanation.</p>',
          option_feedback: [
            { option_key: 'opt-1', feedback_html: '<p>Question explanation.</p>', correct: true },
            { option_key: 'opt-2', feedback_html: '<p>Beta misconception.</p>', correct: false },
          ],
          answer_status: 'verified',
          answer_source: 'coursera_attempt_review',
          official_correctness: 'CORRECT',
        },
      ],
    });
    fetchQuizAttempts.mockResolvedValue([submitted]);
    render(<QuizView lessonId={12} />);

    expect(await screen.findByText('Official Coursera feedback for the option:')).toBeInTheDocument();
    expect(screen.getAllByText('Question explanation.')).toHaveLength(1);
    expect(screen.getByText('Beta misconception.')).toBeInTheDocument();
  });

  it('marks unverified questions unavailable in a partially verified quiz', async () => {
    const partialQuiz: Quiz = {
      ...quiz,
      question_count: 2,
      grading_available: false,
      grading_mode: 'coursera-partial',
      grading_source: 'coursera_attempt_review',
      warnings: [
        'Official Coursera post-submission feedback is imported, but verified correct answers are available for only 1 of 2 questions; the remaining answers are explicitly unknown and are not invented.',
      ],
      official_feedback: {
        available: true,
        status: 'graded',
        source: 'coursera_attempt_review',
        feedback_id: 'feedback-1',
        submission_id: 'submission-1',
        attempt_id: 'submission-1',
        latest_score: 1,
        highest_score: 1,
        max_score: 2,
        fetched_at: '2026-12-21T00:00:00Z',
        verified_questions: 1,
        total_questions: 2,
        imported: true,
      },
      questions: quiz.questions.slice(1),
    };
    fetchQuizForLesson.mockResolvedValue(partialQuiz);
    const submitted = makeAttempt({
      status: 'submitted',
      graded: false,
      score: null,
      max_score: null,
      answers: { single: 'opt-2', multi: ['opt-1'] },
      submitted_at: '2026-12-21T10:05:00Z',
      review: [
        {
          question_key: 'single',
          position: 2,
          question_type: 'single_choice',
          answer: 'opt-2',
          earned: 1,
          points: 1,
          correct: true,
          graded: true,
          correct_options: ['opt-2'],
          accepted_answers: null,
          explanation_html: '',
          answer_status: 'verified',
          answer_source: 'coursera_attempt_review',
          official_correctness: 'CORRECT',
        },
        {
          question_key: 'multi',
          position: 3,
          question_type: 'multiple_choice',
          answer: ['opt-1'],
          earned: null,
          points: 1,
          correct: null,
          graded: false,
          correct_options: null,
          accepted_answers: null,
          explanation_html: '',
          answer_status: 'unknown',
          answer_source: '',
        },
      ],
    });
    fetchQuizAttempts.mockResolvedValue([submitted]);
    render(<QuizView lessonId={12} />);

    expect(await screen.findByText('Partially verified quiz')).toBeInTheDocument();
    expect(
      screen.getByText(/Some answers were verified by official Coursera feedback; the remaining answers are unknown, so no overall score is shown\./),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Verification unavailable — Coursera did not expose a verified correct answer for this question\./),
    ).toBeInTheDocument();
    expect(screen.getByText('Verified correct answer:')).toBeInTheDocument();
    expect(screen.queryByText(/Local score/)).toBeNull();
    expect(screen.queryByText(/Score from verified Coursera answers/)).toBeNull();
    expect(screen.queryByText(/Not graded\. Compare your answer/)).toBeNull();
  });

  it('explains when no submitted Coursera attempt was available for official feedback', async () => {
    const noSubmissionQuiz: Quiz = {
      ...quiz,
      official_feedback: {
        available: false,
        status: 'no_submission',
        source: 'coursera_attempt_review',
        feedback_id: '',
        submission_id: '',
        attempt_id: '',
        latest_score: null,
        highest_score: null,
        max_score: null,
        fetched_at: '2026-12-21T00:00:00Z',
        verified_questions: 0,
        total_questions: 0,
        imported: true,
      },
    };
    fetchQuizForLesson.mockResolvedValue(noSubmissionQuiz);
    render(<QuizView lessonId={12} />);

    expect(await screen.findByText(/No submitted Coursera attempt was found for this quiz/)).toBeInTheDocument();
    expect(screen.getByText(/Offline practice quiz — ungraded/)).toBeInTheDocument();
  });

  it('starts a new attempt on retry after a submitted attempt', async () => {
    const submitted = makeAttempt({
      status: 'submitted',
      submitted_at: '2026-12-18T10:05:00Z',
      review: [],
    });
    const fresh = makeAttempt({ id: 22 });
    fetchQuizAttempts.mockResolvedValueOnce([submitted]).mockResolvedValue([fresh, submitted]);
    createQuizAttempt.mockResolvedValue(fresh);
    render(<QuizView lessonId={12} />);

    await screen.findByText('Attempt submitted');
    fireEvent.click(screen.getByRole('button', { name: 'Retry quiz' }));

    await waitFor(() => expect(createQuizAttempt).toHaveBeenCalledWith(7, { user: 'local', retry: true }));
    expect(await screen.findByRole('button', { name: 'Submit for self-review' })).toBeInTheDocument();
    expect(screen.getByRole('textbox')).not.toBeDisabled();
  });

  it('shows an error when the lesson has no parsed quiz', async () => {
    fetchQuizForLesson.mockRejectedValue(new Error('No parsed offline quiz for this lesson'));
    render(<QuizView lessonId={99} />);
    expect(await screen.findByRole('alert')).toHaveTextContent('No parsed offline quiz for this lesson');
  });
});

describe('LessonView parsed quiz integration', () => {
  it('routes a lesson with has_quiz to the interactive quiz instead of the raw reading frame', async () => {
    render(
      <LessonView
        lesson={lesson}
        courseId={1}
        onSavePosition={() => {}}
        onCompleted={() => {}}
        onToggleComplete={() => {}}
        saving={false}
      />,
    );
    expect(await screen.findByText(/Offline practice quiz — ungraded/)).toBeInTheDocument();
    expect(screen.queryByTitle('Readiness Quiz')).toBeNull();
  });

  it('keeps the legacy reading fallback when a quiz was not parsed', () => {
    render(
      <LessonView
        lesson={{ ...lesson, has_quiz: false }}
        courseId={1}
        onSavePosition={() => {}}
        onCompleted={() => {}}
        onToggleComplete={() => {}}
        saving={false}
      />,
    );
    expect(screen.getByTitle('Readiness Quiz')).toBeInTheDocument();
    expect(screen.getByText(/Offline practice quiz/)).toBeInTheDocument();
  });
});

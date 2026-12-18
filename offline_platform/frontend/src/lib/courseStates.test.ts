import { describe, expect, it } from 'vitest';
import type { CourseSummary, DownloadJob, EnrolledCourse, EnrolledProgram } from '../api';
import { buildCourseCards } from './courseStates';

function enrolled(slug: string): EnrolledCourse {
  return {
    id: `id-${slug}`,
    slug,
    title: `Course ${slug}`,
    description: 'A course description.',
    photo_url: null,
    partner_name: 'Partner',
    in_library: false,
  };
}

function local(slug: string, id: number, completedCount: number, total: number): CourseSummary {
  return {
    id,
    slug,
    title: `Course ${slug}`,
    description: 'A course description.',
    kind: 'course',
    collection_slug: '',
    collection_title: '',
    provider: 'Partner',
    artwork_url: null,
    source_url: '',
    module_count: 1,
    lesson_count: total,
    group_count: 0,
    completed_count: completedCount,
    progress_percent: total === 0 ? 0 : (completedCount / total) * 100,
    last_lesson_id: completedCount > 0 ? 7 : null,
    last_accessed: null,
  };
}

function job(slug: string, status: string, progress: number): DownloadJob {
  return {
    id: 1,
    slug,
    url: `https://www.coursera.org/learn/${slug}`,
    spec: false,
    destination: 'C:/Coursera/Archive',
    status,
    progress,
    message: 'Downloading: example',
    error: '',
    created_at: '2026-12-13T00:00:00Z',
    started_at: null,
    finished_at: null,
  };
}

describe('buildCourseCards', () => {
  it('state A: not downloaded shows available with no learning progress', () => {
    const { cards } = buildCourseCards([enrolled('alpha')], [], []);
    expect(cards[0].state).toBe('available');
    expect(cards[0].learning_progress).toBe(0);
    expect(cards[0].download_progress).toBe(0);
    expect(cards[0].local_course_id).toBeNull();
  });

  it('state B: active job reports real download progress', () => {
    const { cards } = buildCourseCards([enrolled('alpha')], [], [job('alpha', 'running', 67)]);
    expect(cards[0].state).toBe('downloading');
    expect(cards[0].download_progress).toBe(67);
  });

  it('state C: downloaded, never studied, shows Start Learning at 0%', () => {
    const { cards } = buildCourseCards([enrolled('alpha')], [local('alpha', 11, 0, 10)], []);
    expect(cards[0].state).toBe('not-started');
    expect(cards[0].learning_progress).toBe(0);
    expect(cards[0].local_course_id).toBe(11);
  });

  it('state D: partial completion shows in progress', () => {
    const { cards } = buildCourseCards([enrolled('alpha')], [local('alpha', 11, 4, 10)], []);
    expect(cards[0].state).toBe('in-progress');
    expect(cards[0].learning_progress).toBe(40);
    expect(cards[0].last_lesson_id).toBe(7);
  });

  it('state E: full completion shows completed', () => {
    const { cards } = buildCourseCards([enrolled('alpha')], [local('alpha', 11, 10, 10)], []);
    expect(cards[0].state).toBe('completed');
    expect(cards[0].learning_progress).toBe(100);
  });

  it('preparing: transfer finished but course is not indexed yet', () => {
    const { cards } = buildCourseCards([enrolled('alpha')], [], [job('alpha', 'completed', 100)]);
    expect(cards[0].state).toBe('preparing');
  });

  it('preparing while import is running', () => {
    const { cards } = buildCourseCards([enrolled('alpha')], [], [job('alpha', 'importing', 95)]);
    expect(cards[0].state).toBe('preparing');
  });

  it('failed download exposes the job for retry', () => {
    const { cards } = buildCourseCards([enrolled('alpha')], [], [job('alpha', 'failed', 30)]);
    expect(cards[0].state).toBe('failed');
    expect(cards[0].job_id).toBe(1);
  });

  it('local-only library courses stay accessible when not enrolled', () => {
    const { cards, localOnly } = buildCourseCards([enrolled('alpha')], [local('beta', 22, 2, 4)], []);
    expect(cards).toHaveLength(1);
    expect(localOnly[0].slug).toBe('beta');
    expect(localOnly[0].state).toBe('in-progress');
    expect(localOnly[0].enrolled).toBe(false);
  });

  it('local course keeps progress when enrollment is temporarily unavailable', () => {
    const { cards, localOnly } = buildCourseCards([], [local('beta', 22, 1, 2)], []);
    expect(cards).toHaveLength(0);
    expect(localOnly[0].learning_progress).toBe(50);
  });
});

describe('buildCourseCards classification', () => {
  it('lists enrolled but undownloaded courses as Available to Download', () => {
    const { available, managing, downloaded } = buildCourseCards(
      [enrolled('one'), enrolled('two'), enrolled('three')],
      [],
      [],
    );
    expect(available.map((card) => card.slug)).toEqual(['one', 'two', 'three']);
    expect(managing).toHaveLength(0);
    expect(downloaded).toHaveLength(0);
    expect(available.every((card) => card.state === 'available')).toBe(true);
    expect(available.every((card) => card.learning_progress === 0)).toBe(true);
  });

  it('moves downloaded courses to Downloaded Courses only', () => {
    const { available, managing, downloaded } = buildCourseCards(
      [enrolled('alpha')],
      [local('alpha', 11, 0, 10)],
      [],
    );
    expect(available).toHaveLength(0);
    expect(managing).toHaveLength(0);
    expect(downloaded.map((card) => card.slug)).toEqual(['alpha']);
    expect(downloaded[0].local_course_id).toBe(11);
  });

  it('keeps active, partial and failed downloads out of Available to Download', () => {
    const active = buildCourseCards([enrolled('active')], [], [job('active', 'running', 40)]);
    expect(active.available).toHaveLength(0);
    expect(active.managing[0].state).toBe('downloading');

    const partial = buildCourseCards([enrolled('partial')], [], [job('partial', 'cancelled', 15)]);
    expect(partial.available).toHaveLength(0);
    expect(partial.managing[0].state).toBe('partial');

    const failed = buildCourseCards([enrolled('failed')], [], [job('failed', 'failed', 20)]);
    expect(failed.available).toHaveLength(0);
    expect(failed.managing[0].state).toBe('failed');
  });

  it('uses server download_status when no job rows are loaded yet', () => {
    const withStatus = (slug: string, status: NonNullable<EnrolledCourse['download_status']>): EnrolledCourse => ({
      ...enrolled(slug),
      download_status: status,
    });
    const { available, managing } = buildCourseCards(
      [
        withStatus('fresh', 'not_downloaded'),
        withStatus('running', 'downloading'),
        withStatus('cut', 'partial'),
        withStatus('broken', 'failed'),
      ],
      [],
      [],
    );
    expect(available.map((card) => card.slug)).toEqual(['fresh']);
    expect(managing.map((card) => card.state)).toEqual(['downloading', 'partial', 'failed']);
  });

  it('deduplicates courses by stable slug and ignores job duplicates', () => {
    const { available, downloaded } = buildCourseCards(
      [enrolled('alpha'), enrolled('alpha')],
      [local('beta', 22, 0, 4), local('beta', 23, 0, 4)],
      [],
    );
    expect(available.filter((card) => card.slug === 'alpha')).toHaveLength(1);
    expect(downloaded.filter((card) => card.slug === 'beta')).toHaveLength(1);
  });

  it('surfaces provider and specialization membership on cards', () => {
    const withProgram = {
      ...enrolled('alpha'),
      partner_name: 'IBM',
    };
    const program: EnrolledProgram = {
      slug: 'ai-program',
      title: 'AI Specialization',
      description: '',
      photo_url: null,
      partner_name: 'IBM',
      course_count: 2,
      in_library_courses: 0,
      courses: [withProgram],
    };
    const { available } = buildCourseCards([withProgram], [], [], { programs: [program] });
    expect(available[0].provider).toBe('IBM');
    expect(available[0].program_titles).toEqual(['AI Specialization']);
  });

  it('uses learning status to label a started downloaded course as in progress', () => {
    const learning = [
      {
        course_id: 11,
        slug: 'alpha',
        title: 'Course alpha',
        description: '',
        artwork_url: null,
        provider: 'Partner',
        collection_slug: '',
        collection_title: '',
        learning_status: 'in_progress' as const,
        progress_percent: 0,
        completed_count: 0,
        lesson_count: 10,
        started_at: '2026-12-18T10:00:00',
        last_studied_at: '2026-12-18T10:00:00',
        paused_at: null,
        last_lesson_id: null,
        last_lesson_title: '',
        resume_lesson_id: 7,
        resume_lesson_title: 'Intro',
      },
    ];
    const { downloaded } = buildCourseCards([enrolled('alpha')], [local('alpha', 11, 0, 10)], [], { learning });
    expect(downloaded[0].state).toBe('in-progress');
  });
});

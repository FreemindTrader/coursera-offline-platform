import logging
import argparse
import os
import pickle
import json
import sys
import textwrap

import requests

from tqdm import tqdm

import dl_coursera

from dl_coursera.lib.misc import (
    change_ext,
    get_latest_app_version,
    get_current_app_version,
)
from dl_coursera.lib.TaskScheduler import TaskScheduler
from dl_coursera.Crawler import Crawler, login
from dl_coursera.DLTaskGatherer import DLTaskGatherer
from dl_coursera.Downloader import DownloaderBuiltin
from dl_coursera.define import *
from dl_coursera.media_export import cli as media_cli
from dl_coursera.lti_notebooks import sync_lti_notebooks


def _dir_cache(outdir, slug):
    return os.path.join(outdir, slug, '.cache')


def _file_log(outdir, slug):
    return os.path.join(_dir_cache(outdir, slug), 'main.log')


def _file_pkl_crawl(outdir, slug):
    return os.path.join(_dir_cache(outdir, slug), 'crawl.pkl')


def _file_json_options(outdir, slug):
    return os.path.join(_dir_cache(outdir, slug), 'options.json')


def _options_for_cache(args):
    return {
        'quiz': args.get('quiz', False),
        'download_reading_audio': args.get('download_reading_audio', False),
        'sync_missing': bool(args.get('sync_missing', False)),
    }


def _file_json_resource_sync(outdir, slug):
    return os.path.join(_dir_cache(outdir, slug), 'resource-sync.json')


def _missing_dl_tasks(tasks):
    """Return tasks whose target file is absent or empty.

    This is the resource-level completeness check used by ``--sync-missing``.
    An existing non-empty file is never re-downloaded, regardless of the
    course-level completion flag or crawl cache age.
    """
    missing = []
    for task in tasks:
        filename = task.get('filename') or ''
        if not filename or not os.path.isfile(filename) or os.path.getsize(filename) == 0:
            missing.append(task)
    return missing


def _parse_subtitles(value):
    if not value:
        return None
    langs = value.split(',')
    if any(not lang or lang != lang.strip() for lang in langs):
        raise argparse.ArgumentTypeError(
            '--subtitles must be comma-separated language codes without spaces'
        )
    return langs


def _refresh_cache(outdir, slug, args):
    """Invalidate the crawl cache when crawl-affecting options change."""

    options = _options_for_cache(args)
    options_file = _file_json_options(outdir, slug)

    old_options = None
    if os.path.exists(options_file):
        try:
            with open(options_file, encoding='UTF-8') as ifs:
                old_options = json.load(ifs)
        except (OSError, ValueError):
            pass

    # A sync always refreshes the inventory: resources may have appeared since
    # the original download (for example quizzes added to the source course).
    if old_options == options and not options.get('sync_missing'):
        return

    file_pkl = _file_pkl_crawl(outdir, slug)
    cache_files = {file_pkl, change_ext(file_pkl, 'json')}

    crawl_options = ('quiz', 'download_reading_audio')
    if (
        not options.get('sync_missing')
        and old_options is not None
        and all(old_options.get(key) == options[key] for key in crawl_options)
    ):
        cache_files = set()

    # Keep the previous inventory recoverable. A crawl can fail (expired
    # cookies, network outage) after invalidation; deleting the cache outright
    # would leave a previously downloaded course without its source of truth.
    for filename in cache_files:
        if os.path.exists(filename):
            try:
                os.replace(filename, filename + '.prev')
            except OSError:
                pass

    with open(options_file, 'w', encoding='UTF-8') as ofs:
        json.dump(options, ofs, indent=4)


def _prev_cache_files(outdir, slug):
    file_pkl = _file_pkl_crawl(outdir, slug)
    return (file_pkl, change_ext(file_pkl, 'json'))


def _restore_prev_cache(outdir, slug):
    """Put the pre-invalidation cache back when a fresh crawl could not run."""
    for filename in _prev_cache_files(outdir, slug):
        previous = filename + '.prev'
        if os.path.exists(previous):
            os.replace(previous, filename)


def _clear_prev_cache(outdir, slug):
    for filename in _prev_cache_files(outdir, slug):
        try:
            os.remove(filename + '.prev')
        except FileNotFoundError:
            pass


def crawl(
    cookies_file, slug, outdir, is_spec, include_quiz=False, download_reading_audio=False
):
    file_pkl = _file_pkl_crawl(outdir, slug)
    if os.path.exists(file_pkl):
        with open(file_pkl, 'rb') as ifs:
            return pickle.load(ifs)

    with requests.Session() as sess:
        login(sess, cookies_file=cookies_file)

        # Check whether the specialization/course exists

        if is_spec:
            if 'elements' not in sess.get(URL_SPEC(slug)).json():
                raise SpecNotExistExcepton(slug)
        else:
            if 'elements' not in sess.get(URL_COURSE_1(slug)).json():
                raise CourseNotExistExcepton(slug)

        # Check whether the cookies_file expires

        course = Course(slug=COURSE_0)
        d = sess.get(URL_COURSE_1(course['slug'])).json()
        course['id'] = d['elements'][0]['id']

        d = sess.get(URL_COURSE_REFERENCES(course['id'])).json()
        if d.get('errorCode') == 'Not Authorized':
            raise CookiesExpiredException()
        assert 'errorCode' not in d

    with TaskScheduler() as ts, requests.Session() as sess:
        with tqdm(
            desc='Crawling...',
            bar_format='{bar:31} [{percentage:3.0f}%] {n_fmt}/{total_fmt} {desc}',
        ) as bar:
            total = 0
            done = 0

            def _hook_add():
                nonlocal total
                total += 1
                bar.reset(total)
                bar.update(done)
                bar.refresh()

            def _hook_done():
                nonlocal done
                done += 1
                bar.update()
                bar.refresh()

            def _hook_retry():
                bar.refresh()

            ts.start(
                n_worker=1,
                hook_add=_hook_add,
                hook_done=_hook_done,
                hook_retry=_hook_retry,
            )
            crawler = Crawler(
                ts=ts,
                sess=sess,
                cookies_file=cookies_file,
                include_quiz=include_quiz,
                download_reading_audio=download_reading_audio,
            )
            soc = crawler.crawl(slug=slug, is_spec=is_spec)

    with open(file_pkl, 'wb') as ofs:
        pickle.dump(soc, ofs)

    file_json = change_ext(file_pkl, 'json')
    with open(file_json, 'w', encoding='UTF-8') as ofs:
        ofs.write(soc.to_json())

    return soc


def gather_dl_tasks(
    outdir,
    soc,
    subtitle_langs=None,
    download_reading_audio=False,
    return_manifest=False,
    return_gatherer=False,
):
    gatherer = DLTaskGatherer(
        soc=soc,
        outdir=outdir,
        subtitle_langs=subtitle_langs,
        download_reading_audio=download_reading_audio,
    )
    dl_tasks = gatherer.gather()
    if return_gatherer:
        return dl_tasks, gatherer.audio_manifest, gatherer
    if return_manifest:
        return dl_tasks, gatherer.audio_manifest
    return dl_tasks


def _postprocess_reading_audio(
    audio_manifest,
    *,
    generate_subtitle_files=False,
    generate_mp4=False,
    alignment_device='auto',
    alignment_language='en',
    alignment_model=None,
):
    """Generate optional subtitle and MP4 files after downloads complete."""

    if not (generate_subtitle_files or generate_mp4):
        return

    from dl_coursera import reading_audio

    for entry in audio_manifest or []:
        audio_path = entry.get('audio')
        basename = entry.get('basename')
        if not audio_path or not basename or not os.path.isfile(audio_path):
            logging.warning(
                '[reading-audio] skipping post-processing; audio file is missing: %s',
                audio_path,
            )
            continue

        output_base = os.path.join(os.path.dirname(audio_path), basename)
        name = entry.get('name') or basename

        if generate_subtitle_files:
            text = entry.get('text') or ''
            if not text.strip():
                logging.warning(
                    '[reading-audio] skipping subtitles for %s; reading text is empty',
                    name,
                )
            else:
                try:
                    segments, paths, stats = reading_audio.generate_subtitles(
                        audio_path,
                        text,
                        output_base,
                        language=alignment_language,
                        device=alignment_device,
                        alignment_model=alignment_model,
                        report_path=output_base + '.subtitle-report.json',
                        return_stats=True,
                    )
                    logging.info(
                        '[reading-audio] wrote %d subtitle cues for %s: %s',
                        len(segments),
                        name,
                        ', '.join(paths),
                    )
                    logging.info(
                        '[reading-audio] alignment coverage %.1f%% '
                        '(%d/%d words), max cue %.2fs',
                        stats['coverage'] * 100,
                        stats['timed_words'],
                        stats['source_words'],
                        stats['max_cue_duration'],
                    )
                    for unresolved in stats['unresolved_sentences']:
                        logging.warning(
                            '[reading-audio] unresolved text for %s (%s): %s',
                            name,
                            unresolved['reason'],
                            unresolved['text'][:120],
                        )
                except Exception as exc:
                    logging.error(
                        '[reading-audio] subtitle generation failed for %s: %s: %s',
                        name,
                        type(exc).__name__,
                        exc,
                    )

        if generate_mp4:
            try:
                output_path = reading_audio.create_mp4(
                    audio_path, output_base + '.mp4'
                )
                logging.info('[reading-audio] wrote MP4 for %s: %s', name, output_path)
            except Exception as exc:
                logging.error(
                    '[reading-audio] MP4 generation failed for %s: %s: %s',
                    name,
                    type(exc).__name__,
                    exc,
                )


def download(dl_tasks):
    """Download every task and return the tasks that failed permanently."""

    if len(dl_tasks) == 0:
        return []

    with TaskScheduler() as ts:
        with tqdm(
            desc='Downloading...',
            bar_format='{bar:31} [{percentage:3.0f}%] {n_fmt}/{total_fmt} {desc}',
            total=len(dl_tasks),
        ) as bar:

            def _hook_done():
                bar.update(1)
                bar.refresh()

            def _hook_retry():
                bar.refresh()

            ts.start(n_worker=1, hook_done=_hook_done, hook_retry=_hook_retry)
            _cls_downloader = DownloaderBuiltin
            return _cls_downloader(dl_tasks=dl_tasks, ts=ts).download()


def _announce_newer_version():
    """Print a notice when a newer release exists; never block a download."""
    try:
        latest_version = get_latest_app_version()
        current_version = get_current_app_version()
    except Exception as exc:
        logging.warning('Version check skipped: %s: %s', type(exc).__name__, exc)
        return
    if latest_version > current_version:
        msg = textwrap.dedent(
            f"A newer version {latest_version} is available.",
        )
        print(msg, file=sys.stderr, flush=True)


def _report_download_failures(failures):
    if not failures:
        return
    logging.error(
        '#Download failures: %d task(s) did not complete after all retries',
        len(failures),
    )
    for item in failures:
        if isinstance(item, (tuple, list)) and len(item) >= 2:
            task, tb_msg = item[0], item[1]
        else:
            task, tb_msg = item, ''
        if isinstance(task, dict):
            filename = task.get('filename') or task.get('url') or '?'
        else:
            kwargs = getattr(task, 'kwargs', None)
            if isinstance(kwargs, dict):
                filename = kwargs.get('filename') or kwargs.get('url') or str(task)
            else:
                filename = str(task)
        if not isinstance(tb_msg, str):
            tb_msg = ''
        last_line = tb_msg.strip().splitlines()[-1] if tb_msg.strip() else ''
        logging.error('[download-failed] %s: %s', filename, last_line)


def _completeness_report_path(outdir, slug):
    return os.path.join(outdir, slug, 'completeness-report.json')


def _spec_audit_targets(spec_dir):
    """Map a specialization crawl cache to its downloaded child course dirs."""

    cache = os.path.join(spec_dir, '.cache', 'crawl.json')
    try:
        with open(cache, encoding='UTF-8') as ifs:
            payload = json.load(ifs)
    except (OSError, ValueError):
        return []
    courses = payload.get('courses') if isinstance(payload, dict) else None
    if not isinstance(courses, list):
        return []
    try:
        children = sorted(
            name
            for name in os.listdir(spec_dir)
            if os.path.isdir(os.path.join(spec_dir, name)) and not name.startswith('.')
        )
    except OSError:
        return []

    targets = []
    for index, course in enumerate(courses):
        if not isinstance(course, dict):
            continue
        prefix = '%02d@' % (index + 1)
        match = next((name for name in children if name.startswith(prefix)), None)
        slug = str(course.get('slug') or '')
        if match is None and slug:
            match = next(
                (
                    name
                    for name in children
                    if slug[:20].casefold() in name.casefold()
                ),
                None,
            )
        if match is not None:
            targets.append((os.path.join(spec_dir, match), course))
    return targets


def _audit_course_dirs(course_dir, *, is_spec=False, cookies_file=None, report_path=None):
    """Audit one course, or every course of a specialization."""

    if not is_spec:
        target = report_path or _completeness_report_path(
            os.path.dirname(os.path.normpath(course_dir)),
            os.path.basename(os.path.normpath(course_dir)),
        )
        _, code = _audit_download(
            course_dir, cookies_file=cookies_file, report_path=target
        )
        return code

    from dl_coursera import completeness

    code = 0
    for path, course in _spec_audit_targets(course_dir):
        name = os.path.basename(path)
        target = report_path
        if target:
            target = os.path.join(target, name + '.json')
        else:
            target = _completeness_report_path(course_dir, name)
        inventory = None
        slug = str(course.get('slug') or '')
        if cookies_file and slug:
            try:
                inventory = completeness.fetch_inventory(cookies_file, slug)
            except Exception as exc:
                logging.warning(
                    '[completeness] live inventory failed for %s (%s: %s); '
                    'falling back to the crawl cache',
                    slug,
                    type(exc).__name__,
                    exc,
                )
        if inventory is None:
            inventory = completeness.inventory_from_payload(
                course, fallback_title=name
            )
        cached = completeness.assets_from_payload(course)
        _, sub_code = _audit_download(
            path,
            cookies_file=None,
            inventory=inventory,
            cached=cached,
            report_path=target,
        )
        code = code or sub_code
    return code


def _audit_download(
    course_dir,
    *,
    cookies_file=None,
    report_path=None,
    inventory=None,
    cached=None,
):
    """Audit the finished download and never let a silent gap pass."""

    from dl_coursera import completeness

    if inventory is None and cookies_file:
        try:
            inventory = completeness.fetch_inventory(
                cookies_file, os.path.basename(os.path.normpath(course_dir))
            )
        except Exception as exc:
            logging.warning(
                '[completeness] live inventory failed (%s: %s); '
                'falling back to the crawl cache',
                type(exc).__name__,
                exc,
            )
    report, code = completeness.verify_and_report(
        course_dir,
        inventory=inventory,
        cached=cached,
        report_path=report_path,
    )
    return report, code


def config_logger(logfile: str):
    logger = logging.getLogger()
    for _ in list(logger.handlers):
        logger.removeHandler(_)
    logger.setLevel(logging.NOTSET)

    stderrHandler = logging.StreamHandler()
    fileHandler = logging.FileHandler(filename=logfile, encoding='UTF-8', mode='w')

    logger.addHandler(stderrHandler)
    logger.addHandler(fileHandler)

    formatter = logging.Formatter(
        fmt='%(asctime)s - %(levelname)s - %(message)s',
        style='%',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    def _config_handler(h: logging.Handler, name: str, level: int):
        h.set_name(name)
        h.setFormatter(formatter)
        h.setLevel(level)

    _config_handler(stderrHandler, 'stderr', logging.ERROR)
    _config_handler(fileHandler, 'file', logging.INFO)


def main():
    parser = argparse.ArgumentParser(
        allow_abbrev=False,
        add_help=True,
        description='A simple, fast, and reliable Coursera crawling & downloading tool',
        epilog=textwrap.dedent("""
            If the command succeeds, you shall see `Done :-)`.
            If errors occur, visit `https://github.com/FLZ101/dl_coursera`
            for the troubleshooting guide.
            """),
    )
    parser.add_argument(
        '--cookies',
        required=False,
        default=None,
        metavar='COOKIES_FILE',
        help='path of the cookies file (not needed with --media-export-only)',
    )
    parser.add_argument(
        '--outdir', default='.', help="the output directory. Default: `.'"
    )
    parser.add_argument(
        '--spec', action='store_true', help='indicate that @slug is of a specialization'
    )
    parser.add_argument(
        '--quiz',
        action='store_true',
        help='include quizzes',
    )
    parser.add_argument(
        '--sync-missing',
        action='store_true',
        help=(
            'refresh the resource inventory and download only missing files '
            '(implies --quiz and fetches authorized LTI lab notebooks; '
            'existing media is never re-downloaded)'
        ),
    )
    parser.add_argument(
        '--enrich-quiz-feedback',
        action='store_true',
        help=(
            'fetch official post-submission quiz feedback for an existing archive '
            'and write .quiz-feedback.json sidecars plus a cache report; '
            'course media, readings, subtitles and quiz HTML are never re-downloaded'
        ),
    )
    parser.add_argument(
        '--subtitles',
        metavar='LANGUAGES',
        default=None,
        type=_parse_subtitles,
        help=(
            'comma-separated subtitle language codes without spaces, e.g. `en,zh-CN\'. '
            'Typical codes: en, zh-CN, es, fr, de, pt-BR, ja, ko, ru, it, ar, hi. '
            'Default: download the only available language; otherwise English if available.'
        ),
    )
    parser.add_argument(
        '--download-reading-audio',
        action='store_true',
        help='download narration audio for reading supplements',
    )
    parser.add_argument(
        '--generate-audio-subtitles',
        action='store_true',
        help=(
            'generate external SRT/ASS subtitles by forced alignment '
            '(requires WhisperX; implies --download-reading-audio)'
        ),
    )
    parser.add_argument(
        '--generate-audio-mp4',
        action='store_true',
        help=(
            'package narration audio into a lightweight H.264 MP4 '
            '(requires FFmpeg; implies --download-reading-audio)'
        ),
    )
    parser.add_argument(
        '--alignment-device',
        choices=['auto', 'cpu', 'cuda'],
        default='auto',
        help='forced-alignment device. Default: auto (CUDA when available, otherwise CPU).',
    )
    parser.add_argument(
        '--alignment-language',
        default='en',
        help='forced-alignment language code. Default: en.',
    )
    parser.add_argument(
        '--alignment-model',
        default=None,
        help='optional WhisperX alignment model name. Default: auto for the language.',
    )
    media_cli.add_arguments(parser)
    parser.add_argument(
        '--verify-download',
        action='store_true',
        help=(
            'after downloading, audit every outline item and write '
            'completeness-report.json; exit non-zero when content is missing'
        ),
    )
    parser.add_argument(
        '--verify-only',
        action='store_true',
        help=(
            'audit an existing download without crawling or downloading; '
            'works offline and does not require --cookies'
        ),
    )
    parser.add_argument(
        '--completeness-report',
        metavar='PATH',
        default=None,
        help=(
            'path of the JSON completeness report. '
            'Default: <outdir>/<slug>/completeness-report.json. '
            'With --spec, PATH is a directory receiving one report per course'
        ),
    )
    parser.add_argument(
        '--version', action='version', version='%%(prog)s %s' % dl_coursera.app_version
    )
    parser.add_argument(
        'slug',
        nargs='?',
        help='slug of the specialization/course (optional with --media-export-only)',
    )

    args = vars(parser.parse_args())
    if args['media_export_only']:
        args['export_media_library'] = True
    else:
        if args['verify_only']:
            if args['export_media_library']:
                parser.error(
                    '--verify-only cannot be combined with media library export'
                )
            if not args['slug']:
                parser.error('slug is required with --verify-only')
        else:
            if not args['cookies']:
                parser.error(
                    '--cookies is required unless --media-export-only '
                    'or --verify-only is used'
                )
            if not args['slug']:
                parser.error('slug is required unless --media-export-only is used')
    args['download_reading_audio'] = any(
        args[key]
        for key in (
            'download_reading_audio',
            'generate_audio_subtitles',
            'generate_audio_mp4',
        )
    )

    if args['fetch_certificate']:
        from dl_coursera import certificate

        if not args['cookies']:
            parser.error('--cookies is required with --fetch-certificate')
        if not args['slug']:
            parser.error('slug is required with --fetch-certificate')
        logging.basicConfig(level=logging.INFO)
        outdir = args['outdir']
        slug = args['slug']
        certificate_dir = os.path.join(outdir, slug)
        payload = certificate.fetch_and_cache(
            slug, certificate_dir, cookies_file=args['cookies']
        )
        print(
            'Certificate metadata: %s (%d course(s)) -> %s'
            % (
                payload['title'],
                len(payload['courses']),
                certificate.cache_path(certificate_dir),
            )
        )
        sys.stderr.flush()
        sys.exit(0)

    if args['media_export_only']:
        logging.basicConfig(level=logging.INFO)
        code = media_cli.run(args)
        sys.stderr.flush()
        sys.exit(code)

    if args['verify_only']:
        logging.basicConfig(level=logging.INFO)
        outdir = args['outdir']
        slug = args['slug']
        course_dir = os.path.join(outdir, slug)
        if not os.path.isdir(course_dir):
            parser.error('course directory does not exist: %s' % course_dir)
        code = _audit_course_dirs(
            course_dir,
            is_spec=args['spec'],
            cookies_file=args['cookies'],
            report_path=args['completeness_report'],
        )
        sys.stderr.flush()
        sys.exit(code)

    if args['enrich_quiz_feedback']:
        from dl_coursera import quiz_feedback

        logging.basicConfig(level=logging.INFO)
        outdir = args['outdir']
        slug = args['slug']
        course_dir = os.path.join(outdir, slug)
        if not os.path.isdir(course_dir):
            parser.error('course directory does not exist: %s' % course_dir)
        if not args['cookies']:
            parser.error('--cookies is required with --enrich-quiz-feedback')
        try:
            report = quiz_feedback.enrich_archive(
                outdir, slug, cookies_file=args['cookies']
            )
        except Exception as exc:
            print(
                'Quiz feedback enrichment failed: %s: %s' % (type(exc).__name__, exc),
                file=sys.stderr,
                flush=True,
            )
            sys.exit(1)
        summary = report['summary']
        print(
            'Quiz feedback enrichment: %d quizzes, %d enriched, %d skipped verified, '
            '%d no submission, %d unavailable, %d missing HTML, %d errors -> %s'
            % (
                summary['quizzes_found'],
                summary['enriched'],
                summary['skipped_verified'],
                summary['no_submission'],
                summary['unavailable'],
                summary['missing_html'],
                summary['errors'],
                report['report_path'],
            ),
            file=sys.stderr,
            flush=True,
        )
        sys.exit(1 if summary['errors'] else 0)

    _announce_newer_version()

    outdir = args['outdir']
    slug = args['slug']
    if args.get('sync_missing'):
        # Quizzes can only be discovered when the crawler is told to include them.
        args['quiz'] = True
    os.makedirs(_dir_cache(outdir, slug), exist_ok=True)

    config_logger(_file_log(outdir, slug))
    _refresh_cache(outdir, slug, args)

    try:
        soc = crawl(
            args['cookies'],
            slug,
            outdir,
            args['spec'],
            args['quiz'],
            args['download_reading_audio'],
        )
    except Exception:
        # A failed refresh must not destroy the inventory of an existing course.
        _restore_prev_cache(outdir, slug)
        raise
    _clear_prev_cache(outdir, slug)

    if (
        args['export_media_library']
        and args['spec']
        and args['jellyfin_organization'] == 'certificate'
    ):
        from dl_coursera import certificate

        certificate_dir = os.path.join(outdir, slug)
        if certificate.load_cache(certificate_dir) is None:
            try:
                payload = certificate.fetch_and_cache(
                    slug, certificate_dir, cookies_file=args['cookies']
                )
                logging.info(
                    '[certificate] cached metadata for %s (%d course(s))',
                    payload['title'],
                    len(payload['courses']),
                )
            except Exception as exc:
                logging.warning(
                    '[certificate] cannot fetch certificate metadata: %s: %s',
                    type(exc).__name__,
                    exc,
                )

    dl_tasks, audio_manifest, gatherer = gather_dl_tasks(
        outdir,
        soc,
        args['subtitles'],
        args['download_reading_audio'],
        return_manifest=True,
        return_gatherer=True,
    )

    sync_report = None
    if args.get('sync_missing'):
        # URL-backed tasks (video/subtitle/audio/assets) and generated file
        # tasks (quiz and reading HTML) are both part of the resource inventory.
        url_candidates = len(dl_tasks)
        file_candidates = gatherer.file_task_count
        created_files = gatherer.created_file_count
        dl_tasks = _missing_dl_tasks(dl_tasks)
        missing_url = len(dl_tasks)
        sync_report = {
            'slug': slug,
            'mode': 'sync-missing',
            'url_candidates': url_candidates,
            'file_candidates': file_candidates,
            'created_files': created_files,
            'skipped_existing': (
                (url_candidates - missing_url) + (file_candidates - created_files)
            ),
            'missing': missing_url + created_files,
        }
        logging.info(
            '[resource-sync] %d URL task(s), %d generated file(s): '
            '%d already present, %d missing',
            url_candidates, file_candidates,
            sync_report['skipped_existing'], sync_report['missing'],
        )

    download_failures = download(dl_tasks)
    _report_download_failures(download_failures)

    lti_report = None
    if args.get('sync_missing'):
        try:
            lti_report = sync_lti_notebooks(
                cookies_file=args['cookies'],
                outdir=outdir,
                slug=slug,
                is_spec=args['spec'],
                soc=soc,
            )
            logging.info(
                '[resource-sync] LTI notebooks: %d downloaded, %d skipped, %d unavailable',
                lti_report['downloaded'],
                lti_report['skipped'],
                lti_report['unavailable'],
            )
        except Exception as exc:
            logging.warning('[resource-sync] LTI notebook sync failed: %s', exc)

    if sync_report is not None:
        sync_report['downloaded'] = sync_report['missing'] - len(download_failures)
        sync_report['failed'] = len(download_failures)
        if lti_report is not None:
            sync_report['lti_notebooks'] = lti_report
        report_path = _file_json_resource_sync(outdir, slug)
        with open(report_path, 'w', encoding='UTF-8') as ofs:
            json.dump(sync_report, ofs, indent=2)
        print(
            'Resource sync: %d missing, %d downloaded, %d skipped existing, %d failed -> %s'
            % (
                sync_report['missing'], sync_report['downloaded'],
                sync_report['skipped_existing'], sync_report['failed'], report_path,
            ),
            file=sys.stderr, flush=True,
        )

    _postprocess_reading_audio(
        audio_manifest,
        generate_subtitle_files=args['generate_audio_subtitles'],
        generate_mp4=args['generate_audio_mp4'],
        alignment_device=args['alignment_device'],
        alignment_language=args['alignment_language'],
        alignment_model=args['alignment_model'],
    )

    if args['export_media_library']:
        export_source = args['media_source'] or os.path.join(outdir, slug)
        code = media_cli.run(args, source_dir=export_source)
        if code:
            logging.warning('[media-export] media library export completed with errors')

    audit_code = 0
    if args['verify_download'] or args['completeness_report']:
        audit_code = _audit_course_dirs(
            os.path.join(outdir, slug),
            is_spec=args['spec'],
            cookies_file=args['cookies'],
            report_path=args['completeness_report'],
        )

    sys.stderr.flush()
    if download_failures:
        print(
            'Finished, but %d download task(s) failed. '
            'Re-run to retry the missing files; see %s.'
            % (len(download_failures), _file_log(outdir, slug)),
            file=sys.stderr,
            flush=True,
        )
        sys.exit(1)
    if audit_code:
        sys.exit(1)
    print('Done :-)')


if __name__ == '__main__':
    main()

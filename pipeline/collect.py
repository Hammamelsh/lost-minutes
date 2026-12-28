"""Bounded live collector for one shared Manchester feed. One writer, never overlapping.

    .venv/bin/python -m pipeline.collect --minutes 10
    .venv/bin/python -m pipeline.collect --minutes 10 --timetable-url 'https://…'

Phones never contact BODS. This process is the only consumer of the upstream feed; it
publishes a small state object that every device refreshes instead.

Requires BODS_API_KEY in the environment. The key is never logged, never written to the
warehouse and never placed in a published file: `redact_url` strips credential parameters
from anything recorded.
"""
from __future__ import annotations

import argparse
import fcntl
import gzip
import io
import hashlib
import json
import os
import queue
import re
import signal
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from .capture import fetch
from .core import SERVICE_AREA, Laps, parse_source, redact_url, timestamp
from .env import load_env
# The run kinds Operations can be asked to describe. A hosted service run and someone's bounded
# run on a laptop are different things, and the page says which it is looking at.
COLLECTOR_KINDS = {
    'bounded_development': 'bounded development collection',
    'hosted_service': 'hosted service collection',
}
from .freshness import POLL_DEFAULT, POLL_MINIMUM
from .live import publish_live
from .warehouse import (DEFAULT_DB, claim_source, close_abandoned_live_runs, connect, finish_run,
                        load_observations, record_cycle, record_raw_source, record_timetable,
                        start_run)

ROOT = Path(__file__).resolve().parents[1]
FEED_URL = 'https://data.bus-data.dft.gov.uk/api/v1/datafeed/'
MANCHESTER_BBOX = ','.join(str(v) for v in SERVICE_AREA)
LOCK_PATH = Path('data/warehouse/collector.lock')
LIVE_KIND = 'live_positions'
MAX_BACKOFF = 300
TIMETABLE_EVERY = 3600


def emit(record):
    """One JSON line per event, flushed immediately.

    print() block-buffers when stdout is a pipe, so a collector run in the background or
    piped to a log file would show nothing at all until it exited.
    """
    print(json.dumps(record) if isinstance(record, dict) else record, flush=True)


class CollectorBusy(RuntimeError):
    """Another collector already holds the writer lock."""


class CollectorStopped(BaseException):
    """A polite stop (SIGTERM, or SIGHUP from a closed terminal), turned into an exception so
    the run records how it ended. SIGKILL cannot be caught: the next collector closes such a
    run as abandoned instead."""

    def __init__(self, signal_name):
        super().__init__(signal_name)
        self.signal_name = signal_name


# SIGINT is in here for a reason that is not obvious. A shell starting a background job without job
# control sets SIGINT and SIGQUIT to SIG_IGN in the child, and an ignored disposition survives exec —
# so a collector started by `scripts/preview.sh` inherited an ignored SIGINT and cycled straight
# through the one that `preview.sh stop` sends, while the script reported that it had stopped
# (observed 19 September 2026: cycles 170 to 177 arrived after the signal). Installing a handler
# here replaces that inherited disposition, so the same stop is recorded the same way however the
# collector was started.
STOP_SIGNALS = ('SIGTERM', 'SIGHUP', 'SIGINT')


# The stop a signal asked for, kept as well as raised. DuckDB's executemany can finish its statement
# as if nothing had happened when the handler raises during it: on 27 September 2026 a deploy's SIGTERM
# landed in the batch insert of a cycle's positions, the stop vanished, and the collector went on
# collecting until systemd killed it 30 s later. Reproduced against a copy of the warehouse: in two sweeps
# of 19 stops landing in that load, 8 and 9 were lost. The loop acts on this record once the warehouse
# has handed control back (_check_stop), so no stop depends on DuckDB returning it.
_stop_requested = None


def _raise_stop(signum, _frame):
    global _stop_requested
    _stop_requested = signal.Signals(signum).name
    raise CollectorStopped(_stop_requested)


def _check_stop():
    """A stop that was asked for but did not arrive as an exception, raised where the collector can act
    on it."""
    if _stop_requested is not None:
        raise CollectorStopped(_stop_requested)


def _stop_behind(error):
    """The polite stop an error stands for, if it stands for one. A stop that arrives while DuckDB is
    running a query does not come back as itself: DuckDB interrupts the query and raises its own
    RuntimeError("Query interrupted"), with the stop as its cause. On 26 September 2026 a deploy's
    restart landed in the middle of a publication, and the collector recorded a failure and exited 1
    for what was a routine stop."""
    seen = set()
    while error is not None and id(error) not in seen:
        if isinstance(error, CollectorStopped):
            return error
        seen.add(id(error))
        error = error.__cause__ or error.__context__
    return None


def _install_stop_handlers():
    global _stop_requested
    _stop_requested = None
    previous = {}
    if threading.current_thread() is not threading.main_thread():
        return previous
    for name in STOP_SIGNALS:
        number = getattr(signal, name, None)
        if number is not None:
            previous[number] = signal.signal(number, _raise_stop)
    return previous


def _restore_handlers(previous):
    for number, handler in previous.items():
        signal.signal(number, handler)


class SingleWriter:
    """An advisory file lock. A second collector refuses to start rather than interleave."""

    def __init__(self, path=LOCK_PATH):
        self.path = Path(path)
        self.handle = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.path, 'w')
        try:
            fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            self.handle.close()
            self.handle = None
            raise CollectorBusy(
                f'Another collector holds {self.path}. Only one writer may run at a time.'
            ) from error
        self.handle.write(f'{os.getpid()} {datetime.now(timezone.utc).isoformat()}\n')
        self.handle.flush()
        return self

    def __exit__(self, *_):
        if self.handle:
            fcntl.flock(self.handle, fcntl.LOCK_UN)
            self.handle.close()
            self.handle = None
        return False


def store_payload(body, directory, kind):
    """Content-addressed, gzipped, outside Git. Identical payloads are stored once."""
    digest = hashlib.sha256(body).hexdigest()
    target = Path(directory) / kind / f'{digest}.bin.gz'
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        temp = target.with_suffix('.part')
        temp.write_bytes(gzip.compress(body, mtime=0))
        os.replace(temp, target)
    return digest, target


PATTERNS = (('effective_from', r'<(?:OperatingPeriod>\s*<)?StartDate>\s*([0-9]{4}-[0-9]{2}-[0-9]{2})'),
            ('effective_to', r'<EndDate>\s*([0-9]{4}-[0-9]{2}-[0-9]{2})'),
            ('modification_datetime', r'ModificationDateTime="([^"]{1,40})"'))
MAX_TIMETABLE_BYTES = 40_000_000
TIMETABLE_SCAN_BYTES = 600_000
TIMETABLE_SCAN_FILES = 60


def _declared_dates(text):
    found = {}
    for key, pattern in PATTERNS:
        match = re.search(pattern, text)
        if match:
            found[key] = match.group(1)
    return found


def timetable_dates(body):
    """Effective dates a TransXChange dataset declares, where it declares them.

    Reads inside a zipped dataset, because BODS publishes timetables as zips. Absent values
    stay absent: we never infer a validity period. Holding a timetable is not evidence that
    any journey in the position feed has been matched to it.
    """
    if body[:2] == b'PK':
        try:
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                members = [m for m in archive.infolist()
                           if not m.is_dir() and m.filename.lower().endswith('.xml')]
                scanned = sorted(members, key=lambda m: m.filename)[:TIMETABLE_SCAN_FILES]
                starts, ends, modified = [], [], None
                # The widest window the scanned services declare between them. Taking the
                # first file's dates would report one service's operating period as though
                # it were the whole dataset's validity, which is a different claim.
                for member in scanned:
                    with archive.open(member) as handle:
                        dates = _declared_dates(handle.read(TIMETABLE_SCAN_BYTES)
                                                .decode('utf-8', 'replace'))
                    if dates.get('effective_from'):
                        starts.append(dates['effective_from'])
                    if dates.get('effective_to'):
                        ends.append(dates['effective_to'])
                    modified = modified or dates.get('modification_datetime')
                return {'effective_from': min(starts) if starts else None,
                        'effective_to': max(ends) if ends else None,
                        'modification_datetime': modified,
                        'member_count': len(members),
                        'scanned_members': len(scanned)}
        except (zipfile.BadZipFile, OSError, ValueError):
            return {}
    return _declared_dates(body[:TIMETABLE_SCAN_BYTES].decode('utf-8', 'replace'))


def timetable_size(url, head_fn=None):
    """Ask how big a timetable is before pulling it.

    The national bulk archive is over 1.6 GB, so a blind download would be both rude and
    useless here. Returns None when the server does not say.
    """
    try:
        request = urllib.request.Request(url, method='HEAD', headers={
            'User-Agent': 'LostMinutes/0.2 (bounded public-data research)'})
        with (head_fn or urllib.request.urlopen)(request, timeout=30) as response:
            length = response.headers.get('Content-Length')
            return int(length) if length and length.isdigit() else None
    except Exception:
        return None


def collect_timetables(con, run_id, urls, directory, log=emit, fetch_fn=None, size_fn=None):
    """Preserve timetable versions with the dates they declare. No matching is attempted."""
    stored = []
    for url in urls:
        size = (size_fn or timetable_size)(url)
        if size is not None and size > MAX_TIMETABLE_BYTES:
            log({'timetable': 'skipped_too_large', 'bytes': size,
                 'limit': MAX_TIMETABLE_BYTES, 'url': redact_url(url)})
            continue
        try:
            body, status, _ = (fetch_fn or fetch)(url)
        except Exception as error:  # never log the URL body: it may carry a credential
            log({'timetable': 'failed', 'errorClass': type(error).__name__,
                 'url': redact_url(url)})
            continue
        # BODS publishes timetables as zips. Anything else is not a timetable, whatever the status
        # said: on 27 September 2026 it answered with its "Sorry, there is a problem with the
        # service" page under HTTP 200, the page was stored here as a snapshot, and the nightly
        # rebuild, which opens every snapshot, failed on it the next night. The bytes are kept,
        # content-addressed, beside the timetables rather than among them.
        if not zipfile.is_zipfile(io.BytesIO(body)):
            digest, _ = store_payload(body, directory, 'timetables-rejected')
            log({'timetable': 'rejected', 'reason': 'not a zip archive', 'status': status,
                 'bytes': len(body), 'sha256': digest[:12], 'url': redact_url(url)})
            continue
        digest, path = store_payload(body, directory, 'timetables')
        declared = timetable_dates(body)
        members = declared.pop('member_count', None)
        scanned = declared.pop('scanned_members', None)
        coverage = (f'declared window derived from {scanned} of {members} TransXChange files'
                    if members else None)
        label = [part for part in urlsplit(url).path.split('/') if part]
        record_timetable(con, run_id, content_sha256=digest, source_url=url,
                         stored_path=str(path), byte_size=len(body),
                         retrieved_at=datetime.now(timezone.utc),
                         dataset_label='/'.join(label[-3:]) or None, coverage=coverage,
                         **declared)
        stored.append(digest)
        log({'timetable': 'stored', 'sha256': digest[:12], 'bytes': len(body),
             'status': status, 'coverage': coverage, **declared})
    return stored


class TimetableDownloads:
    """The hourly timetable downloads, off the position loop.

    They ran inside it, before the first position of every run and once an hour after. With the timetable server slow on
    28 December 2026 (one download timed out, another answered with an error page), a restarted collector published
    nothing for about three minutes. The thread only downloads: every warehouse write stays on the collector's own thread.
    """

    def __init__(self, fetch_fn=None, size_fn=None):
        self.fetch_fn, self.size_fn = fetch_fn, size_fn
        self.done = queue.SimpleQueue()
        self.thread = None

    def start(self, urls):
        """Begin a round, unless the last one is still going."""
        if self.thread is not None and self.thread.is_alive():
            return False
        self.thread = threading.Thread(target=self._download, args=(tuple(urls),), daemon=True)
        self.thread.start()
        return True

    def _download(self, urls):
        for url in urls:
            size, answer = (self.size_fn or timetable_size)(url), None
            if size is None or size <= MAX_TIMETABLE_BYTES:
                try:
                    answer = (self.fetch_fn or fetch)(url)
                except Exception as error:  # noqa: BLE001 - handed to the collector, which logs it by type
                    answer = error
            self.done.put((url, size, answer))

    def record(self, con, run_id, directory, log=emit):
        """Store at most one finished download, so a position cycle never waits on more than one file's checks."""
        try:
            url, size, answer = self.done.get_nowait()
        except queue.Empty:
            return []

        def answered(_url):
            if isinstance(answer, Exception):
                raise answer
            return answer
        return collect_timetables(con, run_id, [url], directory, log, fetch_fn=answered, size_fn=lambda _url: size)


# The time the feed says it built its response (SIRI's ServiceDelivery ResponseTimestamp), which splits a report's
# age on arrival here into the part before the feed answered and the part between its answer and our receipt.
RESPONSE_TIMESTAMP = re.compile(rb'<(?:[A-Za-z0-9]+:)?ResponseTimestamp>\s*([^<\s]{10,40})\s*<')
# Ages on arrival are counted per whole second; anything older than this is counted together. A position older
# than the expiry (pipeline/freshness.py, 900 s) is never published, so it says nothing about what a phone sees.
AGE_CAP_SECONDS = 900


def response_timestamp_ms(body):
    """The feed's own ResponseTimestamp, in epoch milliseconds, or None where it does not say."""
    match = RESPONSE_TIMESTAMP.search(body[:8192]) if body[:2] != b'PK' else None
    try:
        return timestamp(match.group(1).decode('ascii')) if match else None
    except (ValueError, UnicodeDecodeError):
        return None


def arrival_ages(records, newest, received_ms):
    """How old each report this payload brings for the first time was when it reached us, in whole seconds,
    counted by second ({seconds: reports}); ages past AGE_CAP_SECONDS under one key, '>900'.

    A report is new when it is later than the latest one this run has had from that vehicle; `newest` keeps those
    and is updated. A run's first payload has nothing to compare with: everything in it would count as new, the
    hours-old positions the feed carries among them, so it updates `newest` and counts nothing (returns None)."""
    first = not newest
    ages = {}
    for record in records:
        key = (record['operator'], record['vehicle'])
        before = newest.get(key)
        if before is not None and record['time'] <= before:
            continue
        newest[key] = record['time']
        if first:
            continue
        age = (received_ms - record['time']) // 1000
        bucket = f'>{AGE_CAP_SECONDS}' if age > AGE_CAP_SECONDS else str(int(age))
        ages[bucket] = ages.get(bucket, 0) + 1
    return None if first else ages


def collect(minutes=10.0, interval=POLL_DEFAULT, bbox=MANCHESTER_BBOX, timetable_urls=(),
            root=ROOT, db_path=None, fetch_fn=fetch, clock=time.monotonic, sleep=time.sleep,
            log=emit, api_key=None, publish=True):
    """Poll the feed for a bounded window, recording every cycle and its outcome."""
    root = Path(root)
    key = api_key if api_key is not None else os.environ.get('BODS_API_KEY')
    if not key:
        raise SystemExit(
            'BODS_API_KEY is not set. Put it in the environment or in a local .env file '
            '(see README); never paste it into a command, a source file or a log.')
    if interval < POLL_MINIMUM:
        raise SystemExit(f'Interval must be at least {POLL_MINIMUM}s: operators publish '
                         'every 10-30s, so a faster poll only repeats a payload.')
    url = FEED_URL + '?' + urlencode({'api_key': key, 'boundingBox': bbox})
    live_dir = root / 'data/live-capture'

    con = connect(db_path or root / DEFAULT_DB)
    # We hold the exclusive lock, so any live run still marked running has already ended.
    for item in close_abandoned_live_runs(con):
        log({'abandonedRunClosed': item['runId'], 'lastCycleAt': item['lastCycleAt'],
             'cycles': item['cycles'], 'cause': 'not recorded'})
    # What kind of run this is, stated rather than guessed. It is shown in Operations, so a
    # collection running as a service on the server must not describe itself as development work.
    # The systemd unit sets LM_COLLECTOR_KIND; anything started by hand keeps the old default.
    kind = os.environ.get('LM_COLLECTOR_KIND', '').strip() or 'bounded_development'
    if kind not in COLLECTOR_KINDS:
        raise SystemExit(f'LM_COLLECTOR_KIND must be one of {", ".join(sorted(COLLECTOR_KINDS))}; '
                         f'got {kind!r}.')
    run_id = start_run(con, 'live_capture', is_historical=False,
                       note=f'{COLLECTOR_KINDS[kind]}, bbox {bbox}, interval {interval}s',
                       planned_minutes=minutes, collector_kind=kind)
    previous_handlers = _install_stop_handlers()
    deadline = clock() + minutes * 60
    cycle = failures = 0
    previous_digest = None
    last_timetable = None
    downloads = TimetableDownloads()
    newest = {}
    summary = {'cycles': 0, 'changed': 0, 'repeats': 0, 'failures': 0, 'loaded': 0}
    try:
        while clock() < deadline:
            started = clock()
            cycle += 1
            # Where this cycle's time goes, and how old the reports it brings already were (backlog 48), written
            # as one line after the publication: the collector's own log, nothing stored or published.
            laps = Laps()
            timing = {'cycle': cycle}
            requested_at = datetime.now(timezone.utc)
            if timetable_urls and (last_timetable is None or started - last_timetable >= TIMETABLE_EVERY):
                downloads.start(timetable_urls)
                last_timetable = started

            try:
                body, status, _ = fetch_fn(url)
            except urllib.error.HTTPError as error:
                failures += 1
                record_cycle(con, run_id, cycle, requested_at, 'http_error',
                             http_status=error.code, error_class='HTTPError',
                             error_detail=f'HTTP {error.code}')
                log({'cycle': cycle, 'outcome': 'http_error', 'status': error.code,
                     'failureStreak': failures})
                if error.code in (401, 403):
                    finish_run(con, run_id, 'failed', 'AuthorizationRejected',
                               f'HTTP {error.code} from the feed',
                               exit_reason='credentials_rejected')
                    raise SystemExit('BODS rejected the credentials; collection stopped.')
            except Exception as error:
                failures += 1
                record_cycle(con, run_id, cycle, requested_at, 'transport_error',
                             error_class=type(error).__name__, error_detail=type(error).__name__)
                log({'cycle': cycle, 'outcome': 'transport_error',
                     'errorClass': type(error).__name__, 'failureStreak': failures})
            else:
                failures = 0
                received_ms = round(time.time() * 1000)
                laps.lap('fetch')
                timing['requestedAtMs'] = round(requested_at.timestamp() * 1000)
                timing['receivedAtMs'] = received_ms
                timing['responseAtMs'] = response_timestamp_ms(body)
                digest, path = store_payload(body, live_dir, 'positions')
                laps.lap('store')
                changed = digest != previous_digest
                summary['cycles'] += 1
                if not changed:
                    # The upstream feed republished the same bytes. This is a successful
                    # request that contains no new information, and must never be allowed
                    # to make the data on screen look newer than it is.
                    summary['repeats'] += 1
                    record_cycle(con, run_id, cycle, requested_at, 'repeat_payload',
                                 http_status=status, source_sha256=digest,
                                 byte_size=len(body), payload_changed=False)
                    laps.lap('load')
                    log({'cycle': cycle, 'outcome': 'repeat_payload', 'sha256': digest[:12]})
                else:
                    try:
                        records, rejected, stats = parse_source(
                            body, digest, requested_at.isoformat(), SERVICE_AREA)
                        laps.lap('parse')
                    except Exception as error:
                        record_cycle(con, run_id, cycle, requested_at, 'malformed',
                                     http_status=status, source_sha256=digest,
                                     byte_size=len(body), payload_changed=True,
                                     error_class=type(error).__name__, error_detail=error)
                        log({'cycle': cycle, 'outcome': 'malformed',
                             'errorClass': type(error).__name__})
                    else:
                        claim_source(con, run_id, digest, path.name, False)
                        record_raw_source(con, run_id, sha256=digest, kind=LIVE_KIND,
                                          url=url, stored_path=path.relative_to(root),
                                          byte_size=len(body), captured_at=requested_at,
                                          retrieved_at=requested_at)
                        counts = load_observations(con, run_id, digest, records, rejected,
                                                   stats['activitiesTotal'],
                                                   stats['outsideArea'],
                                                   stats.get('quarantined', ()))
                        previous_digest = digest
                        summary['changed'] += 1
                        summary['loaded'] += counts['new']
                        record_cycle(con, run_id, cycle, requested_at, 'succeeded',
                                     http_status=status, source_sha256=digest,
                                     byte_size=len(body), payload_changed=True,
                                     observations_loaded=counts['new'])
                        laps.lap('load')
                        timing['arrivalAges'] = arrival_ages(records, newest, received_ms)
                        log({'cycle': cycle, 'outcome': 'succeeded', 'sha256': digest[:12],
                             'inArea': counts['inArea'], 'new': counts['new'],
                             'repeats': counts['repeats'], 'conflicts': counts['conflicts'],
                             'quarantined': counts['rejected']})
            summary['failures'] = failures
            # A stop the warehouse swallowed during this cycle is acted on here, with the cycle recorded
            # whole; and again after the publication, before the collector sleeps.
            _check_stop()
            if publish:
                published = publish_live(con, run_id, root=root)
                laps.lap('publish')
                timing.update(publication=published['timings'], publishedAtMs=published['publishedAtMs'],
                              stampToWrittenMs=published['stampToWrittenMs'])
            # After the publication, so a timetable never delays the positions it was downloaded beside.
            if downloads.record(con, run_id, live_dir, log):
                laps.lap('timetables')
            log({**timing, 'ms': laps.ms})
            _check_stop()
            # Bounded exponential backoff on consecutive failures, then back to normal.
            wait = min(interval * 2 ** min(failures, 4), MAX_BACKOFF)
            remaining = deadline - clock()
            if remaining <= 0:
                break
            sleep(max(0, min(remaining, wait - (clock() - started))))
        finish_run(con, run_id, 'succeeded', exit_reason='time_limit_reached')
        if publish:
            publish_live(con, run_id, root=root)
        return {'runId': run_id, **summary}
    except SystemExit:
        raise
    except KeyboardInterrupt:
        finish_run(con, run_id, 'interrupted', 'KeyboardInterrupt',
                   'Stopped by SIGINT: Ctrl-C, or pnpm dev:live stopping both sides.',
                   exit_reason='signal:SIGINT')
        raise
    except CollectorStopped as stop:
        finish_run(con, run_id, 'interrupted', 'CollectorStopped', f'Stopped by {stop.signal_name}.',
                   exit_reason=f'signal:{stop.signal_name}')
        raise
    except BaseException as error:
        stop = _stop_behind(error)
        if stop is not None:
            # The same stop as above, delivered through an interrupted query: recorded as the stop it
            # was. If the interrupted connection cannot record it, the next collector closes the run
            # as abandoned, which is what it would do after a kill.
            # DuckDB hands control back at once but lets the interrupted query run on, and the next
            # statement waited for it (60 s in the test's long query): it is cancelled first.
            try:
                con.interrupt()
                finish_run(con, run_id, 'interrupted', 'CollectorStopped',
                           f'Stopped by {stop.signal_name} during a warehouse query.',
                           exit_reason=f'signal:{stop.signal_name}')
            except Exception:  # noqa: BLE001
                pass
            raise stop from error
        finish_run(con, run_id, 'failed', type(error).__name__, str(error),
                   exit_reason=f'exception:{type(error).__name__}')
        raise
    finally:
        _restore_handlers(previous_handlers)
        con.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--minutes', type=float, default=10)
    parser.add_argument('--interval', type=float, default=POLL_DEFAULT,
                        help=f'seconds between requests (minimum {POLL_MINIMUM})')
    parser.add_argument('--bbox', default=MANCHESTER_BBOX, help='west,south,east,north')
    parser.add_argument('--timetable-url', action='append', default=[],
                        help='official timetable download URL; may be repeated')
    args = parser.parse_args(argv)
    # A local .env is read before anything else so the key never reaches the command line.
    load_env(ROOT / '.env')
    # BODS_TIMETABLE_URL may name one or several datasets, separated by commas or spaces.
    # Explicit --timetable-url arguments win.
    if not args.timetable_url:
        args.timetable_url = [u for u in re.split(r'[,\s]+',
                              os.environ.get('BODS_TIMETABLE_URL', '')) if u]
    if not 0 < args.minutes <= 1440:
        parser.error('Use a positive duration up to 1440 minutes')
    try:
        west, south, east, north = [float(v) for v in args.bbox.split(',')]
        assert -180 <= west < east <= 180 and -90 <= south < north <= 90
    except (ValueError, AssertionError):
        parser.error('bbox must be west,south,east,north')
    for url in args.timetable_url:
        parts = urlsplit(url)
        if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password:
            parser.error('Timetable URLs must be HTTPS without embedded credentials')
    try:
        with SingleWriter():
            result = collect(minutes=args.minutes, interval=args.interval, bbox=args.bbox,
                             timetable_urls=args.timetable_url)
    except CollectorBusy as error:
        print(json.dumps({'error': 'collector_busy', 'detail': str(error)}))
        return 2
    except (KeyboardInterrupt, CollectorStopped) as stop:
        # Already recorded on the run; say so once, without a traceback.
        name = getattr(stop, 'signal_name', 'SIGINT')
        print(json.dumps({'stopped': name, 'recorded': 'interrupted'}), flush=True)
        # A service manager asking us to stop, and us stopping cleanly with the run recorded and
        # the lock released, is a success: exit 0. Returning 130 for it put the unit into `failed`
        # after every nightly rebuild, which stopped a real failure standing out from a routine
        # stop. 130 is the shell's convention for Ctrl-C and is kept for exactly that.
        return 0 if name in ('SIGTERM', 'SIGHUP') else 130
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())

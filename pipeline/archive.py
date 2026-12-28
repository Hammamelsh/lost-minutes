"""Move old observations out of the live warehouse into verified Parquet files, one per day received.

    .venv/bin/python -m pipeline.archive run [--keep-days 16]

Why. The warehouse kept every observation for good, and its primary key is an index over all of them. By December 2026
that was 103 million rows and about 9 GB, most of it index: the collector, held to 1 GB, was running out of memory and
restarting some 25 times a day, and the disk filled (docs/BACKLOG.md, 54). A day is about 100 MB in the warehouse and
25 MB as Parquet, so the history is kept, and what the collector carries stays the same size.

Order of work for each day, so no failure can lose a row: write the file beside its final name; read it back and compare
its row count and an order-independent hash of every column with the rows still in the warehouse; rename it; and only then,
in one transaction, record it and delete the rows. A crash before that transaction leaves the day in the warehouse, and
the next run writes the file again.

What still counts the archived rows: warehouse_totals (the Operations figures) and the services seen running, which
choose the timetables to build. Read a file with DuckDB: SELECT * FROM 'data/archive/observations/*.parquet'.

A report the feed first sent more than `keep-days` ago and sends again is stored again as new, because the row it repeats
is in a file. The feed's old positions are about a day old, so this is not expected, and it is not detected.

Run while the collector is stopped (one writer). The nightly rebuild does, before its copy for the evaluation.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from .warehouse import DEFAULT_DB, connect

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_DIR = Path('data/archive/observations')
# The evaluation reads 14 whole days; two more so the day in progress and a late run never cut into them.
KEEP_DAYS = 16


class ArchiveMismatch(RuntimeError):
    """The file read back is not the rows it was written from. Nothing was deleted."""


def _free_name(directory, day):
    """The day's file, never one already recorded or present: a finished file is never written over."""
    path, n = directory / f'{day}.parquet', 2
    while path.exists():
        path, n = directory / f'{day}-{n}.parquet', n + 1
    return path


def archive_day(con, root, day, log=print):
    """One UTC day of receipt. Returns the rows moved."""
    start = datetime.combine(day, time(), timezone.utc)
    span = [start, start + timedelta(days=1)]
    held = 'FROM observation WHERE retrieved_at >= ? AND retrieved_at < ?'
    directory = Path(root) / ARCHIVE_DIR
    directory.mkdir(parents=True, exist_ok=True)
    # A file with no record is what a crash between the rename and the transaction leaves: its rows are still here.
    recorded = {name for (name,) in con.execute('SELECT file_name FROM observation_archive').fetchall()}
    for left in directory.glob(f'{day}*.parquet'):
        if left.name not in recorded:
            left.unlink()
    target = _free_name(directory, day)
    part = target.with_suffix('.part')
    quoted = str(part).replace("'", "''")
    con.execute(f"COPY (SELECT * {held}) TO '{quoted}' (FORMAT parquet, COMPRESSION zstd)", span)
    digest = 'SELECT count(*), sum(hash(o))::VARCHAR FROM'
    wanted = con.execute(f'{digest} (SELECT * {held}) o', span).fetchone()
    found = con.execute(f'{digest} read_parquet(?) o', [str(part)]).fetchone()
    if wanted != found:
        part.unlink()
        raise ArchiveMismatch(f'{day}: the warehouse holds {wanted}, the file {found}; nothing was deleted')
    part.replace(target)
    rows = int(wanted[0])
    con.execute('BEGIN')
    try:
        con.execute("""
            INSERT INTO observation_archive
            SELECT ?, ?, ?, (SELECT count(*) FROM v_publishable_observation WHERE retrieved_at >= ? AND retrieved_at < ?),
                   ?, now()""", [target.name, day, rows, *span, target.stat().st_size])
        con.execute("""
            INSERT INTO archived_service
            SELECT ?, o.operator, o.route, count(*) FROM v_publishable_observation o
            WHERE o.retrieved_at >= ? AND o.retrieved_at < ?
              AND o.source_sha256 IN (SELECT source_sha256 FROM raw_source WHERE source_kind = 'live_positions')
            GROUP BY 2, 3""", [target.name, *span])
        con.execute(f'DELETE {held}', span)
        con.execute('COMMIT')
    except Exception:
        con.execute('ROLLBACK')
        raise
    con.execute('CHECKPOINT')
    log(json.dumps({'archived': target.name, 'rows': rows, 'bytes': target.stat().st_size}))
    return rows


def run(con, root=ROOT, keep_days=KEEP_DAYS, today=None, log=print):
    """Every whole day received before `today` - `keep_days`, oldest first."""
    today = today or datetime.now(timezone.utc).date()
    cutoff = datetime.combine(today - timedelta(days=keep_days), time(), timezone.utc)
    days = [day for (day,) in con.execute(
        "SELECT DISTINCT CAST(timezone('UTC', retrieved_at) AS DATE) FROM observation WHERE retrieved_at < ? ORDER BY 1",
        [cutoff]).fetchall()]
    moved = sum(archive_day(con, root, day, log) for day in days)
    summary = {'archivedDays': len(days), 'archivedRows': moved,
               'keptFrom': cutoff.date().isoformat(),
               'heldRows': int(con.execute('SELECT count(*) FROM observation').fetchone()[0])}
    log(json.dumps(summary))
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['run'])
    parser.add_argument('--keep-days', type=int, default=KEEP_DAYS)
    args = parser.parse_args(argv)
    if args.keep_days < 1:
        parser.error('--keep-days must be at least 1')
    con = connect(ROOT / DEFAULT_DB)
    try:
        run(con, keep_days=args.keep_days)
    finally:
        con.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())

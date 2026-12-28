"""Old observations move to Parquet without a row or a count being lost (pipeline/archive.py, backlog 54)."""
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    import duckdb  # noqa: F401
    HAS_DUCKDB = True
except ImportError:
    HAS_DUCKDB = False

if HAS_DUCKDB:
    from pipeline import archive
    from pipeline.warehouse import connect, load_observations, record_raw_source, warehouse_totals

TODAY = date(2026, 12, 28)
QUIET = {'log': lambda *_: None}


@unittest.skipUnless(HAS_DUCKDB, 'DuckDB not installed; see requirements.txt')
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.con = connect(self.root / 'w.duckdb')
        for age in (40, 39, 17, 16, 1):
            when = datetime(2026, 12, 28, 9, tzinfo=timezone.utc) - timedelta(days=age)
            sha = f'source-{age}'
            record_raw_source(self.con, 'r', sha256=sha, kind='live_positions', url=None, stored_path=sha, byte_size=1,
                              captured_at=when, retrieved_at=when)
            self.con.execute("INSERT INTO source_processing (run_id, source_sha256, outcome) VALUES ('r', ?, 'pending')", [sha])
            load_observations(self.con, 'r', sha, [
                {'operator': 'BNML', 'vehicle': str(n), 'route': 'S1' if age == 40 else '15', 'direction': 'inbound',
                 'journeyRef': '1', 'time': int(when.timestamp() * 1000) + n, 'recordedAt': 'x', 'lat': 53.4, 'lon': -2.2,
                 'destination': None, 'origin': None, 'aimedDeparture': None, 'sourceHash': sha, 'sourceMember': None,
                 'retrievedAt': when.isoformat()} for n in range(3)], {}, 3, 0)

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def held(self):
        return self.con.execute('SELECT count(*) FROM observation').fetchone()[0]

    def test_old_days_move_and_every_total_stays_the_same(self):
        before = warehouse_totals(self.con)
        rows = self.con.execute('SELECT * FROM observation ORDER BY ALL').fetchall()
        summary = archive.run(self.con, self.root, today=TODAY, **QUIET)
        self.assertEqual((summary['archivedDays'], summary['archivedRows'], self.held()), (3, 9, 6))
        self.assertEqual(warehouse_totals(self.con), before)
        files = str(self.root / archive.ARCHIVE_DIR / '*.parquet')
        self.assertEqual(self.con.execute('SELECT * FROM observation UNION ALL SELECT * FROM read_parquet(?) ORDER BY ALL',
                                          [files]).fetchall(), rows)
        self.assertEqual(archive.run(self.con, self.root, today=TODAY, **QUIET)['archivedDays'], 0)

    def test_a_service_seen_only_in_the_archive_is_still_known(self):
        archive.run(self.con, self.root, today=TODAY, **QUIET)
        self.assertEqual(self.con.execute("SELECT sum(row_count) FROM archived_service WHERE route = 'S1'").fetchone()[0], 3)

    def test_a_file_that_does_not_read_back_the_same_deletes_nothing(self):
        real = self.con

        class Wrong:
            def execute(self, sql, *args):
                return real.execute('SELECT 1, \'1\'') if 'read_parquet' in sql else real.execute(sql, *args)
        with self.assertRaises(archive.ArchiveMismatch):
            archive.run(Wrong(), self.root, today=TODAY, **QUIET)
        self.assertEqual(self.held(), 15)
        self.assertEqual(list((self.root / archive.ARCHIVE_DIR).iterdir()), [])

    def test_a_crash_after_the_file_and_before_the_delete_is_done_again_once(self):
        real = self.con

        class Dies:
            def execute(self, sql, *args):
                if sql.startswith('DELETE'):
                    raise RuntimeError('killed')
                return real.execute(sql, *args)
        with self.assertRaises(RuntimeError):
            archive.run(Dies(), self.root, today=TODAY, **QUIET)
        self.assertEqual(self.held(), 15)
        archive.run(self.con, self.root, today=TODAY, **QUIET)
        files = sorted(p.name for p in (self.root / archive.ARCHIVE_DIR).iterdir())
        self.assertEqual(files, ['2026-11-18.parquet', '2026-11-19.parquet', '2026-12-11.parquet'])
        self.assertEqual(self.held(), 6)


if __name__ == '__main__':
    unittest.main()

"""What keeps the server's disk from filling again, and says so if it does (backlog 54, December 2026)."""
import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
try:
    import duckdb  # noqa: F401
    HAS_DUCKDB = True
except ImportError:
    HAS_DUCKDB = False

spec = importlib.util.spec_from_file_location('check_site', ROOT / 'scripts/check-site.py')
check_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_site)
NOW = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)


def ago(**kw):
    return (NOW - timedelta(**kw)).isoformat()


class RetentionTests(unittest.TestCase):
    def test_only_old_positions_are_deleted_never_a_timetable(self):
        unit = (ROOT / 'deploy/systemd/lost-minutes-retention.service').read_text()
        command = re.search(r'^ExecStart=(.+)$', unit, re.M)[1].replace('${LM_RETENTION_DAYS}', '14')
        with tempfile.TemporaryDirectory() as tmp:
            old = (datetime.now() - timedelta(days=40)).timestamp()
            for name in ('positions/old.bin.gz', 'positions/new.bin.gz', 'timetables/old.bin.gz',
                         'timetables-rejected/old.bin.gz'):
                path = Path(tmp) / 'live-capture' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'x')
                if 'old' in name:
                    os.utime(path, (old, old))
            subprocess.run(command.replace('/srv/lost-minutes/app/data', tmp).split(), check=True)
            left = sorted(str(p.relative_to(Path(tmp) / 'live-capture')) for p in Path(tmp).rglob('*.gz'))
        self.assertEqual(left, ['positions/new.bin.gz', 'timetables-rejected/old.bin.gz', 'timetables/old.bin.gz'])


class SnapshotTests(unittest.TestCase):
    def run_it(self, reserve):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('warehouse', 'evaluation'):
                (Path(tmp) / 'data' / name).mkdir(parents=True)
            (Path(tmp) / 'data/warehouse/lost-minutes.duckdb').write_bytes(b'new')
            target = Path(tmp) / 'data/evaluation/snapshot.duckdb'
            target.write_bytes(b'last night')
            run = subprocess.run(['bash', str(ROOT / 'deploy/snapshot-warehouse.sh')], capture_output=True, text=True,
                                 env={**os.environ, 'LM_ROOT': tmp, 'LM_RESERVE_MB': str(reserve)})
            return run.returncode, run.stdout, target.read_bytes() if target.exists() else None

    def test_copied_where_there_is_room(self):
        code, _, copy = self.run_it(0)
        self.assertEqual((code, copy), (0, b'new'))

    def test_skipped_and_the_old_copy_cleared_where_there_is_not(self):
        code, out, copy = self.run_it(10 ** 12)
        self.assertEqual((code, copy), (0, None))
        self.assertIn('snapshot skipped', out)


class HealthRecordTests(unittest.TestCase):
    def test_the_watchdog_publishes_how_full_the_disk_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / 'public/data'
            data.mkdir(parents=True)
            (data / 'live.json').write_text(json.dumps({
                'publishedAt': datetime.now(timezone.utc).isoformat(), 'state': 'live', 'vehicles': [{'ageSeconds': 5}]}))
            run = subprocess.run(['bash', str(ROOT / 'deploy/check-health.sh')], capture_output=True, text=True,
                                 env={**os.environ, 'LM_ROOT': tmp, 'LM_DISK_WARN_PERCENT': '0'})
            health = json.loads((data / 'health.json').read_text())
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('low disk:', run.stdout)
        self.assertIn('healthy:', run.stdout)
        self.assertGreater(health['diskFreeMB'], 0)


class SiteCheckTests(unittest.TestCase):
    def check(self, published=None, feed=None, disk=40, checked=None, rebuilt=None, days=60):
        return check_site.problems(
            {'publishedAt': published or ago(seconds=20), 'collection': {'lastSuccessAt': feed or ago(seconds=20)}},
            {'diskUsedPercent': disk, 'diskFreeMB': 9000, 'checkedAt': checked or ago(minutes=4)},
            {'jobs': [{'name': 'refresh', 'lastSuccess': {'at': rebuilt or ago(hours=9)}}]}, days, NOW)

    def test_a_well_site_says_nothing(self):
        self.assertEqual(self.check(), [])

    def test_december_would_have_been_said(self):
        found = ' '.join(self.check(published=ago(days=8), disk=100, checked=ago(days=8), rebuilt=ago(days=65)))
        for words in ('stopped updating 8 days ago', '100% full', 'last ran 8 days ago', 'last succeeded 65 days ago'):
            self.assertIn(words, found)

    def test_each_problem_alone(self):
        for case, words in (({'feed': ago(hours=5)}, 'national bus feed'), ({'disk': 75}, '75% full'),
                            ({'rebuilt': ago(hours=60)}, 'timetable rebuild'), ({'days': 5}, 'certificate')):
            found = self.check(**case)
            self.assertEqual(len(found), 1, found)
            self.assertIn(words, found[0])

    def test_unreadable_records_are_problems_not_crashes(self):
        self.assertEqual(len(check_site.problems(None, None, None, None, NOW)), 3)


@unittest.skipUnless(HAS_DUCKDB, 'DuckDB not installed; see requirements.txt')
class WarehouseTests(unittest.TestCase):
    def test_spilling_is_bounded_and_the_view_is_not_correlated(self):
        from pipeline.warehouse import connect
        with tempfile.TemporaryDirectory() as tmp:
            con = connect(Path(tmp) / 'w.duckdb')
            limit = con.execute("SELECT current_setting('max_temp_directory_size')").fetchone()[0]
            view = con.execute("SELECT sql FROM duckdb_views() WHERE view_name = 'v_publishable_observation'").fetchone()[0]
            con.close()
        self.assertEqual(limit, '2.7 GiB')
        self.assertIn('ANTI JOIN', view)


if __name__ == '__main__':
    unittest.main()

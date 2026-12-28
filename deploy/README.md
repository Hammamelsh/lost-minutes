# Deploying Lost Minutes

**In use since 20 September 2026** on one Hetzner CX23 (2 vCPUs, 4 GB, Ubuntu 26.04), serving
<https://lost-minutes.duckdns.org>. The steps below are how a new server is set up; the original costing is in
`docs/HOSTING.md` (historical), and buying or provisioning anything needs the owner's approval.

What runs on the server:

| Piece | How | File |
|---|---|---|
| The website | Caddy serves `out/` over HTTPS, with its own certificate from Let's Encrypt | `Caddyfile` |
| Published data | Caddy serves `/data/*` straight from `public/data`, where the pipeline writes | `Caddyfile` |
| Collection | the collector under systemd, a 24-hour run restarted automatically, stopped with SIGTERM (since 19 September 2026) so each run records why it ended | `systemd/lost-minutes-collector.service` |
| Timetable patterns and stop boards | rebuilt nightly at 03:40 London time (collection pauses for a few minutes: one writer) | `systemd/lost-minutes-refresh.*` |
| Arrival evaluation | nightly at 04:10 London time, on a copy of the warehouse; scores the frozen estimator and publishes nothing to passengers | `systemd/lost-minutes-arrival-eval.*` |
| Watchdog | every 5 minutes, a collector that has not published for 10 minutes is restarted | `systemd/lost-minutes-health.*`, `check-health.sh` |
| Raw-capture retention | nightly at 04:20, raw position responses older than 14 days are deleted; timetables are never touched (on since 28 December 2026) | `systemd/lost-minutes-retention.*` |
| Observation archive | in the nightly rebuild: days older than 16 move from the warehouse to verified Parquet files in `data/archive/observations/` | `pipeline/archive.py` |
| Alerts | every half hour from GitHub, not from this server: an issue assigned to the owner when the site has a problem, closed when it is well | `../.github/workflows/watch.yml`, `../scripts/check-site.py` |

## Steps

1. **Approve** the cost in `docs/HOSTING.md` and choose a domain (or a subdomain of one you own).
2. **Provision** (owner): one small Debian 12 or Ubuntu 24.04 server, an SSH key, a sudo user
   (called `deploy` below).
3. **DNS:** an A record (and AAAA if the server has IPv6) for the domain, pointing at the server.
   With Cloudflare, leave it "DNS only" at first so Caddy can obtain its certificate.
4. **Upload** from this machine: `deploy/publish.sh deploy@<server>`. It builds the site and copies
   the site, the pipeline and these files; never the key, the warehouse or raw captures.
5. **Install** on the server: `sudo bash /srv/lost-minutes/app/deploy/install.sh`. The first run
   stops and asks for the two configuration files:
   - `/etc/lost-minutes/collector.env`: the BODS key and the timetable dataset URLs (never commit
     it, never paste the key anywhere else);
   - `/etc/lost-minutes/caddy.env`: the domain.
   Then run the same command again: collection starts.
6. **Verify:**
   ```bash
   curl -sI https://<domain>/ | head -5                     # 200, HSTS, no Server header
   curl -s https://<domain>/data/live.json | head -c 300    # a live publication, seconds old
   systemctl status lost-minutes-collector
   systemctl list-timers 'lost-minutes-*'
   journalctl -u lost-minutes-collector -n 50
   ```
   and open the site on a phone.

## Going back, and getting data back

| | |
|---|---|
| `deploy/rollback.sh` (on the server) | puts the previous release back in one command. One release of history is kept; the collector's own published data is deliberately not rolled back |
| `deploy/backup.sh deploy@<host>` (from here) | pulls the raw captures and preserved timetable versions to this machine. **Manual** — nothing runs it but you |
| `.venv/bin/python -m pipeline.restore --captures <copy> --db <warehouse>` | reads those captures back into a warehouse. Verified 18 September 2026: 60 copied captures restored 25,232 observations into an empty database, with every file checked against the SHA-256 in its own name, and a second run adding nothing |

`docs/HOSTING.md` says plainly what the backup does and does not protect.

Updating: run `deploy/publish.sh` again. Site changes are live at once; for pipeline changes,
`sudo systemctl restart lost-minutes-collector`. Stopping collection:
`sudo systemctl stop lost-minutes-collector`.

## Checked here, and what only the server can show

`deploy/validate.sh` checks, on this machine: every script's shell syntax, the systemd units with
`systemd-analyze verify`, and the Caddyfile, validated by Caddy and then run over plain HTTP on
127.0.0.1 against this checkout, with curl checking the page, a shared-journey link, `/data`
from `public/data`, every cache header in `docs/HOSTING.md`, compression, the security headers and
that nothing outside the site is reachable.

Only the server can show: the certificate being issued and renewed, the collector running under
systemd with the real key, the nightly rebuild and the watchdog firing, and the site from a phone
on mobile data.

## When an alert arrives

The issue says which of these it is.

| It says | First look | Usual fix |
|---|---|---|
| Bus positions stopped updating | `ssh <server> journalctl -u lost-minutes-collector -n 50` | the log's last error; the watchdog has already been restarting it |
| The disk is 75% or more full | `ssh <server> sudo du -xh -d3 /srv \| sort -rh \| head` | is the 04:20 cleanup running (`systemctl list-timers`); the archive can be copied off and removed; or a larger disk |
| The timetable rebuild has not succeeded | `ssh <server> journalctl -u lost-minutes-refresh -n 50` | the failing step is the last one named |
| The national feed has not answered | nothing here is broken | wait; it closes itself |
| The certificate has not renewed | `ssh <server> journalctl -u caddy -n 50` | the domain must still point at this server |

`deploy/backup.sh <server>` copies the raw responses, the timetables and the archive to your machine. Run it now and then: the
server has no paid backups, and this is the only other copy.

GitHub pauses the schedule after 60 days without a commit and emails first; *Actions → watch → Enable* restarts it. To
send yourself a test alert: *Actions → watch → Run workflow → Send a test alert*.

## Notes

- The walking router is FOSSGIS's free service, for light use. A public site with many users
  should run its own OSRM foot router or switch walking directions off
  (`LM_WALKING_ROUTER=none` in `collector.env`).
- Keep the server patched (`sudo apt install unattended-upgrades`) and SSH key-only.
- The key lives only in `/etc/lost-minutes/collector.env` (root, group `lostminutes`, 0640).

## Memory: what is held, and where heavy work runs

The server has 4 GB and no swap, and `/tmp` is a RAM disk, so a file written there costs memory. On
26 September 2026 a replay run by hand over ssh, with its scratch copy in `/tmp`, filled the machine.
The kernel killed the collector twice before it killed the replay.

| What runs | Where | Its ceiling |
|---|---|---|
| The collector | `lost-minutes-collector.service` | MemoryHigh 1800M, MemoryMax 2400M; `OOMScoreAdjust=-500`, so a machine-wide shortage takes something else first |
| The nightly refresh | `lost-minutes-refresh.service` | MemoryMax 1500M; it runs while the collector is stopped |
| The arrival evaluation | `lost-minutes-arrival-eval.service` | MemoryMax 1500M; `OOMScoreAdjust=300`, the first to go |
| Health, retention, Caddy | their units | none; each uses a few megabytes |
| Anything run from a login, sudo included | that user's slice | MemoryMax 900M for each user, across all of that user's sessions (`systemd/user-.slice.d/`); a runaway is killed at it |
| A deliberate diagnostic job | `deploy/server-job.sh` | its own ceiling, 400M by default and 800M at most |

**Before 26 September**, a login session had no ceiling at all. That was the gap.

**A diagnostic job on the server** runs through the wrapper, from `/srv/lost-minutes/app`:

```bash
deploy/server-job.sh --name catalogue --memory 400M -- .venv/bin/python scripts/…
```

The wrapper gives the job:
- its own scope, so past its ceiling it is killed and nothing else is touched;
- the lowest CPU and I/O priority;
- `TMPDIR` on disk under `/var/tmp/lost-minutes-jobs`, and it refuses any `/tmp` or `/dev/shm` path in
  the command.

Afterwards it reports whether the ceiling was hit, and any machine-wide out-of-memory line since the
job began.

**Heavy work runs on a laptop, not here.** For replays and anything that copies the warehouse, copy
the captures down (a few megabytes an hour), export only the tables needed through the wrapper, and
run it locally. The noon replay of 26 September needed 2.2 MB of captures and 1.3 MB of catalogue.

**Lifting the ceiling, deliberately.** Recovery work that genuinely needs more (a restore, say) is run
with the collector stopped, after lifting your own slice's ceiling until the next reboot, and putting
it back afterwards:

```bash
sudo systemctl stop lost-minutes-collector
sudo systemctl set-property --runtime user-$(id -u).slice MemoryMax=infinity
# … the job …
sudo systemctl set-property --runtime user-$(id -u).slice MemoryMax=900M
sudo systemctl start lost-minutes-collector
```

`deploy/validate.sh` checks the drop-in with the units, and fails on any directive systemd would ignore:
a misspelt `MemoryMax` or `OOMScoreAdjust` would otherwise pass and leave the protection silently absent.

## Guarding one unit on another: a running one-shot is "activating"

`systemctl is-active` prints `activating`, never `active`, for a `Type=oneshot` service for the whole
of its `ExecStart`, and `is-active --quiet` exits 3 for it. A guard written as
`if systemctl is-active --quiet some-oneshot.service` is therefore false while the one-shot runs,
which is the one moment it was meant to be true. The watchdog had exactly this bug against the
nightly rebuild until 20 September 2026 (`deploy/check-health.sh`). Read the state and test it:

```bash
case "$(systemctl is-active some-oneshot.service 2>/dev/null || true)" in
  active|activating|deactivating|reloading) echo running ;;
esac
```


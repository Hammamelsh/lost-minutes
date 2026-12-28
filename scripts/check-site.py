#!/usr/bin/env python3
"""Is the public site well? Asked from outside the server, so a dead or full server is noticed too.

    python3 scripts/check-site.py [--base https://lost-minutes.duckdns.org]

Prints one line per problem and exits 1, or "well: ..." and exits 0. Run every half hour by .github/workflows/watch.yml,
which tells the owner through a GitHub issue. Reads only what the site already publishes; standard library only.

Why: the disk filled in December 2026 and the site served eight-day-old buses. The watchdog on the server saw it every
five minutes and could only write it to a log nobody was reading.
"""
import argparse
import json
import socket
import ssl
import sys
import time
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlsplit

PUBLISHED_MINUTES = 30      # the nightly rebuild pauses publishing for a few minutes; half an hour is a fault
FEED_HOURS = 2              # the national feed itself can pause; two hours without a good answer is worth knowing
HEALTH_MINUTES = 30         # the watchdog writes health.json every five minutes
DISK_PERCENT = 75           # months of room at December 2026's growth, so there is time to act
REBUILD_HOURS = 50          # two nights in a row missed
CERTIFICATE_DAYS = 10       # renewed about 30 days before it ends, so ten means renewal is failing


def hours_since(stamp, now):
    return (now - datetime.fromisoformat(stamp.replace('Z', '+00:00'))).total_seconds() / 3600


def said(hours):
    return f'{hours * 60:.0f} minutes' if hours < 2 else f'{hours:.0f} hours' if hours < 48 else f'{hours / 24:.0f} days'


def problems(live, health, jobs, certificate_days, now):
    """What is wrong, in plain words. A document that could not be read is None, which is itself a problem."""
    found = []
    try:
        age = hours_since(live['publishedAt'], now)
        if age * 60 > PUBLISHED_MINUTES:
            found.append(f'Bus positions stopped updating {said(age)} ago.')
        else:
            feed = hours_since(live['collection']['lastSuccessAt'], now)
            if feed > FEED_HOURS:
                found.append(f'The national bus feed has not answered properly for {said(feed)}.')
    except (TypeError, KeyError, ValueError, AttributeError):
        found.append('The live bus data could not be read.')
    try:
        if health['diskUsedPercent'] >= DISK_PERCENT:
            found.append(f"The server's disk is {health['diskUsedPercent']}% full"
                         f" ({health['diskFreeMB'] / 1000:.1f} GB free). At 100% the site stops updating.")
        age = hours_since(health['checkedAt'], now)
        if age * 60 > HEALTH_MINUTES:
            found.append(f"The server's own health check last ran {said(age)} ago.")
    except (TypeError, KeyError, ValueError, AttributeError):
        found.append("The server's health record could not be read.")
    try:
        rebuild = next(job for job in jobs['jobs'] if job['name'] == 'refresh')
        age = hours_since(rebuild['lastSuccess']['at'], now)
        if age > REBUILD_HOURS:
            found.append(f'The nightly timetable rebuild last succeeded {said(age)} ago.')
    except (TypeError, KeyError, ValueError, AttributeError, StopIteration):
        found.append('The nightly job record could not be read.')
    if certificate_days is not None and certificate_days < CERTIFICATE_DAYS:
        found.append(f'The HTTPS certificate ends in {certificate_days:.0f} days and has not renewed.')
    return found


def patiently(read, attempts=3, wait=15):
    """One dropped connection is not an outage: three tries before a thing counts as unreadable."""
    for attempt in range(attempts):
        try:
            return read()
        except (OSError, ValueError) as error:
            print(f'  attempt {attempt + 1}: {type(error).__name__}: {error}', file=sys.stderr)
            if attempt + 1 < attempts:
                time.sleep(wait)
    return None


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'LostMinutesWatch/1', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def certificate_days_left(host):
    with socket.create_connection((host, 443), timeout=20) as raw:
        with ssl.create_default_context().wrap_socket(raw, server_hostname=host) as secure:
            return (ssl.cert_time_to_seconds(secure.getpeercert()['notAfter']) - time.time()) / 86400


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base', default='https://lost-minutes.duckdns.org')
    base = parser.parse_args(argv).base.rstrip('/')
    if patiently(lambda: fetch(f'{base}/')) is None:
        print('- The site cannot be reached.')
        return 1
    read = {name: patiently(lambda name=name: json.loads(fetch(f'{base}/data/{name}.json')))
            for name in ('live', 'health', 'jobs')}
    parts = urlsplit(base)
    days = patiently(lambda: certificate_days_left(parts.hostname)) if parts.scheme == 'https' else None
    found = problems(read['live'], read['health'], read['jobs'], days, datetime.now(timezone.utc))
    if found:
        print('\n'.join(f'- {line}' for line in found))
        return 1
    print(f"well: {len(read['live'].get('vehicles') or [])} buses, disk {read['health']['diskUsedPercent']}% used")
    return 0


if __name__ == '__main__':
    sys.exit(main())

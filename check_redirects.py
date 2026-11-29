#!/usr/bin/env python3
"""
Shopify redirect checker: test every 301 redirect after a store migration.

Reads the same CSV that Shopify imports and exports ("Redirect from,Redirect to"),
opens every old URL on the live store and checks that it lands on the right
new page with a single 301, not on a 404, the home page or a redirect chain.

Python 3.8+, standard library only.
(c) 2026 PROOF OF DATA, MIT License. https://proofofdata.io
"""
import argparse
import csv
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse

UA = "shopify-redirect-checker/1.0 (+https://github.com/iiwhocaresii/shopify-redirect-checker)"
MAX_HOPS = 10


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def fetch(url, timeout):
    """One request without following redirects. Returns (status, location)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with _opener.open(req, timeout=timeout) as r:
            return r.status, None
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location")


def norm_path(url):
    p = urlparse(url).path or "/"
    if len(p) > 1:
        p = p.rstrip("/")
    return p.lower()


def check(row, site, timeout):
    src, expected = row
    url = urljoin(site, src)
    hops, statuses = [], []
    try:
        current = url
        for _ in range(MAX_HOPS):
            status, loc = fetch(current, timeout)
            statuses.append(status)
            if status in (301, 302, 303, 307, 308) and loc:
                current = urljoin(current, loc)
                hops.append(current)
                continue
            break
    except Exception as e:  # network error, timeout, bad URL
        return dict(src=src, expected=expected, first=statuses[0] if statuses else "", hops=len(hops),
                    final="", final_status="", verdict="FAIL", note="error: %s" % e)

    first = statuses[0]
    final = hops[-1] if hops else url
    final_status = statuses[-1]
    exp_path = norm_path(urljoin(site, expected))
    exp_host = urlparse(urljoin(site, expected)).netloc.lower()
    got_path = norm_path(final)
    got_host = urlparse(final).netloc.lower()
    right_target = got_path == exp_path and (got_host == exp_host or got_host.replace("www.", "") == exp_host.replace("www.", ""))

    verdict, note = "OK", ""
    if not hops:
        verdict = "FAIL"
        note = "no redirect: the old URL returns %s" % first
        if first == 200:
            note += " (a page still exists there, so Shopify won't redirect)"
    elif final_status != 200:
        verdict, note = "FAIL", "ends on %s" % final_status
    elif not right_target:
        verdict = "FAIL"
        note = "goes to the home page" if got_path == "/" else "wrong target"
    elif first in (302, 303, 307):
        verdict, note = "WARN", "temporary redirect (%s), use 301" % first
    elif len(hops) > 1:
        verdict, note = "WARN", "redirect chain with %d hops" % len(hops)
    return dict(src=src, expected=expected, first=first, hops=len(hops), final=final,
                final_status=final_status, verdict=verdict, note=note)


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.reader(f) if r and any(c.strip() for c in r)]
    if rows and rows[0][0].strip().lower() in ("redirect from", "from", "old url", "source"):
        rows = rows[1:]
    out = []
    for r in rows:
        if len(r) < 2:
            continue
        out.append((r[0].strip(), r[1].strip()))
    return out


def run(rows, site, workers=4, timeout=15, delay=0.0):
    def task(row):
        res = check(row, site, timeout)
        if delay:
            time.sleep(delay)
        return res
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(task, rows))


def main():
    ap = argparse.ArgumentParser(description="Test every redirect from a Shopify redirects CSV on the live store.")
    ap.add_argument("csv", help='CSV with "Redirect from,Redirect to" (Shopify format)')
    ap.add_argument("--site", required=True, help="Your live store, e.g. https://www.yourstore.com")
    ap.add_argument("--out", default="redirect-report.csv", help="Report file (default: redirect-report.csv)")
    ap.add_argument("--workers", type=int, default=4, help="Parallel requests (default: 4)")
    ap.add_argument("--timeout", type=float, default=15, help="Seconds per request (default: 15)")
    ap.add_argument("--delay", type=float, default=0.2, help="Pause after each request, seconds (default: 0.2)")
    a = ap.parse_args()

    site = a.site if "://" in a.site else "https://" + a.site
    rows = read_rows(a.csv)
    if not rows:
        sys.exit("No redirects found in %s" % a.csv)
    print("Checking %d redirects on %s ..." % (len(rows), site), flush=True)
    results = run(rows, site, a.workers, a.timeout, a.delay)

    with open(a.out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["verdict", "redirect from", "expected", "first status", "hops", "final url", "final status", "note"])
        for r in results:
            w.writerow([r["verdict"], r["src"], r["expected"], r["first"], r["hops"], r["final"], r["final_status"], r["note"]])

    counts = {k: sum(r["verdict"] == k for r in results) for k in ("OK", "WARN", "FAIL")}
    for r in results:
        if r["verdict"] != "OK":
            print("%-4s %s -> %s  (%s)" % (r["verdict"], r["src"], r["final"] or "-", r["note"]))
    print("\n%d OK, %d WARN, %d FAIL. Report: %s" % (counts["OK"], counts["WARN"], counts["FAIL"], a.out))
    sys.exit(1 if counts["FAIL"] else 0)


if __name__ == "__main__":
    main()

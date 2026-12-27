#!/usr/bin/env python3
"""Every open job on a Greenhouse board, from Greenhouse's own public job board API.

No API key, no browser, no dependencies. One request per board.

    python3 greenhouse_jobs.py stripe                                      # a board's token ...
    python3 greenhouse_jobs.py https://job-boards.greenhouse.io/anthropic  # ... or its address
    python3 greenhouse_jobs.py stripe figma gitlab --title engineer --location london
    python3 greenhouse_jobs.py andurilindustries --pay                     # pay ranges, where published
    python3 greenhouse_jobs.py --top 25 --title "data engineer"            # the largest boards in companies.csv
    python3 greenhouse_jobs.py stripe --new                                # only what was not there last time
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API = "https://boards-api.greenhouse.io/v1/boards/{}/jobs"
COLUMNS = ["company", "title", "location", "pay_min", "pay_max", "currency", "pay_for",
           "first_published", "updated_at", "job_id", "board", "url"]
HERE = os.path.dirname(os.path.abspath(__file__))


def token_of(text):
    """'stripe', 'boards.greenhouse.io/stripe', '...greenhouse.io/embed/job_board?for=stripe' -> 'stripe'."""
    m = re.search(r"[?&]for=([\w-]+)", text) or re.search(r"greenhouse\.io/(?:v1/boards/)?([\w-]+)", text)
    return (m.group(1) if m else text.strip().strip("/")).lower()


def read_board(token, pay=False):
    """All jobs of one board, or None when there is no such board."""
    req = urllib.request.Request(API.format(token) + ("?pay_transparency=true" if pay else ""),
                                 headers={"User-Agent": "greenhouse-jobs-scraper/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            answer = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    if len(answer["jobs"]) != answer["meta"]["total"]:
        print(f"{token}: {len(answer['jobs'])} of {answer['meta']['total']} jobs came back", file=sys.stderr)
    return answer["jobs"]


def row(job, token):
    ranges = job.get("pay_input_ranges") or []
    first = ranges[0] if ranges else {}
    return {"company": job.get("company_name") or token, "title": job["title"].strip(),
            "location": (job.get("location") or {}).get("name"),
            "pay_min": first["min_cents"] / 100 if first else None,
            "pay_max": first["max_cents"] / 100 if first else None,
            "currency": first.get("currency_type"), "pay_for": (first.get("title") or "").strip() or None,
            "first_published": job.get("first_published"), "updated_at": job.get("updated_at"),
            "job_id": job["id"], "board": token, "url": job["absolute_url"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("boards", nargs="*", help="board tokens or addresses")
    ap.add_argument("--top", type=int, help="also read the N largest boards of companies.csv")
    ap.add_argument("--title", action="append", help="keep titles containing this; repeat for more")
    ap.add_argument("--location", action="append", help="keep locations containing this; repeat for more")
    ap.add_argument("--pay", action="store_true", help="ask for the pay ranges too")
    ap.add_argument("--new", action="store_true", help="only jobs that were not there on the last --new run")
    ap.add_argument("--out", default="jobs.csv")
    a = ap.parse_args()

    tokens = [token_of(b) for b in a.boards]
    if a.top:
        with open(os.path.join(HERE, "companies.csv"), encoding="utf-8") as f:
            tokens += [r["board"] for r in csv.DictReader(f)][:a.top]
    if not tokens:
        ap.error("name a board, or use --top")

    memory = os.path.join(HERE, "seen.json")
    seen = json.load(open(memory)) if a.new and os.path.exists(memory) else {}
    has = lambda words, text: not words or any(w.lower() in (text or "").lower() for w in words)
    rows = []
    for n, token in enumerate(dict.fromkeys(tokens)):
        if n:
            time.sleep(0.5)                                 # one board every half second is plenty
        jobs = read_board(token, a.pay)
        if jobs is None:
            print(f"{token}: no such board. The token is in the address of the company's jobs page.", file=sys.stderr)
            continue
        old = set(seen.get(token, []))
        fresh = [j for j in jobs if j["id"] not in old]
        if a.new:
            if token not in seen:
                print(f"{token}: first time, {len(jobs)} jobs remembered")
                fresh = []
            seen[token] = [j["id"] for j in jobs]
        kept = [r for r in (row(j, token) for j in fresh) if has(a.title, r["title"]) and has(a.location, r["location"])]
        print(f"{token}: {len(jobs)} open, {len(kept)} kept")
        rows += kept
    if a.new:
        with open(memory, "w") as f:
            json.dump(seen, f)

    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} jobs written to {a.out}")


if __name__ == "__main__":
    main()

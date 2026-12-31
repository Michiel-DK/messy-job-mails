#!/usr/bin/env python3
"""Score a file of answers against data/keys.jsonl. Python 3.8+, standard library only.

    python3 grade.py answers/claude-haiku-5-5.jsonl
    python3 grade.py my-answers.jsonl --by language
    python3 grade.py my-answers.jsonl --by group --language en
    python3 grade.py my-answers.jsonl --items items.jsonl     # the verdict of every mail

One JSON object per line and one line per mail:

    {"id": "...", "outcome": "person"}
    {"id": "...", "outcome": "row", "jobs": [{"customer": "...", "day": "yyyy-mm-dd", "references": ["..."], "log_row": 61}]}

log_row is null for a job that is not in the order log yet. A missing, unknown or repeated id is an error, never a silent zero.
"""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ("customer", "day", "references", "log_row")
VERDICTS = ("right row", "right hand-off", "wrong row", "hand-off not needed")


def read(path):
    rows = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                key = row["id"]
            except (ValueError, KeyError, TypeError):
                sys.exit(f"{path}:{n}: not a JSON object with an id")
            if key in rows:
                sys.exit(f"{path}:{n}: {key} is there twice")
            rows[key] = row
    return rows


def check(answer):
    """What is wrong with the shape of one answer, or None."""
    if answer.get("outcome") == "person":
        return None
    if answer.get("outcome") != "row":
        return 'outcome is "row" or "person"'
    jobs = answer.get("jobs")
    if not isinstance(jobs, list) or not jobs:
        return "a row needs a list of jobs, at least one"
    for job in jobs:
        if not isinstance(job, dict) or any(f not in job for f in FIELDS):
            return "every job needs " + ", ".join(FIELDS)
        if not isinstance(job["references"], list):
            return "references is a list"
        if job["log_row"] is not None and type(job["log_row"]) is not int:
            return "log_row is a whole number or null"
    return None


def fields(jobs):
    return [[job[f] for f in FIELDS] for job in jobs]


def verdict(key, answer):
    if answer["outcome"] == "person":
        return "right hand-off" if key["expect"] == "person" else "hand-off not needed"
    if key["expect"] == "row" and fields(answer["jobs"]) == fields(key["jobs"]):
        return "right row"
    return "wrong row"


def faults(key, answer):
    """Where a wrong row differs from its key. One row can have more than one fault."""
    if key["expect"] == "person":
        return ["a row where a person was needed"]
    if len(key["jobs"]) != len(answer["jobs"]):
        return ["number of jobs"]
    return [f for f in FIELDS if any(k[f] != a[f] for k, a in zip(key["jobs"], answer["jobs"]))]


def wilson(k, n, z=1.959964):
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def share(k, n):
    low, high = wilson(k, n)
    return f"{k} of {n}, {100 * k / n:.1f}% ({100 * low:.1f} to {100 * high:.1f})"


def line(name, verdicts):
    c, n = Counter(verdicts), len(verdicts)
    right, hand = c["right row"] + c["right hand-off"], c["right hand-off"] + c["hand-off not needed"]
    return f"| {name} | {share(right, n)} | {share(c['wrong row'], n)} | {share(hand, n)} | {share(c['hand-off not needed'], n)} |"


def main():
    p = argparse.ArgumentParser(description="Score a file of answers against data/keys.jsonl.")
    p.add_argument("answers")
    p.add_argument("--by", choices=["language", "group"], help="one more line per language or per group")
    p.add_argument("--language", choices=["en", "nl", "fr"], help="score the mails of one language only")
    p.add_argument("--items", help="write the verdict of every mail to this file")
    a = p.parse_args()

    keys, answers = read(HERE / "data" / "keys.jsonl"), read(a.answers)
    unknown = [i for i in answers if i not in keys]
    if unknown:
        sys.exit(f"{len(unknown)} ids are not in the set, the first is {unknown[0]}")
    if a.language:
        keys = {i: k for i, k in keys.items() if k["language"] == a.language}
    missing = [i for i in keys if i not in answers]
    if missing:
        sys.exit(f"{len(missing)} mails have no answer, the first is {missing[0]}")
    for i in keys:
        why = check(answers[i])
        if why:
            sys.exit(f"{i}: {why}")

    got = {i: verdict(k, answers[i]) for i, k in keys.items()}
    print("| mails | right outcome | wrong row | to a person | of which not needed |")
    print("|---|---|---|---|---|")
    print(line("all" if not a.language else a.language, list(got.values())))
    if a.by:
        for v in sorted({k[a.by] for k in keys.values()}):
            print(line(v, [got[i] for i, k in keys.items() if k[a.by] == v]))
    wrong = Counter(f for i, k in keys.items() if got[i] == "wrong row" for f in faults(k, answers[i]))
    if wrong:
        print("\nWhere the wrong rows differ from the key: " + ", ".join(f"{f} {n}" for f, n in wrong.most_common()) + ".")
    if a.items:
        with open(a.items, "w", encoding="utf-8") as f:
            for i, v in got.items():
                f.write(json.dumps({"id": i, "verdict": v}) + "\n")


if __name__ == "__main__":
    main()

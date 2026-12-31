"""python3 test_grade.py: the published score, the two edges, and the answers the grader has to refuse."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEYS = [json.loads(l) for l in (HERE / "data/keys.jsonl").read_text(encoding="utf-8").splitlines()]
PERSON = [{"id": k["id"], "outcome": "person"} for k in KEYS]
PERFECT = [p if k["expect"] == "person" else {"id": k["id"], "outcome": "row", "jobs": k["jobs"]} for k, p in zip(KEYS, PERSON)]


def grade(answers, *args):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "a.jsonl"
        path.write_text("".join(json.dumps(a) + "\n" for a in answers), encoding="utf-8")
        return subprocess.run([sys.executable, str(HERE / "grade.py"), str(path), *args], capture_output=True, text=True)


def counts(result):
    return [int(cell.split(" of ")[0]) for cell in result.stdout.splitlines()[2].split("|")[2:6]]


class Grade(unittest.TestCase):
    def test_published_score(self):
        rows = [json.loads(l) for l in (HERE / "answers/claude-haiku-5-5.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(counts(grade(rows)), [746, 49, 461, 205])
        self.assertEqual(counts(grade(rows, "--language", "en")), [233, 11, 145, 71])

    def test_edges(self):
        self.assertEqual(counts(grade(PERFECT)), [1000, 0, 256, 0])
        self.assertEqual(counts(grade(PERSON)), [256, 0, 1000, 744])

    def test_one_changed_field_is_a_wrong_row(self):
        at = next(i for i, k in enumerate(KEYS) if k["expect"] == "row" and k["jobs"][0]["references"])
        for field, value in [("customer", "Nobody"), ("day", "2030-01-01"), ("references", []), ("log_row", 9999)]:
            jobs = [dict(KEYS[at]["jobs"][0], **{field: value}), *KEYS[at]["jobs"][1:]]
            changed = PERFECT[:at] + [dict(PERFECT[at], jobs=jobs)] + PERFECT[at + 1:]
            self.assertEqual(counts(grade(changed)), [999, 1, 256, 0], field)

    def test_refused(self):
        for bad in (PERFECT[1:], PERFECT + PERFECT[:1], PERFECT + [{"id": "x", "outcome": "person"}],
                    [{"id": KEYS[0]["id"], "outcome": "row"}] + PERFECT[1:]):
            r = grade(bad)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(r.stdout, "")


if __name__ == "__main__":
    unittest.main()

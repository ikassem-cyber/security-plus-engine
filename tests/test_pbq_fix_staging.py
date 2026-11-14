"""FL-11a staging checks (2026-11-12): every staged PBQ revision in docs/completion/pbq-fixes/staged/ is a safe,
traceable replacement for its live PBQ. Nothing here writes live content.

For each staged file:
1. its pbq_id is live, and the staged record passes the same new-PBQ gate tools/replace_pbq.py runs
   (new_pbqs.check([item], {pid: subskills}, existing=other live PBQs));
2. the reference solution scores full marks (partial and strict); every probe meets its expectation on the staged
   record and does NOT meet it on the live record (so the fix really changes grading). Files whose fix changes no
   grading carry no probes and must say why in "probes_note";
3. a recursive diff between the live and the staged record touches only the paths listed in "changes", and every
   listed change is a real difference whose "before" equals the live value;
4. concept_ids, objective_ids and acronym_ids are unchanged (the CON findings are an owner decision).

Run from a temp cwd: python3 -m unittest discover -s <repo>/tests -t <repo> -p test_pbq_fix_staging.py
"""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
STAGED = ROOT / "docs" / "completion" / "pbq-fixes" / "staged"
sys.path.insert(0, str(ROOT / "tools"))

from security_plus_engine import pbq  # noqa: E402

# ADVP/ADVP1/ADVP2 (content reviews), ADVPF (re-review), ADVPF2/ADVPF3 (round-2/3 re-reviews, advisory-pbqfix2-20261112
# and advisory-pbqfix3-20261113)
FINDING = re.compile(r"ADVP(?:[12F]|F[23])?-\d{2}$")
EXPECTS = {"zero", "incorrect", "correct"}


APPLIED_TOTAL = 42  # FL-11a: every PBQ revised for the 42 Codex findings (rounds 1-4), all applied by 2026-11-13


def _staged_files():
    return sorted(STAGED.glob("PBQ-*.json")) if STAGED.is_dir() else []


def _keyed(lst):
    """List of objects that all carry a unique task_id or id: compare by that id."""
    if not lst or not all(isinstance(x, dict) and ("task_id" in x or "id" in x) for x in lst):
        return None
    keys = [x.get("task_id", x.get("id")) for x in lst]
    return keys if len(set(keys)) == len(keys) else None


def diff_paths(a, b, path=""):
    """Paths where a and b differ, in the staging convention: .key for objects, [id] for lists of id'd objects (a
    changed id order reports the whole list), [n] for same-length positional lists, else the whole list."""
    if a == b:
        return []
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in list(a) + [k for k in b if k not in a]:
            out += diff_paths(a.get(k, _MISSING), b.get(k, _MISSING), f"{path}.{k}" if path else k)
        return out
    if isinstance(a, list) and isinstance(b, list):
        ka, kb = _keyed(a), _keyed(b)
        if ka is not None and kb is not None:
            reordered = [k for k in ka if k in kb] != [k for k in kb if k in ka]
            added = [k for k in kb if k not in ka]
            inserted = bool(added) and kb[len(kb) - len(added):] != added  # new ids not simply appended
            if reordered or inserted:
                return [path]
            ma, mb = dict(zip(ka, a)), dict(zip(kb, b))
            out = []
            for k in ka + [k for k in kb if k not in ka]:
                out += diff_paths(ma.get(k, _MISSING), mb.get(k, _MISSING), f"{path}[{k}]")
            return out
        if len(a) == len(b):
            out = []
            for i, (x, y) in enumerate(zip(a, b)):
                out += diff_paths(x, y, f"{path}[{i}]")
            return out
    return [path]


class _Missing:
    def __eq__(self, other):
        return isinstance(other, _Missing)

    def __repr__(self):
        return "<absent>"


_MISSING = _Missing()


def _covered(path, prefixes):
    return any(path == p or path.startswith(p + ".") or path.startswith(p + "[") for p in prefixes)


def get_path(rec, path):
    obj = rec
    for seg in re.findall(r"[^.\[\]]+|\[[^\]]+\]", path):
        if seg.startswith("["):
            k = seg[1:-1]
            if isinstance(obj, list):
                if k.isdigit():
                    obj = obj[int(k)]
                    continue
                match = [x for x in obj if isinstance(x, dict) and x.get("task_id", x.get("id")) == k]
                if not match:
                    return None
                obj = match[0]
            else:
                if k not in obj:
                    return None
                obj = obj[k]
        else:
            if not isinstance(obj, dict) or seg not in obj:
                return None
            obj = obj[seg]
    return obj


def meets(item, probe):
    res = pbq.grade(item, {probe["task"]: probe["response"]},
                    partial_credit=probe.get("partial", True))["tasks"][probe["task"]]
    exp = probe["expect"]
    if exp == "zero":
        return res["score"] == 0
    if exp == "incorrect":
        return res["status"] == "incorrect"
    if exp == "correct":
        return res["score"] == res["max"] and res["status"] == "correct"
    return res["score"] / res["max"] <= exp["max_fraction"] + 1e-9


class DiffHelperTests(unittest.TestCase):
    def test_diff_paths_convention(self):
        a = {"tasks": [{"task_id": "T1", "explanations": {"X": "a"}, "solution": ["p", "q"]}], "constraints": ["c"]}
        b = {"tasks": [{"task_id": "T1", "explanations": {"X": "b"}, "solution": ["q", "p"], "must_precede": [["q", "p"]]}],
             "constraints": ["c", "d"]}
        self.assertEqual(sorted(diff_paths(a, b)), ["constraints", "tasks[T1].explanations.X",
                                                   "tasks[T1].must_precede", "tasks[T1].solution[0]",
                                                   "tasks[T1].solution[1]"])
        self.assertTrue(_covered("tasks[T1].solution[0]", ["tasks[T1].solution"]))
        self.assertFalse(_covered("tasks[T1].solutionX", ["tasks[T1].solution"]))


class StagedPbqTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import new_pbqs  # tools/new_pbqs.py (the gate replace_pbq.py uses)
        cls.new_pbqs = new_pbqs
        cls.live = {p["pbq_id"]: p for p in pbq.load_pbqs()}
        cls.files = _staged_files()

    def test_staged_files_exist(self):
        """Guards against the per-file checks below passing vacuously. An empty staged/ is legitimate only once the
        remediation is complete (2026-11-13: all 42 revised PBQs applied; AppliedRevisionTests checks each one)."""
        applied = sorted((STAGED / "applied").glob("PBQ-*.json"))
        self.assertTrue(self.files or len(applied) == APPLIED_TOTAL,
                        f"no staged PBQ revisions found and only {len(applied)}/{APPLIED_TOTAL} applied")

    def each(self):
        """(path, doc) pairs; each test wraps its own body in self.subTest(file=...)."""
        return [(path, json.loads(path.read_text(encoding="utf-8"))) for path in self.files]

    def test_format_and_traceability(self):
        for path, doc in self.each():
            with self.subTest(file=path.name):
                item = doc["pbq"]
                self.assertEqual(path.stem, item["pbq_id"])
                self.assertIn(item["pbq_id"], self.live)
                self.assertIs(doc["invalidates_prior_evidence"], True)
                self.assertTrue(isinstance(doc["reason"], str) and doc["reason"].strip())
                self.assertTrue(doc["findings"] and all(FINDING.match(f) for f in doc["findings"]))
                self.assertTrue(doc["changes"])
                for ch in doc["changes"]:
                    self.assertEqual(set(ch) >= {"path", "before", "after", "finding", "source"}, True, ch)
                    self.assertIn(ch["finding"], doc["findings"])
                    self.assertTrue(ch["source"].strip())
                covered = {c["finding"] for c in doc["changes"]} | {d["finding"] for d in doc.get("decisions", ())}
                if "subitems" in doc:
                    covered.add(doc["subitems_finding"])
                    self.assertTrue(doc.get("subitems_source", "").strip())
                for d in doc.get("decisions", ()):
                    self.assertTrue(d["decision"].strip() and d["why"].strip(), d)
                self.assertEqual(set(doc["findings"]), covered)
                self.assertEqual(item["content_review"], self.live[item["pbq_id"]]["content_review"])
                if not doc["probes"]:
                    self.assertTrue(doc.get("probes_note", "").strip(), "a file without probes must say why")

    def test_passes_replace_gate(self):
        for path, doc in self.each():
            with self.subTest(file=path.name):
                item = doc["pbq"]
                pid = item["pbq_id"]
                others = [p for p in self.live.values() if p["pbq_id"] != pid]
                result = self.new_pbqs.check([item], {pid: doc["subskills"]}, existing=others)
                self.assertTrue(result["passed"], result["problems"])

    def test_reference_full_marks_and_probes(self):
        for path, doc in self.each():
            with self.subTest(file=path.name):
                item = doc["pbq"]
                ref = self.new_pbqs.reference_response(item)
                for partial in (True, False):
                    r = pbq.grade(item, ref, partial_credit=partial)
                    self.assertEqual((r["score"], r["complete"]), (r["max"], True))
                live = self.live[item["pbq_id"]]
                for probe in doc["probes"]:
                    self.assertTrue(probe["expect"] in EXPECTS if isinstance(probe["expect"], str)
                                        else set(probe["expect"]) == {"max_fraction"}, probe)
                    self.assertTrue(probe.get("why"))
                    self.assertTrue(meets(item, probe), f"staged record does not meet probe {probe}")
                    if probe.get("live_comparable", True) is False:  # the task's item set changed (e.g. 0048 T1)
                        continue
                    self.assertFalse(meets(live, probe), f"live record already meets probe {probe}: no grading change")
                if doc["probes"]:
                    self.assertTrue(any(p.get("live_comparable", True) for p in doc["probes"]),
                                    "at least one probe must show the change against the live record")

    def test_diff_touches_only_listed_paths(self):
        for path, doc in self.each():
            with self.subTest(file=path.name):
                item = doc["pbq"]
                live = self.live[item["pbq_id"]]
                listed = [c["path"] for c in doc["changes"]]
                actual = diff_paths(live, item)
                self.assertTrue(actual, "staged record is identical to live")
                stray = [p for p in actual if not _covered(p, listed)]
                self.assertEqual(stray, [], "differences not declared in 'changes'")
                for ch in doc["changes"]:
                    self.assertTrue(any(_covered(p, [ch["path"]]) for p in actual), f"{ch['path']} is not a real change")
                    self.assertEqual(ch["before"], get_path(live, ch["path"]), f"{ch['path']}: 'before' is not the live value")
                    self.assertEqual(ch["after"], get_path(item, ch["path"]), f"{ch['path']}: 'after' is not the staged value")

    def test_mapping_ids_unchanged(self):
        for path, doc in self.each():
            with self.subTest(file=path.name):
                item = doc["pbq"]
                live = self.live[item["pbq_id"]]
                for key in ("concept_ids", "objective_ids", "acronym_ids", "pbq_id", "difficulty"):
                    self.assertEqual(item.get(key), live.get(key), key)

    def test_subskills_match_live_mapping(self):
        sub = json.loads((ROOT / "src" / "security_plus_engine" / "data" / "pbq_subskills.json")
                         .read_text(encoding="utf-8"))["tasks"]
        for path, doc in self.each():
            with self.subTest(file=path.name):
                self.assertEqual(doc["subskills"], sub[doc["pbq"]["pbq_id"]], "no task changed its concepts")

    def test_subitem_mapping(self):
        """ADVPF-02: every new scored subitem is mapped in the staged 'subitems' entry, existing mappings are kept,
        and data/pbq_subitems.json with the staged entries and records installed validates."""
        from security_plus_engine import mastery
        installed = json.loads((ROOT / "src" / "security_plus_engine" / "data" / "pbq_subitems.json")
                               .read_text(encoding="utf-8"))
        records = dict(self.live)
        items = dict(installed["items"])
        for path, doc in self.each():
            pid = doc["pbq"]["pbq_id"]
            records[pid] = doc["pbq"]
            live_tasks = {t["task_id"]: mastery._subitem_ids(t) for t in self.live[pid]["tasks"]}
            with self.subTest(file=path.name):
                for task in doc["pbq"]["tasks"]:
                    new = mastery._subitem_ids(task) - live_tasks.get(task["task_id"], set())
                    if new:
                        self.assertIn("subitems", doc, f"{task['task_id']} adds scored subitems {sorted(new)[:5]}")
                        mapped = doc["subitems"].get(task["task_id"], {})
                        self.assertEqual(sorted(s for s in new if not mapped.get(s, {}).get("concepts")), [],
                                         "new scored subitems must be mapped")
                if "subitems" in doc:
                    old = installed["items"].get(pid, {})
                    for tid, subs in old.items():
                        for sid, row in subs.items():
                            self.assertEqual(doc["subitems"][tid][sid], row, f"existing mapping {tid}/{sid} changed")
                    items[pid] = doc["subitems"]
        concepts = set(self.new_pbqs.concept_objectives())
        self.assertEqual(mastery.validate_subitem_map({"items": items}, list(records.values()), concepts), [])

    def test_order_prerequisites_disclosed(self):
        for path, doc in self.each():
            with self.subTest(file=path.name):
                for task in doc["pbq"]["tasks"]:
                    if "must_precede" in task:
                        self.assertIn("scores 0", task["prerequisite_rule"])
                        self.assertNotIn("must_precede", json.dumps(pbq.public_view(doc["pbq"], seed="x")))


if __name__ == "__main__":
    unittest.main()


class AppliedRevisionTests(unittest.TestCase):
    """FL-11a (2026-11-12): revisions moved to staged/applied/ after tools/replace_pbq.py applied them are live
    exactly as reviewed (content_review is rewritten by the tool), and each has its recorded replace_pbq row."""

    def test_applied_revisions_are_live_as_staged(self):
        from security_plus_engine import evidence
        live = {p["pbq_id"]: p for p in pbq.load_pbqs()}
        rows = evidence.load_content_revisions()
        files = sorted((STAGED / "applied").glob("PBQ-*.json"))
        self.assertEqual(len(files), APPLIED_TOTAL)
        for f in files:
            staged = json.loads(f.read_text(encoding="utf-8"))["pbq"]
            pid = staged["pbq_id"]
            strip = lambda r: {k: v for k, v in r.items() if k != "content_review"}  # noqa: E731
            self.assertEqual(strip(live[pid]), strip(staged), pid)
            self.assertTrue(any(r.get("tool") == "replace_pbq" and r.get("fingerprint_after") in
                                evidence.pbq_fingerprints(live[pid]) for r in rows.get(pid, ())), pid)

    def test_applied_subitem_maps_are_installed(self):
        """A revision carrying proposed `subitems` (0048 approve, 0067 F57-F92) has exactly that map live in
        data/pbq_subitems.json, and the whole live map still validates."""
        from security_plus_engine import mastery
        data = json.loads(mastery.SUBITEMS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(mastery.validate_subitem_map(data, pbq.load_pbqs()), [])
        carried = 0
        for f in sorted((STAGED / "applied").glob("PBQ-*.json")):
            doc = json.loads(f.read_text(encoding="utf-8"))
            if "subitems" in doc:
                carried += 1
                self.assertEqual(data["items"][doc["pbq"]["pbq_id"]], doc["subitems"], f.stem)
        self.assertEqual(carried, 2)

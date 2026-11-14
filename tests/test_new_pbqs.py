"""Gate and installer for new PBQ batches (tools/new_pbqs.py) + installed-PBQ manifest invariants."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import new_pbqs  # noqa: E402
from security_plus_engine import mastery, pbq  # noqa: E402

ALL = pbq.load_pbqs()
SUB = json.loads(new_pbqs.SUBSKILLS.read_text(encoding="utf-8"))["tasks"]


def candidate(source="PBQ-0007", new_id="PBQ-0900"):
    item = copy.deepcopy(next(p for p in ALL if p["pbq_id"] == source))
    item.update(pbq_id=new_id, competency="vulnerability_management")
    return item, {new_id: SUB[source]}


def others(source="PBQ-0007"):
    return [p for p in ALL if p["pbq_id"] != source]


class GateTests(unittest.TestCase):
    def test_every_existing_pbq_would_pass_the_gate(self):
        """PBQ-0001 T2 used to fail the extra-allow check (166/512); closed by tools/apply_pbq0001_extension.py."""
        for p in ALL:
            item = dict(copy.deepcopy(p), pbq_id="PBQ-0900", competency="risk_grc")
            with self.subTest(p["pbq_id"]):
                problems = new_pbqs.check([item], {"PBQ-0900": SUB[p["pbq_id"]]},
                                          existing=others(p["pbq_id"]))["problems"].get("PBQ-0900", [])
                # PBQ-0016's T2→T1 leak and PBQ-0042's 1.57/5 partial hint were both fixed by reviewed replacements
                self.assertEqual(problems, [])

    def test_partial_cross_task_leak_is_graded_and_rejected(self):
        """rev3 review: T3 naming 9 of 12 rows (all 6 answers) let 'select what T3 names' score 2/4 on T2."""
        item = copy.deepcopy(next(p for p in ALL if p["pbq_id"] == "PBQ-0016"))
        item.update(pbq_id="PBQ-0900", competency="secure_operations")
        t1 = item["tasks"][0]
        t2 = next(t for t in item["tasks"] if t["kind"] == "match")
        t2["items"] = [it for it in t2["items"] if it["id"] in t1["solution"] or it["id"] == t2["items"][0]["id"]]
        keep = {it["id"] for it in t2["items"]}
        t2["solution"] = {k: v for k, v in t2["solution"].items() if k in keep}
        t2["explanations"] = {k: v for k, v in t2["explanations"].items() if k in keep}
        problems = new_pbqs.check([item], {"PBQ-0900": SUB["PBQ-0016"]}, existing=others("PBQ-0016"))["problems"]
        self.assertTrue(any("names rows that answer T1" in x for x in problems.get("PBQ-0900", [])), problems)

    def test_extra_allow_probe_finds_unsampled_openings_and_respects_permitted(self):
        task = copy.deepcopy(next(t for t in next(p for p in ALL if p["pbq_id"] == "PBQ-0001")["tasks"]
                                  if t["kind"] == "rule_table"))
        self.assertEqual(pbq.undetected_extra_allows(task), [])
        # Remove the deny flows added by the extension: the original gap reappears and the probe finds it.
        task["test_flows"] = [f for f in task["test_flows"] if int(f["id"][1:]) < 40]
        task["critical_pairs"] = task["critical_pairs"][:-7]
        extra = pbq.undetected_extra_allows(task)
        self.assertIn(("internet", "mail_relay", "sql"), extra)
        task["permitted_extra_allows"] = task.get("permitted_extra_allows", []) + [list(x) for x in extra]
        self.assertEqual(pbq.undetected_extra_allows(task), [])
        self.assertTrue({"permitted_extra_allows", "permitted_extra_allows_rationale"} <= pbq.SECRET_KEYS)
        self.assertEqual(pbq.undetected_extra_allows({"columns": "junk"}), [])

    def test_copy_of_existing_scenario_and_reused_id_are_rejected(self):
        item, sub = candidate()
        problems = new_pbqs.check([item], sub)["problems"]["PBQ-0900"]
        self.assertTrue(any("too similar to PBQ-0007" in p for p in problems))
        item["pbq_id"] = "PBQ-0001"
        self.assertTrue(any("must be new" in p for p in new_pbqs.check([item], {"PBQ-0001": SUB["PBQ-0007"]},
                                                                       existing=others())["problems"]["PBQ-0001"]))

    def test_rules(self):
        cases = {}
        item, sub = candidate(); item["competency"] = "cooking"; cases["competency"] = (item, sub)
        item, sub = candidate(); item["tasks"] = item["tasks"][:1]; cases[">= 2 tasks"] = (item, sub)
        item, sub = candidate(); sub = {"PBQ-0900": {"T1": SUB["PBQ-0007"]["T1"]}}; cases["subskills"] = (item, sub)
        item, sub = candidate(); item["tasks"][1]["solution"] = [c["id"] for c in item["tasks"][1]["choices"]]
        cases["every choice"] = (item, sub)
        for want, (item, sub) in cases.items():
            with self.subTest(want):
                problems = new_pbqs.check([item], sub, existing=others())["problems"]["PBQ-0900"]
                self.assertTrue(any(want in p for p in problems), problems)


class NumericInputTests(unittest.TestCase):
    def test_iso_dates_are_read_as_yyyymmdd_and_other_input_is_unchanged(self):
        self.assertEqual(pbq._number("2027-02-16"), 20270216.0)
        self.assertEqual(pbq._number("2027/03/31"), 20270331.0)
        self.assertEqual(pbq._number("$1,200"), 1200.0)
        self.assertIsNone(pbq._number("2027-2-16"))
        self.assertIsNone(pbq._number(True))


class EditTests(unittest.TestCase):
    def test_acronym_list_edit_is_exact_and_other_lists_are_refused(self):
        item, _ = candidate()
        old = json.dumps(item["acronym_ids"])
        new_pbqs._apply_edit(item, "acronym_ids", old, json.dumps(item["acronym_ids"] + ["ACR-292"]))
        self.assertEqual(item["acronym_ids"][-1], "ACR-292")
        with self.assertRaises(ValueError):
            new_pbqs._apply_edit(item, "acronym_ids", "[]", "[\"ACR-001\"]")
        with self.assertRaises(ValueError):
            new_pbqs._apply_edit(item, "concept_ids", json.dumps(item["concept_ids"]), "[]")

    def test_pbq_without_acronyms_fails_the_gate(self):
        item, sub = candidate()
        item["acronym_ids"] = []
        self.assertTrue(any("acronym" in p for p in new_pbqs.check([item], sub, existing=others())["problems"]["PBQ-0900"]))


class InstallTests(unittest.TestCase):
    # VER-09 (2026-11-12): a temporary install must name a temporary content baseline (tests/test_ver09_roots.py).
    def test_install_keeps_only_approved_applies_edits_and_never_overwrites(self):
        a, sub_a = candidate("PBQ-0007", "PBQ-0900")
        b, sub_b = candidate("PBQ-0006", "PBQ-0901")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pdir = d / "pbqs"; pdir.mkdir()
            for p in others("PBQ-0007"):
                if p["pbq_id"] != "PBQ-0006":
                    (pdir / f"{p['pbq_id']}.json").write_text(json.dumps([p]))
            subs = d / "sub.json"; subs.write_text(json.dumps({"schema_version": 1, "tasks": {}}))
            staged = {"batch": "pt", "target": "pbq_pt.json", "pbqs": [a, b], "subskills": {**sub_a, **sub_b}}
            old = a["debrief"][:20]
            review = {"items": [{"pbq_id": "PBQ-0900", "verdict": "approve_with_minor_edits",
                                 "edits": [{"path": "debrief", "from": old, "to": "EDITED "}]},
                                {"pbq_id": "PBQ-0901", "verdict": "revise"}]}
            (d / "s.json").write_text(json.dumps(staged)); (d / "r.json").write_text(json.dumps(review))
            with mock.patch.object(new_pbqs, "PBQ_DIR", pdir), mock.patch.object(new_pbqs, "SUBSKILLS", subs), \
                    mock.patch.object(new_pbqs, "MANIFEST", d / "m.json"):
                acc, out = new_pbqs.install(d / "s.json", d / "r.json", baseline_path=d / "baseline.json")
                self.assertEqual(([p["pbq_id"] for p in acc], out), (["PBQ-0900"], [("PBQ-0901", "revise")]))
                saved = json.loads((pdir / "pbq_pt.json").read_text())[0]
                self.assertTrue(saved["debrief"].startswith("EDITED "))
                self.assertEqual(saved["content_review"]["status"], "independent_agent_reviewed")
                self.assertIn("PBQ-0900", json.loads(subs.read_text())["tasks"])
                with self.assertRaises(FileExistsError):
                    new_pbqs.install(d / "s.json", d / "r.json", baseline_path=d / "baseline.json")


class ReplaceTests(unittest.TestCase):
    def test_replace_needs_an_approving_review_passes_the_gate_and_keeps_other_records(self):
        import replace_pbq
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pdir = d / "pbqs"; pdir.mkdir()
            live = [p for p in ALL if p["pbq_id"] in ("PBQ-0006", "PBQ-0007")]
            (pdir / "x.json").write_text(json.dumps(live, indent=1))
            subs = d / "sub.json"; subs.write_text(json.dumps({"schema_version": 1, "tasks": dict(SUB)}))
            rev = copy.deepcopy(next(p for p in ALL if p["pbq_id"] == "PBQ-0007"))
            rev["debrief"] = "REVISED " + rev["debrief"]
            rev["competency"] = "vulnerability_management"
            (d / "rev.json").write_text(json.dumps({"pbq": rev, "subskills": SUB["PBQ-0007"],
                                                    "reason": "test"}))  # refactor V1: rows need a reason
            (d / "r.json").write_text(json.dumps({"items": [{"pbq_id": "PBQ-0007", "verdict": "revise"}]}))
            with self.assertRaises(ValueError):
                replace_pbq.replace(d / "rev.json", d / "r.json", pdir, subs, d / "m.json")
            (d / "r.json").write_text(json.dumps({"items": [{"pbq_id": "PBQ-0007", "verdict": "approve"}]}))
            replace_pbq.replace(d / "rev.json", d / "r.json", pdir, subs, d / "m.json",
                                revisions_path=d / "ledger.json")  # refactor V1: temp PBQs use a temp ledger
            saved = {p["pbq_id"]: p for p in json.loads((pdir / "x.json").read_text())}
            self.assertTrue(saved["PBQ-0007"]["debrief"].startswith("REVISED"))
            self.assertEqual(saved["PBQ-0006"], next(p for p in ALL if p["pbq_id"] == "PBQ-0006"))
            self.assertEqual(json.loads((d / "m.json").read_text())["replaced"][0]["pbq_id"], "PBQ-0007")


class ManifestTests(unittest.TestCase):
    def test_installed_pbqs_are_live_reviewed_mapped_and_have_a_competency(self):
        if not new_pbqs.MANIFEST.exists():
            self.skipTest("no completion PBQ batches installed yet")
        by_id = {p["pbq_id"]: p for p in ALL}
        subskills = mastery.load_subskills()
        for b in json.loads(new_pbqs.MANIFEST.read_text(encoding="utf-8"))["batches"]:
            for pid in b["installed"]:
                self.assertEqual(by_id[pid]["content_review"]["status"], "independent_agent_reviewed")
                self.assertIn(by_id[pid]["competency"], new_pbqs.COMPETENCIES)
                self.assertEqual(set(subskills[pid]), {t["task_id"] for t in by_id[pid]["tasks"]})


if __name__ == "__main__":
    unittest.main()


class FinalRunDefectTests(unittest.TestCase):
    """Final-run defect register F-D01..F-D04 (docs/completion/defect-register.md)."""

    def test_impossible_iso_dates_are_invalid_input(self):  # F-D02
        self.assertIsNone(pbq._number("2027-02-30"))
        self.assertIsNone(pbq._number("2027-13-01"))
        self.assertEqual(pbq._number("2028-02-29"), 20280229.0)  # leap day is a real date

    def test_rule_table_that_cannot_be_probed_fails_the_gate(self):  # F-D01
        item = copy.deepcopy(next(p for p in ALL if p["pbq_id"] == "PBQ-0001"))
        item.update(pbq_id="PBQ-0900", competency="firewall_acl")
        task = next(t for t in item["tasks"] if t["kind"] == "rule_table")
        self.assertEqual(pbq.extra_allow_probe_status(task), "probed")
        self.assertEqual(pbq.extra_allow_probe_status({"columns": "junk"}), "not_applicable")
        self.assertEqual(pbq.extra_allow_probe_status({"columns": {"action": [], "source": [], "destination": [],
                                                                   "service": []}}), "malformed")
        with mock.patch.object(pbq, "extra_allow_probe_status", return_value="malformed"):
            problems = new_pbqs.check([item], {"PBQ-0900": SUB["PBQ-0001"]}, existing=others("PBQ-0001"))["problems"]
        self.assertTrue(any("could not be probed" in x for x in problems.get("PBQ-0900", [])), problems)

    def test_row_ids_named_in_another_tasks_choices_are_a_graded_leak(self):  # F-D04
        item = copy.deepcopy(next(p for p in ALL if p["pbq_id"] == "PBQ-0042"))
        item.update(pbq_id="PBQ-0900")
        t1, t2 = item["tasks"][0], item["tasks"][1]
        for c in t1["choices"]:  # give T1 row-style IDs so labels can name them
            c["id"] = {"priv": "R1", "root": "R2", "hostpath": "R3", "latest": "R4"}.get(c["id"], c["id"])
        t1["solution"] = [{"priv": "R1", "root": "R2", "hostpath": "R3", "latest": "R4"}.get(x, x) for x in t1["solution"]]
        t1["explanations"] = {{"priv": "R1", "root": "R2", "hostpath": "R3", "latest": "R4"}.get(k, k): v
                              for k, v in t1["explanations"].items()}
        # T2's own item IDs no longer coincide with T1's, so only the choice label names T1 rows
        t2["items"] = [dict(it, id="x_" + it["id"]) for it in t2["items"]]
        t2["solution"] = {"x_" + k: v for k, v in t2["solution"].items()}
        t2["explanations"] = {"x_" + k: v for k, v in t2["explanations"].items()}
        clean = new_pbqs.check([copy.deepcopy(item)], {"PBQ-0900": SUB["PBQ-0042"]}, existing=others("PBQ-0042"))
        self.assertEqual(clean["problems"], {})
        t2["choices"].append({"id": "f_hint", "label": "Fix R1, R2, R3 and R4 first"})
        problems = new_pbqs.check([item], {"PBQ-0900": SUB["PBQ-0042"]}, existing=others("PBQ-0042"))["problems"]
        self.assertTrue(any("names rows that answer T1" in x for x in problems.get("PBQ-0900", [])), problems)


class AtomicReplaceTests(unittest.TestCase):  # F-D03
    def test_failed_write_leaves_live_file_unchanged_and_no_temp_files(self):
        import replace_pbq
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "live.json"
            target.write_text("original", encoding="utf-8")
            with mock.patch.object(replace_pbq.os, "replace", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    replace_pbq._atomic_write(target, "new")
            self.assertEqual(target.read_text(encoding="utf-8"), "original")
            self.assertEqual([p.name for p in Path(d).iterdir()], ["live.json"])
            replace_pbq._atomic_write(target, "new")
            self.assertEqual(target.read_text(encoding="utf-8"), "new")

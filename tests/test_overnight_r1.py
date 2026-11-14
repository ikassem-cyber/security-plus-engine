"""Overnight R1 review regressions: test hygiene, KC exclusion from readiness, PBQ validator robustness, C1 quotes."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import copy
from datetime import datetime, timedelta, timezone
import glob
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from security_plus_engine import exam_cli, history, pbq, readiness
from security_plus_engine.main import QUESTIONS

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2027, 3, 1, tzinfo=timezone.utc)


class HygieneTests(unittest.TestCase):
    def test_run_pbq_reads_only_the_paths_it_is_given(self):
        """R1 D1: run_pbq always read the relative default study history (the real file from the repo root)."""
        seen = []
        real = history.load_history

        def spy(path=history.HISTORY_PATH):
            seen.append(Path(path))
            return real(path)
        with tempfile.TemporaryDirectory() as d, patch.object(exam_cli, "load_history", side_effect=spy):
            exam_cli.run_pbq("PBQ-0003", ask=lambda prompt="": "s" if prompt.startswith("Confidence") else "1",
                             out=lambda *a: None, history_path=Path(d) / "p.json", study_history_path=Path(d) / "s.json",
                             save=False)
            given = {Path(d) / "p.json", Path(d) / "s.json"}
        self.assertTrue(seen)
        self.assertEqual(set(seen), given, "only the paths passed in are read (R2: check exact paths)")


class ReadinessKnowledgeCheckTests(unittest.TestCase):
    def test_knowledge_check_attempts_never_support_concepts(self):
        """R1 D3: validated_attempts had no purpose filter, so KC attempts fed concepts_supported."""
        kcs = [q for q in QUESTIONS if q.purpose == "knowledge_check"
               and (q.content_review or {}).get("status") == "independent_agent_reviewed"][:8]
        h = [{"question_id": q.question_id, "concept_id": q.concept_id, "correct": True, "confidence": "sure",
              "answer": q.correct_answer, "timestamp": (NOW - timedelta(days=d)).isoformat()}
             for q in kcs for d in (10, 1)]
        self.assertEqual(readiness.validated_attempts(QUESTIONS, h), [])
        self.assertEqual(readiness.readiness(QUESTIONS, h, [], [], {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28,
                                                                    "5.0": 20}, NOW)["concepts_supported"], 0)


class ValidatorRobustnessTests(unittest.TestCase):
    TASK = next(t for t in next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0001")["tasks"]
                if t["kind"] == "rule_table")

    def test_malformed_rule_tables_return_errors_never_raise(self):
        """R1 D4: malformed critical_pairs or flows raised ValueError/TypeError/KeyError."""
        variants = []
        for bad in (["internet"], ["internet", "user_lan", "x"], [["internet"], "user_lan"], "internet"):
            t = copy.deepcopy(self.TASK)
            t["critical_pairs"] = t["critical_pairs"] + [bad]
            variants.append(t)
        t = copy.deepcopy(self.TASK); t["critical_pairs"] = None; variants.append(t)
        t = copy.deepcopy(self.TASK); t["test_flows"][0].pop("expected"); variants.append(t)
        t = copy.deepcopy(self.TASK); t["columns"]["port"] = ["any", "443"]; variants.append(t)
        for broken in ("flow", None):
            t = copy.deepcopy(self.TASK); t["test_flows"] = t["test_flows"] + [broken]; variants.append(t)
        for key in ("test_flows", "columns"):
            t = copy.deepcopy(self.TASK); t[key] = None; variants.append(t)
        t = copy.deepcopy(self.TASK); t["columns"]["source"] = None; variants.append(t)
        for v in variants:
            self.assertTrue(pbq._validate_rules(v))
        self.assertEqual(pbq._validate_rules(self.TASK), [])


class PbqValidatorRobustnessTests(unittest.TestCase):
    def test_validate_pbq_never_raises(self):
        """R3 review: only rule tables were wrapped; other malformed tasks raised."""
        base = {"pbq_id": "X", "title": "t", "scenario": "s", "difficulty": "medium", "source": "x",
                "objective_ids": ["1.1"], "concept_ids": ["1.1-C01"], "debrief": "d",
                "content_review": {"status": "agent_draft", "independently_verified": False}}
        for tasks in (["notadict"], [{"task_id": "T1", "kind": "match", "points": 1, "prompt": "p", "items": ["a", "b"],
                                      "choices": ["x", "y"], "solution": {}}],
                      [{"task_id": "T1", "kind": "multi_select", "points": 1, "prompt": "p",
                        "choices": [{"id": c, "label": c} for c in "abc"], "solution": "ab", "explanations": {}}]):
            self.assertTrue(pbq.validate_pbq(dict(base, tasks=tasks)))
        self.assertTrue(pbq.validate_pbq("not a pbq"))


class DraftItemTests(unittest.TestCase):
    def test_unreviewed_new_item_never_counts(self):
        """R5: a new item still in agent_draft must earn no mastery or readiness credit until reviewed.
        (Q2616 was the live example until R6 approved it; the same item is now re-marked as a draft in memory.)"""
        import dataclasses
        from security_plus_engine import mastery, mastery_v2
        live = next(x for x in QUESTIONS if x.question_id == "Q2616")
        q = dataclasses.replace(live, content_review={**live.content_review, "status": "agent_draft"})
        bank = [q if x.question_id == "Q2616" else x for x in QUESTIONS]
        h = [{"question_id": "Q2616", "concept_id": q.concept_id, "correct": True, "confidence": "sure",
              "answer": q.correct_answer, "timestamp": (NOW - timedelta(days=d)).isoformat()} for d in (9, 1)]
        self.assertEqual(readiness.validated_attempts(bank, h), [])
        self.assertNotIn(q.concept_id, mastery_v2.concept_states(bank, h, NOW))
        self.assertFalse((mastery.concept_mastery(bank, h, (), NOW).get(q.concept_id) or {}).get("stage"))

    def test_unknown_withhold_concept_is_rejected_before_writing(self):
        import sys as _s
        _s.path.insert(0, str(ROOT / "tools"))
        import apply_c1_batch
        with self.assertRaises(ValueError):
            apply_c1_batch.apply(ROOT / "docs/phase3/c1/verification-b5.json", "zz-test", withhold={"5.4-c01": "typo"})
        self.assertFalse((ROOT / "docs/phase3/c1/applied-zz-test.json").exists())


class C1QuoteTests(unittest.TestCase):
    def test_every_verification_quote_stays_in_the_concepts_own_sources(self):
        """R1 concern: the earlier dropped-quote regression had no guard (R2: check the concept's own refs)."""
        own = {}
        for f in glob.glob(str(ROOT / "src/security_plus_engine/data/curriculum/objective_*.json")):
            m = json.load(open(f))
            by_id = {s["id"]: s for s in m["sources"]}
            for c in m["concepts"]:
                own[c["concept_id"]] = " ".join(by_id[r]["used_for"] for r in c.get("source_refs", []) if r in by_id)
        for path in sorted((ROOT / "docs" / "phase3" / "c1").glob("verification*.json")):
            applied = path.with_name(path.name.replace("verification", "applied"))
            upgraded = set(json.loads(applied.read_text())["applied"]["upgraded"]) if applied.exists() else set()
            for d in json.loads(path.read_text())["definitions"]:
                if d["concept_id"] in upgraded:
                    for s in d["sources"]:
                        if s.get("fetched") and s.get("quote") and "cisecurity.org" not in s["url"]:  # CIS: supplemental
                            self.assertIn(s["quote"], own[d["concept_id"]], (d["concept_id"], s["url"]))


if __name__ == "__main__":
    unittest.main()

"""Regression tests for the final-run code/security review (docs/completion/final-run/review-code-security.md,
CS-01..CS-09). All histories are synthetic and live in memory or temporary directories; no learner file is read or
written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import copy
from datetime import datetime, timedelta, timezone
import itertools
from io import StringIO
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

from tests import unreviewed_fixture  # 2026-11-12: Q0002 (the last unreviewed item) was reviewed; tests/unreviewed_fixture restores it in memory
from tests.evidence_ctx import ctx as _ctx  # CDX3: required evidence context
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import new_items  # noqa: E402
import new_pbqs  # noqa: E402
import replace_pbq  # noqa: E402
from security_plus_engine import (adaptive_session, curriculum, generation, history, learning, mastery,  # noqa: E402
                                  pbq, progress, readiness, study, web_service as ws)
from security_plus_engine.main import QUESTIONS  # noqa: E402

NOW = datetime(2026, 11, 8, 12, 0, tzinfo=timezone.utc)
ALL_PBQS = pbq.load_pbqs()
SUB = json.loads(new_pbqs.SUBSKILLS.read_text(encoding="utf-8"))["tasks"]


def rule_task(pid="PBQ-0001"):
    item = copy.deepcopy(next(p for p in ALL_PBQS if p["pbq_id"] == pid))
    return item, next(t for t in item["tasks"] if t["kind"] == "rule_table")


def row(q, correct=True, confidence="sure", ago=timedelta(days=2), **extra):
    r = {"question_id": q.question_id, "concept_id": q.concept_id, "objective_id": q.objective_id,
         "answer": q.correct_answer if correct else q.correct_answer % 4 + 1, "correct": correct,
         "confidence": confidence, "timestamp": (NOW - ago).isoformat()}
    r.update(extra)
    return r


class CS01PermittedExtraAllowsTests(unittest.TestCase):
    def test_live_permitted_lists_are_well_formed(self):
        for p in ALL_PBQS:
            for t in p["tasks"]:
                if "permitted_extra_allows" in t:
                    with self.subTest(p["pbq_id"]):
                        self.assertEqual(pbq._permitted_extra_allows_problems(t), [])
                        self.assertEqual(pbq.extra_allow_probe_status(t), "probed")

    def test_malformed_entries_are_rejected_by_the_validator_and_probe(self):
        for bad in ([0], [None], [1], "x", [["internet", "web_server"]], [["internet", "web_server", "any"]],
                    [["nowhere", "web_server", "http"]]):
            with self.subTest(bad=bad):
                _, task = rule_task()
                task["permitted_extra_allows"] = bad
                self.assertTrue(pbq._validate_rules_unsafe(task))
                self.assertEqual(pbq.extra_allow_probe_status(task), "malformed")
                with self.assertRaises(ValueError):
                    pbq.undetected_extra_allows(task, strict=True)

    def test_gate_fails_closed_on_malformed_permitted_list(self):
        """The reviewer's repro: PBQ-0001 copy with permitted_extra_allows=[0] used to pass the gate."""
        item, task = rule_task()
        item.update(pbq_id="PBQ-0901", competency="firewall_acl")
        task["permitted_extra_allows"] = [0]
        task["permitted_extra_allows_rationale"] = "n/a"
        others = [p for p in ALL_PBQS if p["pbq_id"] != "PBQ-0001"]
        result = new_pbqs.check([item], {"PBQ-0901": SUB["PBQ-0001"]}, existing=others)
        self.assertFalse(result["passed"])

    def test_gate_fails_closed_when_the_probe_raises(self):
        item, _ = rule_task()
        item.update(pbq_id="PBQ-0902", competency="firewall_acl")
        others = [p for p in ALL_PBQS if p["pbq_id"] != "PBQ-0001"]
        with mock.patch.object(pbq, "undetected_extra_allows", side_effect=RuntimeError("boom")):
            result = new_pbqs.check([item], {"PBQ-0902": SUB["PBQ-0001"]}, existing=others)
        self.assertTrue(any("probe failed" in x for x in result["problems"].get("PBQ-0902", [])), result)


class CS02UnreviewedEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.draft, cls._reviewed_q0002 = unreviewed_fixture.install()
        assert next(q for q in QUESTIONS if q.question_id == "Q0002") is cls.draft
        assert not cls.draft.content_review.get("status")  # agent_draft (empty review metadata)

        cls.reviewed = next(q for q in QUESTIONS if q.concept_id == cls.draft.concept_id and q.purpose == "assessment"
                            and q.content_review.get("status") == "independent_agent_reviewed")

    @classmethod
    def tearDownClass(cls):
        unreviewed_fixture.restore(cls._reviewed_q0002)

    def test_unreviewed_ids_follow_the_mastery_rule(self):
        ids = learning.unreviewed_question_ids(QUESTIONS)
        self.assertIn("Q0002", ids)
        self.assertNotIn(self.reviewed.question_id, ids)
        self.assertEqual(ids, {q.question_id for q in QUESTIONS if q.content_review.get("status", "agent_draft")
                               not in mastery.VALIDATED})

    def test_draft_attempt_never_makes_a_concept_supported(self):
        hist = [row(self.draft, ago=timedelta(days=3)), row(self.reviewed, ago=timedelta(days=1))]
        cid = self.draft.concept_id
        state = learning.learning_state(hist, {cid}, NOW, unreviewed_ids=learning.unreviewed_question_ids(QUESTIONS), context=_ctx(hist, NOW))
        self.assertEqual((state[cid]["status"], state[cid]["distinct_sure_correct"]), ("learning", 1))
        self.assertIn(self.draft.question_id, state[cid]["questions"], "the draft still keeps its review schedule")
        report = progress.build_report(QUESTIONS, hist, curriculum.load_blueprint(), now=NOW, context=_ctx(hist, NOW))
        obj = next(o for o in report["objectives"] if o["objective_id"] == self.draft.objective_id)
        self.assertEqual(obj["supported_concepts"], 0)
        self.assertEqual(ws.concept_evidence(cid, hist, NOW, context=_ctx(hist, NOW))["status"], "learning")
        self.assertEqual(sum(d["supported_concepts"] for d in ws.dashboard(hist, NOW)["domains"]), 0)

    def test_web_record_attempt_marks_unreviewed_items_provisional(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "h.json"
            rec, _ = ws.record_attempt(self.draft, 1, "sure", "a1", path=path)
            self.assertIs(rec["provisional"], True)
            rec, _ = ws.record_attempt(self.reviewed, 1, "sure", "a2", path=path)
            self.assertNotIn("provisional", rec)

    def test_cli_quiz_marks_unreviewed_items_provisional(self):
        from security_plus_engine import main
        saved = []
        with mock.patch.object(main, "load_history", return_value=[]), \
                mock.patch.object(main, "save_quiz_attempt", side_effect=lambda h, a: saved.append(a)), \
                mock.patch("builtins.input", side_effect=["1", "sure", "1", "sure"]), \
                mock.patch("sys.stdout", new_callable=StringIO):
            main.run_quiz(question_ids=[self.draft.question_id, self.reviewed.question_id])
        by_q = {a["question_id"]: a for a in saved}
        self.assertIs(by_q[self.draft.question_id].get("provisional"), True)
        self.assertNotIn("provisional", by_q[self.reviewed.question_id])


class CS03DataDirTests(unittest.TestCase):
    def test_tests_package_neutralises_spe_data_dir(self):
        self.assertNotIn("SPE_DATA_DIR", os.environ)
        self.assertEqual(history.HISTORY_PATH, Path("data/user/study_history.json"))

    def test_pre_set_variable_is_removed_before_engine_import(self):
        with tempfile.TemporaryDirectory() as canary, tempfile.TemporaryDirectory() as cwd:
            env = dict(os.environ, SPE_DATA_DIR=canary, PYTHONPATH=f"{ROOT}{os.pathsep}{ROOT / 'src'}")
            out = subprocess.run([sys.executable, "-c", "import tests, os\nfrom security_plus_engine import history\n"
                                  "print(history.HISTORY_PATH, os.environ.get('SPE_DATA_DIR'))"],
                                 cwd=cwd, env=env, capture_output=True, text=True, timeout=60, check=True)
            self.assertEqual(out.stdout.split(), ["data/user/study_history.json", "None"])
            self.assertEqual(os.listdir(canary), [])


class CS04UnicodeDigitTests(unittest.TestCase):
    def test_superscript_digit_is_invalid_input_not_a_crash(self):
        replies = iter(["²", "3"])
        printed = []
        self.assertEqual(study._choice(lambda p: next(replies), printed.append, "> ", 4), 3)
        self.assertTrue(printed)

    def test_cli_quiz_reprompts_on_superscript_digit(self):
        from security_plus_engine import main
        q = next(q for q in QUESTIONS if q.question_id == "Q0002")
        with mock.patch.object(main, "load_history", return_value=[]), \
                mock.patch.object(main, "save_quiz_attempt"), \
                mock.patch("builtins.input", side_effect=["²", "1", "sure"]), \
                mock.patch("sys.stdout", new_callable=StringIO) as out:
            main.run_quiz(question_ids=[q.question_id])
        self.assertIn("Please enter a number", out.getvalue())

    def test_exercise_reprompts_on_superscript_digit(self):
        module = curriculum.load_module("1.1")
        replies = itertools.chain(["²"], itertools.repeat("1"))
        printed = []
        curriculum.run_exercise(module, input_func=lambda p: next(replies), print_func=printed.append)
        self.assertTrue(any("Please enter a number" in str(p) for p in printed))


class CS05StagedTargetTests(unittest.TestCase):
    BAD = ("../../escaped.json", "/tmp/x.json", "pbq_../x.json", "x.json", "pbq_x.txt", "sub/pbq_x.json", None, "")

    def test_pbq_target_must_be_a_plain_file_in_the_pbq_dir(self):
        self.assertEqual(new_pbqs._safe_target("pbq_final_f9.json"), new_pbqs.PBQ_DIR / "pbq_final_f9.json")
        for bad in self.BAD:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                new_pbqs._safe_target(bad)

    def test_mcq_target_must_be_a_plain_bank_file(self):
        self.assertEqual(new_items._safe_target("domain_all_scenario_rev9.json"),
                         new_items.QDIR / "domain_all_scenario_rev9.json")
        for bad in self.BAD + ("domain_../x.json",):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                new_items._safe_target(bad)

    def test_install_refuses_escaping_target_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            inner = d / "a" / "b"
            inner.mkdir(parents=True)
            (d / "s.json").write_text(json.dumps({"batch": "x", "target": "../../escaped.json", "pbqs": [],
                                                  "subskills": {}}))
            (d / "r.json").write_text(json.dumps({"items": []}))
            with mock.patch.object(new_pbqs, "PBQ_DIR", inner), mock.patch.object(new_pbqs, "MANIFEST", d / "m.json"):
                with self.assertRaises(ValueError):
                    new_pbqs.install(d / "s.json", d / "r.json")
            self.assertFalse((d / "escaped.json").exists())
            self.assertFalse((d / "m.json").exists())


class CS06FileModeTests(unittest.TestCase):
    def test_learner_files_are_private_and_tool_writes_keep_the_live_mode(self):
        with tempfile.TemporaryDirectory() as d:
            learner = Path(d) / "study_history.json"
            history.save_history([], learner)
            self.assertEqual(stat.S_IMODE(learner.stat().st_mode), 0o600)
            content = Path(d) / "pbq_x.json"
            content.write_text("[]")
            os.chmod(content, 0o644)
            replace_pbq._atomic_write(content, "[1]")
            self.assertEqual((stat.S_IMODE(content.stat().st_mode), content.read_text()), (0o644, "[1]"))


class CS07AtomicTempTests(unittest.TestCase):
    def test_mock_progress_never_follows_a_planted_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            victim = d / "victim.txt"
            victim.write_text("keep")
            path = d / "mock_exam_in_progress.json"
            (d / "mock_exam_in_progress.tmp").symlink_to(victim)
            ws.save_mock_progress({"a": 1}, path)
            self.assertEqual(victim.read_text(), "keep")
            self.assertEqual(json.loads(path.read_text()), {"a": 1})
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(sorted(p.name for p in d.iterdir() if p.suffix == ".tmp"), ["mock_exam_in_progress.tmp"])

    def test_generation_cache_write_does_not_use_a_predictable_temp_name(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            cache = d / "generated_cache.json"
            victim = d / "victim.txt"
            victim.write_text("keep")
            (d / f"generated_cache.{os.getpid()}.tmp").symlink_to(victim)
            service = generation.GenerationService.__new__(generation.GenerationService)
            service.cache_path = cache
            service._save_cache([{"x": 1}])
            self.assertEqual(victim.read_text(), "keep")
            self.assertEqual(json.loads(cache.read_text()), [{"x": 1}])


class CS08UnhashableQuestionIdTests(unittest.TestCase):
    def test_list_question_id_is_skipped_everywhere(self):
        pool = [q for q in QUESTIONS if q.objective_id == "4.5" and q.purpose == "assessment"
                and q.content_review.get("status") == "independent_agent_reviewed"]
        q = pool[0]
        clean = [row(q, correct=False, confidence="unsure", ago=timedelta(hours=2))]
        dirty = clean + [dict(row(q, ago=timedelta(hours=1)), question_id=[q.question_id])]
        self.assertEqual(mastery.concept_mastery(QUESTIONS, dirty, (), NOW),
                         mastery.concept_mastery(QUESTIONS, clean, (), NOW))
        self.assertEqual(adaptive_session.start(QUESTIONS, dirty, (), NOW, "4.5").to_dict(),
                         adaptive_session.start(QUESTIONS, clean, (), NOW, "4.5").to_dict())
        self.assertEqual(readiness.validated_attempts(QUESTIONS, dirty), readiness.validated_attempts(QUESTIONS, clean))
        record, _ = adaptive_session.after_answer(q, q.correct_answer, "sure", dirty, (), NOW, questions=QUESTIONS)
        self.assertEqual(record["question_id"], q.question_id)


class CS09NonFiniteNumericTests(unittest.TestCase):
    def test_validator_requires_finite_answer_and_tolerance(self):
        base = {"fields": [{"id": "f", "answer": 5, "tolerance": 0, "explanation": "e"}]}
        self.assertEqual(pbq._validate_numeric(base), [])
        for key, value in (("tolerance", math.inf), ("answer", math.nan), ("answer", -math.inf), ("answer", True)):
            task = copy.deepcopy(base)
            task["fields"][0][key] = value
            with self.subTest(key=key, value=value):
                self.assertTrue(pbq._validate_numeric(task))

    def test_non_finite_learner_input_is_incomplete(self):
        for value in ("nan", "inf", "-Infinity", "1e400", math.inf, math.nan):
            with self.subTest(value=value):
                self.assertIsNone(pbq._number(value))
        self.assertEqual(pbq._number("1e3"), 1000.0)
        task = {"task_id": "T1", "kind": "numeric", "points": 1,
                "fields": [{"id": "f", "answer": 5, "tolerance": 0, "explanation": "e"}]}
        result = pbq._grade_numeric(task, {"f": "inf"}, True)
        self.assertEqual(result["status"], "incomplete")


if __name__ == "__main__":
    unittest.main()

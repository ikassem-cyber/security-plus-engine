"""Optional generation: disabled by default, limits, failures, validation, provenance, caching (fake provider only)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import time
import unittest

from tests import unreviewed_fixture  # 2026-11-12: Q0002 (the last unreviewed item) was reviewed; tests/unreviewed_fixture restores it in memory
from tests.evidence_ctx import ctx as _ctx  # CDX3: required evidence context

from security_plus_engine import generation as gen, sourcing

NOW = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
CONCEPTS = {"4.5-C02": {"objective_id": "4.5", "name": "Firewall rules"}}
REQUEST = {"concept_id": "4.5-C02", "objective_id": "4.5", "difficulty": "medium"}
STEM = ("A retailer's edge firewall evaluates rules top to bottom. After a change, partner suppliers can no longer "
        "reach the order API on TCP 443, although the change ticket only added a broad deny for an attacker range. "
        "Logs show partner traffic matching the new deny rule first. What is the BEST fix?")


def good(**overrides):
    item = {"prompt": STEM,
            "options": ["Move the partner allow rule above the new deny rule", "Delete the deny rule and accept the risk",
                        "Add a second allow rule at the bottom of the list", "Restart the firewall to reload its tables"],
            "correct_answer": 1, "explanation": "First-match evaluation means the earlier deny rule wins, so the specific "
            "allow must sit above it.", "option_explanations": ["Correct. Order decides the match.", "Loses protection.",
            "Never reached after the deny.", "Rule order does not change on restart."],
            "selection_explanation": "BEST: reordering keeps both the protection and the partner access."}
    item.update(overrides)
    return item


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.cfg = gen.GenerationConfig(enabled=True, provider="fake:fake", model="test-model", timeout_seconds=0.5,
                                        retries=1, max_per_session=3, max_per_day=5)
        self.paths = dict(usage_path=d / "usage.json", cache_path=d / "cache.json")

    def tearDown(self):
        self.tmp.cleanup()

    def service(self, responses):
        return gen.GenerationService(self.cfg, gen.FakeProvider(responses), **self.paths)

    def test_disabled_by_default_and_config_outside_repo(self):
        self.assertFalse(gen.GenerationConfig().enabled)
        r = gen.GenerationService(gen.GenerationConfig(), gen.FakeProvider([good()]), **self.paths).request(REQUEST, CONCEPTS, [], NOW)
        self.assertEqual(r["status"], "refused")
        missing = gen.GenerationConfig.load(str(Path(self.tmp.name) / "nope.json"))
        self.assertFalse(missing.enabled)
        bad = Path(self.tmp.name) / "cfg.json"
        bad.write_text(json.dumps({"enabled": True, "api_key": "x"}))
        with self.assertRaises(ValueError):
            gen.GenerationConfig.load(str(bad))

    def test_success_records_provenance_and_is_unreviewed(self):
        s = self.service([good()])
        r = s.request(REQUEST, CONCEPTS, [], NOW)
        self.assertEqual(r["status"], "stored", r["reason"])
        item = r["item"]
        self.assertTrue(item["question_id"].startswith("G-"))
        self.assertEqual(item["question_id"], gen.stable_id(good()))
        self.assertEqual(item["content_review"]["status"], gen.UNREVIEWED)
        self.assertEqual(item["provenance"]["template_version"], gen.TEMPLATE_VERSION)
        self.assertEqual(item["provenance"]["model"], "test-model")
        self.assertEqual(len(s.load_cache()), 1)

    def test_limits_cooldown_and_no_loops(self):
        s = self.service([good(prompt=STEM + f" v{i}") for i in range(10)])
        self.assertEqual(s.request(REQUEST, CONCEPTS, [], NOW)["status"], "stored")
        self.assertIn("cooldown", s.request(REQUEST, CONCEPTS, [], NOW + timedelta(minutes=1))["reason"])
        other = dict(REQUEST, concept_id="4.5-C03")
        concepts = dict(CONCEPTS, **{"4.5-C03": {"objective_id": "4.5", "name": "Access lists"}})
        for i in range(2):
            s.request(dict(other, concept_id=f"4.5-C0{3+i}"), dict(concepts, **{f"4.5-C0{3+i}": {"objective_id": "4.5", "name": "x"}}), [], NOW)
        self.assertIn("session limit", s.request(other, concepts, [], NOW + timedelta(hours=2))["reason"])
        s2 = self.service([good()])
        s2.config.max_per_day = 3
        self.assertIn("daily limit", s2.request(REQUEST, CONCEPTS, [], NOW + timedelta(hours=5))["reason"])

    def test_timeout_errors_and_retries_never_raise(self):
        slow = lambda: (time.sleep(2), json.dumps(good()))[1]
        start = time.time()
        r = self.service([slow, slow]).request(REQUEST, CONCEPTS, [], NOW)
        self.assertEqual((r["status"], "timeout" in r["reason"]), ("failed", True))
        self.assertLess(time.time() - start, 1.8, "the timeout bounds wall-clock time; a hung call is abandoned")
        p = gen.FakeProvider([RuntimeError("429 rate limited"), json.dumps(good())])
        r = gen.GenerationService(self.cfg, p, **self.paths).request(REQUEST, CONCEPTS, [], NOW)
        self.assertEqual((r["status"], p.calls), ("stored", 2), "one retry after a rate-limit error")
        r = self.service([RuntimeError("down"), RuntimeError("down")]).request(REQUEST, CONCEPTS, [], NOW + timedelta(hours=3))
        self.assertEqual(r["status"], "failed")

    def test_validation_rejects_bad_items(self):
        cases = [({"prompt": "x"}, "schema"),
                 (good(correct_answer=5), "correct_answer"),
                 (good(options=["a", "a", "b", "c"]), "four distinct"),
                 (good(prompt="Short stem?"), "40-110 word"),
                 (good(options=["Move the partner allow rule above the new deny rule after a full change review "
                                "and testing window", "Delete it", "Add one", "Restart"]), "longest"),
                 (good(options=["Move the partner allow rule above the new deny rule", "Always delete deny rules first",
                                "Add a second allow rule at the bottom", "Restart the firewall to reload"]), "absolute"),
                 (good(selection_explanation=""), "BEST/MOST"),
                 ]
        for item, needle in cases:
            problems = gen.validate(item, REQUEST, CONCEPTS, [])
            self.assertTrue(any(needle in p for p in problems), (needle, problems))
        self.assertTrue(any("alignment" in p for p in gen.validate(good(), dict(REQUEST, objective_id="1.1"), CONCEPTS, [])))
        self.assertTrue(any("duplicate" in p for p in gen.validate(good(), REQUEST, CONCEPTS, [{"prompt": STEM}])))
        hard = dict(REQUEST, difficulty="hard")
        self.assertTrue(any("hard items" in p for p in gen.validate(good(selection_explanation="", prompt=STEM.replace("BEST", "best")), hard, CONCEPTS, [])))

    def test_rejected_output_is_not_cached_and_review_gate(self):
        s = self.service([good(correct_answer=7)])
        self.assertEqual(s.request(REQUEST, CONCEPTS, [], NOW)["status"], "rejected")
        self.assertEqual(s.load_cache(), [])
        s = self.service([good()])
        item = s.request(REQUEST, CONCEPTS, [], NOW)["item"]

        @dataclass
        class C:
            question_id: str
            concept_id: str
            difficulty: str
            prompt: str
            content_review: dict
            purpose: str = "assessment"

        @dataclass
        class Dec:
            concept_id: str = "4.5-C02"
            difficulty: str = "medium"
            new_scenario: bool = True

        cached = lambda: [C(i["question_id"], i["concept_id"], i["difficulty"], i["prompt"], i["content_review"]) for i in s.load_cache()]
        self.assertEqual(sourcing.choose(Dec(), [], [], NOW, cache=cached()).source, "none", "unreviewed items are never served")
        self.assertTrue(s.mark_reviewed(item["question_id"], "independent reviewer", True))
        choice = sourcing.choose(Dec(), [], [], NOW, cache=cached())
        self.assertEqual((choice.source, choice.provisional), ("cache", True), "reviewed generated items stay provisional")


if __name__ == "__main__":
    unittest.main()


class GenerationHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def cfg_file(self, data):
        p = self.d / "gen.json"
        p.write_text(json.dumps(data))
        p.chmod(0o600)
        return str(p)

    def test_config_is_strictly_typed(self):
        for bad in ({"enabled": "false"}, {"enabled": True, "retries": 9}, {"enabled": True, "max_per_day": -1},
                    {"enabled": True, "apiKey": "x"}, {"enabled": True, "api_key_env": "sk-123abc"}, {"bogus": 1}):
            with self.assertRaises(ValueError, msg=bad):
                gen.GenerationConfig.load(self.cfg_file(bad))
        ok = gen.GenerationConfig.load(self.cfg_file({"enabled": True, "provider": "m:f", "api_key_env": "MY_KEY"}))
        self.assertTrue(ok.enabled)

    def service(self, responses, **cfg):
        config = gen.GenerationConfig(enabled=True, provider="fake:fake", model="m", timeout_seconds=1, **cfg)
        return gen.GenerationService(config, gen.FakeProvider(responses), usage_path=self.d / "u.json",
                                     cache_path=self.d / "c.json")

    def test_sourcing_request_is_accepted_and_malformed_output_rejected(self):
        @dataclass
        class Dec:
            concept_id: str = "4.5-C02"
            difficulty: str = "medium"
            new_scenario: bool = True
        req = sourcing.choose(Dec(), [], [], NOW, settings=sourcing.SourcingSettings(generation_enabled=True)).generation_request
        self.assertEqual(self.service([good()]).request(req, CONCEPTS, [], NOW)["status"], "stored")
        for bad in (good(options=[["a"], ["b"], ["c"], ["d"]]), good(prompt=123), "not json"):
            r = self.service([bad]).request(REQUEST, CONCEPTS, [], NOW)
            self.assertEqual(r["status"], "rejected", bad)

    def test_usage_fails_closed_and_retries_are_charged(self):
        s = self.service([RuntimeError("e1"), RuntimeError("e2"), good()], retries=2, max_per_day=2)
        r = s.request(REQUEST, CONCEPTS, [], NOW)
        self.assertEqual(r["status"], "refused", "third paid call exceeds the daily budget of 2")
        (self.d / "u.json").write_text("{corrupt")
        self.assertIn("fail closed", self.service([good()]).request(REQUEST, CONCEPTS, [], NOW)["reason"])

    def test_provider_failures_never_raise_and_keys_are_redacted(self):
        import os
        os.environ["SPE_TEST_KEY"] = "sk-SECRET-123"
        try:
            config = gen.GenerationConfig(enabled=True, provider="no_such_module:factory", api_key_env="SPE_TEST_KEY")
            r = gen.GenerationService(config, None, usage_path=self.d / "u.json", cache_path=self.d / "c.json").request(REQUEST, CONCEPTS, [], NOW)
            self.assertEqual(r["status"], "failed")
            s = gen.GenerationService(gen.GenerationConfig(enabled=True, model="m", api_key_env="SPE_TEST_KEY"),
                                      gen.FakeProvider([RuntimeError("bad url ?key=sk-SECRET-123")]),
                                      usage_path=self.d / "u.json", cache_path=self.d / "c.json")
            r = s.request(REQUEST, CONCEPTS, [], NOW)
            self.assertNotIn("sk-SECRET-123", r["reason"])
        finally:
            del os.environ["SPE_TEST_KEY"]

    def test_minor_hardening(self):
        (self.d / "u.json").write_text("[1]")
        self.assertIn("fail closed", self.service([good()]).request(REQUEST, CONCEPTS, [], NOW)["reason"])
        with self.assertRaises(ValueError):
            gen.GenerationConfig.load(self.cfg_file([]))
        (self.d / "u.json").unlink()
        self.assertEqual(self.service([None]).request(REQUEST, CONCEPTS, [], NOW)["reason"], "provider returned no output")
        s = self.service([good()])
        qid = s.request(REQUEST, CONCEPTS, [], NOW + timedelta(days=1))["item"]["question_id"]
        with self.assertRaises(ValueError):
            s.mark_reviewed(qid, " M ", True)

    def test_review_gate_rules(self):
        s = self.service([good()])
        qid = s.request(REQUEST, CONCEPTS, [], NOW)["item"]["question_id"]
        with self.assertRaises(ValueError):
            s.mark_reviewed(qid, "m", True)  # the generating model cannot review itself
        self.assertTrue(s.mark_reviewed(qid, "human reviewer", False))
        self.assertFalse(s.mark_reviewed(qid, "human reviewer", True), "rejected items cannot be re-approved")
        self.assertEqual(gen.stable_id(good()), gen.stable_id(good(options=list(reversed(good()["options"])))))

    def test_generated_and_provisional_attempts_never_build_evidence(self):
        from security_plus_engine import learning, readiness
        from security_plus_engine.main import QUESTIONS
        cid = QUESTIONS[0].concept_id
        history = [{"question_id": "G-abc", "concept_id": cid, "correct": True, "confidence": "sure",
                    "timestamp": (NOW - timedelta(days=d)).isoformat()} for d in (3, 1)]
        self.assertEqual(learning.learning_state(history, {cid}, NOW, {}, context=_ctx(history, NOW)), {})
        draft, _ = unreviewed_fixture.install(self)
        hist = [{"question_id": draft.question_id, "concept_id": draft.concept_id, "correct": True, "confidence": "sure",
                 "timestamp": NOW.isoformat()}]
        self.assertNotIn("unseen", readiness.mcq_evidence(QUESTIONS, hist, NOW + timedelta(minutes=1)))

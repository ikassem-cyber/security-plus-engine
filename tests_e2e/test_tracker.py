"""Real-browser check of the Readiness Tracker page (readiness_tracker.py, issue #2): seeded valid evidence and a weak
miss are shown, the concept drill-down works, a short mock's exclusion reason is visible, no readiness/pass claim
appears, the benchmark form records one result with the keyboard, and no history file changes. Own server, own
temporary SPE_DATA_DIR."""
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone

from tests_e2e import support
from tests_e2e.support import BrowserCase, expect

FORBIDDEN = re.compile(r"exam[- ]ready\b|\byou are ready\b|\bwill pass\b|guarantee|\b750\b", re.I)


class ReadinessTrackerPage(BrowserCase):
    @classmethod
    def prepare_data(cls):
        super().prepare_data()
        main, _ = support.engine(cls.data_dir)
        from security_plus_engine import curriculum, history, mastery, evidence
        from collections import defaultdict
        reviewed = [x for x in main.QUESTIONS if x.purpose == "assessment" and not getattr(x, "retired", False)
                    and (x.content_review or {}).get("status") == "independent_agent_reviewed"]
        units = evidence.unit_map(main.QUESTIONS)
        policy = mastery.load_policy()
        groups = defaultdict(lambda: defaultdict(list))
        for q in reviewed:
            groups[(q.concept_id, mastery.dimension_for(q, policy))][units[q.question_id]].append(q)
        key = next(k for k in sorted(groups) if len(groups[k]) >= 2)
        a, b = [groups[key][u][0] for u in sorted(groups[key])[:2]]
        weak = next(q for q in reviewed if q.concept_id != a.concept_id)
        now = datetime.now(timezone.utc)

        def rec(q, days, correct, n):
            r = history.create_attempt_record(q, q.correct_answer if correct else q.correct_answer % len(q.options) + 1,
                                              correct, "sure", timestamp=(now - timedelta(days=days)).isoformat())
            r.update(attempt_id=f"seed-tracker-{n}", interface="web")
            return r
        (cls.data_dir / "study_history.json").write_text(json.dumps(
            [rec(a, 6, True, 1), rec(b, 2, True, 2), rec(weak, 2, False, 3)], indent=2), encoding="utf-8")
        items = [{"kind": "mcq", "id": q.question_id, "domain": q.domain, "points": 1, "max": 1, "correct": True,
                  "chosen": q.correct_answer, "confidence": "sure"} for q in reviewed[-30:]]
        submitted = now - timedelta(days=1)
        mock = {"record_type": "mock_exam", "submitted_at": submitted.isoformat(),
                "started_at": (submitted - timedelta(minutes=30)).isoformat(), "minutes_used": 30.0, "seed": 1,
                "overall": {"percent": 100.0, "items": 30}, "unseen": {"percent": 100}, "unanswered": 0,
                "items": items}
        (cls.data_dir / "mock_exam_history.json").write_text(json.dumps([mock], indent=2), encoding="utf-8")
        bp = curriculum.load_blueprint()
        cls.concept, cls.weak_concept = a.concept_id, weak.concept_id
        cls.objective_label = f"{a.objective_id} {bp[a.objective_id]['title']}"
        cls.concept_label = f"{a.concept_id} {bp[a.objective_id]['concepts'][a.concept_id]}"

    def files(self):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.data_dir.iterdir())
                if p.is_file() and not p.name.startswith(".")}

    def test_tracker_page_shows_evidence_reasons_and_records_a_benchmark(self):
        before = self.files()
        self.open_app()
        self.go("Readiness Tracker")
        self.no_exception()
        expect(self.main.get_by_role("heading", name=re.compile(r"^Overall status: "))).to_be_visible()
        expect(self.main.get_by_role("heading", name="Coverage across all 28 objectives")).to_be_visible()
        expect(self.main.get_by_role("heading", name="Attempts vs valid evidence")).to_be_visible()
        expect(self.main.get_by_text(self.weak_concept, exact=True).first).to_be_visible()
        expect(self.main.get_by_text(re.compile(r"not full length")).first).to_be_visible()
        self.pick_select("Objective", self.objective_label)
        self.pick_select("Concept", self.concept_label)
        expect(self.main.get_by_text(re.compile(rf"{re.escape(self.concept)} .*supported: yes")).first).to_be_visible()
        self.assertIsNone(FORBIDDEN.search(self.main.inner_text()), "no readiness, pass or scaled-score claim")
        self.shot("tracker-default")
        self.assertEqual(self.files(), before, "viewing the tracker writes nothing")

        provider = self.main.get_by_label("Provider (e.g. the practice-exam vendor)")
        provider.focus()
        self.page.keyboard.type("Vendor E2E")
        self.page.keyboard.press("Tab")
        focused = self.page.evaluate("document.activeElement ? document.activeElement.tagName : ''")
        self.assertNotIn(focused, ("", "BODY"), "keyboard focus moves on to the next form field")
        self.page.keyboard.press("Escape")
        score = self.main.get_by_label("Total score (percent, or correct/total such as 70/90)")
        score.focus()
        self.page.keyboard.type("70/90")
        self.click_button("Record benchmark result")
        self.wait_idle()
        expect(self.main.get_by_text("Benchmark result recorded.")).to_be_visible()
        expect(self.main.get_by_text(re.compile(r"^Vendor E2E")).first).to_be_visible()
        self.no_exception()
        stored = json.loads((self.data_dir / "external_benchmarks.json").read_text(encoding="utf-8"))
        self.assertEqual([(r["provider"], r["score_percent"]) for r in stored], [("Vendor E2E", 77.8)])
        after = self.files()
        self.assertEqual({k: v for k, v in after.items() if k in before}, before, "history files untouched")
        self.shot("tracker-benchmark")
        self.assert_clean()

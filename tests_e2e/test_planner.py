"""Real-browser check of the Study Planner page (planner.py): a seeded overdue miss is planned first, the daily-time
input changes the plan, and the page never writes learner files. Own server, own temporary SPE_DATA_DIR."""
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone

from tests_e2e import support
from tests_e2e.support import BrowserCase, expect


class StudyPlannerPage(BrowserCase):
    @classmethod
    def prepare_data(cls):
        super().prepare_data()
        main, _ = support.engine(cls.data_dir)
        from security_plus_engine import history
        q = next(x for x in main.QUESTIONS if x.purpose == "assessment" and not getattr(x, "retired", False)
                 and (x.content_review or {}).get("status") == "independent_agent_reviewed")
        old = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
        rec = history.create_attempt_record(q, q.correct_answer % len(q.options) + 1, False, "sure", timestamp=old)
        rec.update(attempt_id="seed-planner-miss", interface="web")
        cls.seed_qid = q.question_id
        (cls.data_dir / "study_history.json").write_text(json.dumps([rec], indent=2), encoding="utf-8")

    def files(self):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.data_dir.iterdir())
                if p.is_file()}

    def test_planner_page_plans_reviews_first_and_is_read_only(self):
        before = self.files()
        self.open_app()
        self.go("Study Planner")
        self.no_exception()
        expect(self.main.get_by_text(re.compile(r"^Advisory only: this plan"))).to_be_visible()
        expect(self.main.get_by_role("heading", name=re.compile(r"^1\. Overdue spaced reviews"))).to_be_visible()
        expect(self.main.get_by_role("heading", name=re.compile(r"^2\. Weak-concept remediation"))).to_be_visible()
        expect(self.main.get_by_role("heading", name=re.compile(r"^3\. New material"))).to_be_visible()
        expect(self.main.get_by_role("heading", name="Calendar to the exam")).to_be_visible()
        expect(self.main.get_by_text(self.seed_qid, exact=True).first).to_be_visible()
        expect(self.main.get_by_role("heading", name=re.compile(r"day\(s\) to the exam on 2027-01-11"))).to_be_visible()
        self.shot("planner-default")
        minutes = self.main.get_by_label("Study time available per day (minutes)")
        minutes.fill("15")
        minutes.press("Enter")
        self.wait_idle()
        expect(self.main.get_by_text(re.compile(r"^Not enough time: at 15 min/day")).first).to_be_visible()
        expect(self.main.get_by_text(re.compile(r"of 15 minutes planned"))).to_be_visible()
        self.shot("planner-15-minutes")
        self.no_exception()
        self.assertEqual(self.files(), before, "the planner never writes learner files")
        self.assert_clean()

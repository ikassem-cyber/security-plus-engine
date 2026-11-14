"""Real-browser learner journey (Chromium, real clicks/typing) against one running app with an EMPTY data dir.

Ordered tests share one Streamlit session (shared_page): first launch -> navigation -> adaptive session (confidence
before reveal, explanations, difficulty up/down/stable) -> PBQ (complete, partial, invalid) -> Dashboard/Progress
update -> refresh -> keyboard/labels. Uses an external server when tools/run_e2e.sh exports SPE_E2E_URL and
SPE_E2E_DATA_DIR, otherwise starts a private one.
"""
import json
import os
import re
import unittest
from pathlib import Path

from tests_e2e import support
from tests_e2e.support import BrowserCase, expect, snippet

GLYPHS = ("✅", "❌", "⚠", "✓", "✗")  # BR-05: these render as empty boxes without an emoji font
TIERS = ["easy", "medium", "hard"]
TIER_OF = {"foundational": "easy", "easy": "easy", "medium": "medium", "hard": "hard"}
CONF_INDEX = {"sure": 0, "unsure": 1, "guess": 2}  # order of ws.CONFIDENCE_LABELS on the page
CONF_LABEL = re.compile(r"^How confident are you\?")
DECISION = re.compile(r"(easy|medium|hard)-(correct|incorrect)-(sure|unsure|guess):.*?Next: (\w+) on (\S+) at "
                      r"(easy|medium|hard)", re.S)


class _External:
    url = os.environ.get("SPE_E2E_URL")
    data_dir = Path(os.environ["SPE_E2E_DATA_DIR"]) if os.environ.get("SPE_E2E_DATA_DIR") else None


class LearnerJourney(BrowserCase):
    shared_page = True

    @classmethod
    def prepare_data(cls):
        if _External.url and _External.data_dir:
            cls.data_dir = _External.data_dir
            cls.server = type("ExternalServer", (), {"url": _External.url.rstrip("/") + "/",
                                                     "data_dir": _External.data_dir})()
            cls.own_server = False
        else:
            super().prepare_data()
        cls.main_mod, cls.pbq_mod = support.engine(cls.data_dir)
        cls.bank = {q.question_id: q for q in cls.main_mod.QUESTIONS}
        cls.decisions = []  # (qid, tier, outcome, confidence, action, concept, target, next_qid)

    # --- helpers ------------------------------------------------------------------------------------------------

    def history(self, name="study_history.json"):
        path = self.data_dir / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

    def metric(self, label):
        box = self.main.locator('[data-testid="stMetric"]').filter(has_text=label)
        return box.locator('[data-testid="stMetricValue"]').inner_text().strip()

    def current_qid(self):
        caption = self.main.get_by_text(re.compile(r"^Q\d{4} · Objective")).first
        expect(caption).to_be_visible()
        return caption.inner_text().split(" ")[0]

    def answer(self, correct, confidence):
        qid = self.current_qid()
        q = self.bank[qid]
        idx = q.correct_answer - 1 if correct else q.correct_answer % len(q.options)  # a wrong option
        self.pick_radio("Your answer", idx)
        self.pick_radio(CONF_LABEL, CONF_INDEX[confidence])
        self.click_button("Submit answer")
        info = self.main.locator('[data-testid="stAlert"]').filter(has_text="Next step:")
        expect(info).to_be_visible()
        self.wait_idle()
        text = info.inner_text()
        m = DECISION.search(text)
        self.assertIsNotNone(m, f"no decision found in next-step text: {text[:400]}")
        tier, outcome, conf, action, concept, target = m.groups()
        self.assertEqual((tier, outcome, conf), (TIER_OF[q.difficulty], "correct" if correct else "incorrect", confidence))
        row = {"qid": qid, "concept": q.concept_id, "tier": tier, "outcome": outcome, "confidence": conf,
               "action": action, "target_concept": concept, "target": target, "text": text}
        type(self).decisions.append(row)
        return row

    def continue_(self):
        before = self.decisions[-1]["qid"]  # the reveal view shows the prompt but not the ID caption
        self.click_button("Continue")
        expect(self.main.get_by_role("button", name="Submit answer")).to_be_visible()
        self.wait_idle()
        after = self.current_qid()
        self.decisions[-1]["next_qid"] = after
        return before, after

    # --- 1 first launch -------------------------------------------------------------------------------------------

    def test_01_first_launch_empty_data(self):
        self.assertEqual(self.history(), [], "data dir must start empty")
        self.open_app()
        # owner 2026-11-12: with the Study Release on (default) the app opens on Study, a reliable page
        expect(self.main.get_by_text("Learning outcomes")).to_be_visible()
        self.go("Dashboard")
        expect(self.main.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
        self.assertEqual(self.metric("Answers saved"), "0")
        self.assertEqual(self.metric("Reviews due now"), "0")
        expect(self.main.get_by_text("No answers saved yet.")).to_be_visible()
        expect(self.sidebar.get_by_text(str(self.data_dir.resolve() / "study_history.json"))).to_be_visible()
        self.no_exception()
        self.shot("01-first-launch-dashboard")
        self.go("Spaced Review")
        self.click_button("Start")
        expect(self.main.get_by_text("No reviews are due. Answer some questions first.")).to_be_visible()
        self.go("Today")
        self.no_exception()
        self.shot("01-first-launch-today")
        self.assertFalse((self.data_dir / "study_history.json").exists(), "browsing must not create history")
        self.assert_clean()

    # --- 2 navigation ---------------------------------------------------------------------------------------------

    def test_02_navigate_all_pages(self):
        for n, name in enumerate(support.PAGES, 1):
            with self.subTest(page=name):
                self.go(name)
                self.no_exception()
                expect(self.main.locator('[data-testid="stAlertContentError"]')).to_have_count(0)
                self.shot(f"02-page-{n:02d}-{name.lower().replace(' ', '-')}")
        self.assert_clean()

    # --- 3-7 adaptive session, confidence gate, explanations ------------------------------------------------------

    def test_03_adaptive_start_and_confidence_gate(self):
        self.go("Adaptive Session")
        self.pick_select("Objective", "1.1")
        self.click_button("Start adaptive session")
        expect(self.main.get_by_role("button", name="Submit answer")).to_be_visible()
        self.wait_idle()
        expect(self.main.get_by_text(re.compile(r"^Why this question:"))).to_be_visible()
        q = self.bank[self.current_qid()]
        hidden = [snippet(q.explanation)] + [snippet(e) for e in q.option_explanations]
        hidden = [h for h in hidden if h]
        self.assertGreaterEqual(len(hidden), 3, "need distinctive explanation text to check")

        def assert_not_revealed():
            html = self.page.content()
            for text in hidden:
                self.assertNotIn(text, html, "explanation present in the DOM before submission")
            self.assertNotIn("Every option:", html)
            self.assertNotIn("Next step:", html)
        assert_not_revealed()
        self.shot("03-adaptive-before-submit")
        # answer chosen, confidence NOT chosen -> nothing revealed, nothing saved
        self.pick_radio("Your answer", q.correct_answer - 1)
        self.click_button("Submit answer")
        expect(self.main.get_by_text("Choose an answer and a confidence rating first. Nothing has been revealed or "
                                     "saved.")).to_be_visible()
        self.wait_idle()
        assert_not_revealed()
        self.assertEqual(self.history(), [], "an attempt without confidence must not be saved")
        self.shot("05-confidence-required-warning")
        self.assert_clean()

    def test_04_submit_correct_shows_all_explanations(self):
        q = self.bank[self.current_qid()]
        row = self.answer(correct=True, confidence="sure")
        expect(self.main.get_by_text("Correct!", exact=True)).to_be_visible()
        body = self.main.inner_text()
        self.assertIn(snippet(q.explanation), body, "correct-answer explanation not shown")
        for n, reason in enumerate(q.option_explanations, 1):
            s = snippet(reason, minimum=10)
            if s:
                self.assertIn(s, body, f"explanation for option {n} not shown")
        expect(self.main.get_by_text("(your answer)")).to_have_count(1)
        # BR-05: option status is a word (plus colour), visible without any glyph font
        expect(self.main.get_by_text("[Correct]", exact=True)).to_have_count(1)
        expect(self.main.get_by_text("[Wrong]", exact=True)).to_have_count(len(q.options) - 1)
        self.assertEqual([g for g in GLYPHS if g in body], [], "glyph status markers in the feedback")
        saved = self.history()
        self.assertEqual(len(saved), 1)
        self.assertEqual((saved[0]["question_id"], saved[0]["confidence"], saved[0]["correct"]), (q.question_id, "sure", True))
        self.shot("06-correct-answer-explanations")
        self.assertEqual(row["outcome"], "correct")
        self.assert_clean()

    # --- 8-10 difficulty -------------------------------------------------------------------------------------------

    def test_08_difficulty_up_after_sure_correct_streak(self):
        first = self.decisions[-1]
        self.continue_()
        second = self.answer(correct=True, confidence="sure")
        for row in (first, second):
            self.assertIn(row["action"], {"advance", "confirm_transfer", "move_on"}, row["text"][:300])
            want = TIERS[min(TIERS.index(row["tier"]) + 1, 2)]
            self.assertEqual(row["target"], want, f"sure-correct at {row['tier']} should target {want}: {row['text'][:300]}")
        self.shot("08-difficulty-up")
        self.assert_clean()

    def test_09_difficulty_down_after_repeated_misses(self):
        self.continue_()
        miss1 = self.answer(correct=False, confidence="unsure")
        expect(self.main.get_by_text(re.compile(r"^Not quite\. The best answer is \d"))).to_be_visible()
        q = self.bank[miss1["qid"]]
        body = self.main.inner_text()
        self.assertIn(snippet(q.explanation), body)
        for reason in q.option_explanations:  # 7: every incorrect option explained after a miss too
            s = snippet(reason, minimum=10)
            if s:
                self.assertIn(s, body)
        self.shot("07-incorrect-answer-explanations")
        self.assertLessEqual(TIERS.index(miss1["target"]), TIERS.index(miss1["tier"]), miss1["text"][:300])
        self.continue_()
        miss2 = self.answer(correct=False, confidence="unsure")
        self.assertLessEqual(TIERS.index(miss2["target"]), TIERS.index(miss2["tier"]), miss2["text"][:300])
        if (miss1["concept"], miss1["tier"]) == (miss2["concept"], miss2["tier"]):
            self.assertIn("repeated_failure: 2 misses in a row", miss2["text"])
            if miss2["tier"] != "easy":
                self.assertEqual(TIERS.index(miss2["target"]), TIERS.index(miss2["tier"]) - 1, miss2["text"][:300])
                _, nxt = self.continue_()
                self.assertEqual(TIER_OF[self.bank[nxt].difficulty], miss2["target"],
                                 "the next question served is not at the stepped-down difficulty")
        else:
            self.skipTest("misses landed on different concepts; repeated-failure rule not exercised")
        self.shot("09-difficulty-down")
        self.assert_clean()

    def test_10_difficulty_stable_when_correct_but_unsure(self):
        if not self.main.get_by_role("button", name="Submit answer").is_visible():
            self.continue_()
        row = self.answer(correct=True, confidence="unsure")
        self.assertEqual(row["action"], "confirm", row["text"][:300])
        self.assertEqual(row["target"], row["tier"], "correct-but-unsure must keep the same difficulty")
        self.shot("10-difficulty-stable")
        self.assert_clean()

    # --- 11-12 PBQ --------------------------------------------------------------------------------------------------

    def _pbq(self):
        item = next(p for p in self.pbq_mod.load_pbqs() if p["pbq_id"] == "PBQ-0001")
        return item, {t["task_id"]: t for t in item["tasks"]}

    def _multiselect(self, labels):
        """BR-02: ONE real mouse click opens the PBQ multiselect once it is on screen (no typing, no keyboard).
        The box is scrolled into view first and the page left to settle: Playwright otherwise scrolls DURING the
        click, and react-aria closes a popover on scroll, which looked like "a click does not open the list"."""
        box = self.main.get_by_role("combobox", name="Select every applicable option")
        for label in labels:
            box.scroll_into_view_if_needed()
            self.wait_idle()
            expect(box).to_be_in_viewport()
            box.click()
            option = self.page.get_by_role("option", name=label, exact=True)
            expect(option).to_be_visible()  # opened by the single click
            option.click()
            self.wait_idle()
            self.page.keyboard.press("Escape")
            self.wait_idle()
        tags = self.main.locator('[data-testid="stMultiSelect"]').first.inner_text()
        for label in labels:
            self.assertIn(label, tags, "selected option not shown as a tag")

    def _rules(self, text):
        area = self.main.get_by_label("Rules (top to bottom)")
        area.fill(text)
        area.press("Control+Enter")
        self.wait_idle()

    def _confidence_pbq(self):
        self.pick_radio("Confidence (required before grading)", 0)
        self.wait_idle()

    def test_11_pbq_complete_full_credit(self):
        item, tasks = self._pbq()
        self.go("PBQ Practice")
        expect(self.main.get_by_role("combobox", name="PBQ")).to_have_value(re.compile(r"^PBQ-0001 "))
        self._multiselect([c["label"] for c in tasks["T1"]["choices"] if c["id"] in tasks["T1"]["solution"]])
        fields = list(tasks["T2"]["columns"])  # action then the match fields, as the page caption lists them
        self._rules("\n".join(" ".join(r[f] for f in fields) for r in tasks["T2"]["reference_solution"]))
        self._confidence_pbq()
        self.shot("11-pbq-filled")
        self.click_button("Submit PBQ")
        total = sum(t["points"] for t in item["tasks"])
        expect(self.main.get_by_role("heading", name=f"Score {total}/{total} (100%)")).to_be_visible()
        expect(self.main.get_by_text(re.compile(r"^Debrief:"))).to_be_visible()
        self.assertEqual(len(self.history("pbq_history.json")), 1)
        body = self.main.inner_text()
        self.assertIn("[Correct]", body)
        self.assertEqual([g for g in GLYPHS if g in body], [], "BR-05: glyph status markers in the PBQ result")
        self.shot("11-pbq-graded-full")
        self.assert_clean()

    def test_12_pbq_blank_invalid_and_partial(self):
        item, tasks = self._pbq()
        self.click_button("Try again (new attempt)")
        expect(self.main.get_by_role("button", name="Submit PBQ")).to_be_visible()
        self.wait_idle()
        # WA-01: T1 answered, T2 blank -> explicit confirmation required; nothing saved without it
        self._multiselect([c["label"] for c in tasks["T1"]["choices"] if c["id"] in tasks["T1"]["solution"]])
        self._confidence_pbq()
        expect(self.main.get_by_text(re.compile(r"I understand T2 is blank or incomplete"))).to_be_visible()
        self.click_button("Submit PBQ")
        expect(self.main.get_by_text(re.compile(r"Task\(s\) T2 are blank or incomplete"))).to_be_visible()
        self.assertEqual(len(self.history("pbq_history.json")), 1, "WA-01: unconfirmed partial PBQ was saved")
        self.shot("12-wa01-blank-confirmation")
        # WA-02: malformed rule line rejected before grading and not saved
        self._rules("allow internet web_server\nallow internet nowhere https")
        expect(self.main.get_by_text(re.compile(r"T2: fix these rule lines"))).to_be_visible()
        self.click_button("Submit PBQ")
        expect(self.main.get_by_text("Some rule lines are invalid (see above). Nothing has been graded or saved.")).to_be_visible()
        self.assertEqual(len(self.history("pbq_history.json")), 1, "WA-02: malformed rules were saved")
        self.shot("12-wa02-malformed-rules")
        # partial credit: two valid but incomplete rules
        fields = list(tasks["T2"]["columns"])  # action then the match fields, as the page caption lists them
        self._rules("\n".join(" ".join(r[f] for f in fields) for r in tasks["T2"]["reference_solution"][:2]))
        expect(self.main.get_by_text(re.compile(r"T2: fix these rule lines"))).to_have_count(0)
        self.click_button("Submit PBQ")
        heading = self.main.get_by_role("heading", name=re.compile(r"^Score "))
        expect(heading).to_be_visible()
        m = re.match(r"Score ([\d.]+)/([\d.]+)", heading.inner_text())
        score, top = float(m.group(1)), float(m.group(2))
        self.assertTrue(0 < score < top, f"expected partial credit, got {score}/{top}")
        saved = self.history("pbq_history.json")
        self.assertEqual(len(saved), 2)
        self.shot("12-pbq-partial-credit")
        self.assert_clean()

    # --- 14 dashboard / progress update; 16 refresh -------------------------------------------------------------

    def test_14_dashboard_and_progress_update(self):
        saved = self.history()
        self.assertGreaterEqual(len(saved), 5)
        self.go("Dashboard")
        self.assertEqual(self.metric("Answers saved"), str(len(saved)))
        expect(self.main.get_by_text("No answers saved yet.")).to_have_count(0)
        self.shot("14-dashboard-after-answers")
        self.go("Progress Analytics")
        sure = [r for r in saved if r["confidence"] == "sure"]
        unsure = [r for r in saved if r["confidence"] == "unsure"]
        text = (f"Sure {sum(r['correct'] for r in sure)}/{len(sure)}", f"Unsure {sum(r['correct'] for r in unsure)}/{len(unsure)}")
        for t in text:
            expect(self.main.get_by_text(re.compile(r"^Confidence calibration"))).to_contain_text(t)
        self.shot("14-progress-after-answers")
        self.assert_clean()

    def test_16_browser_refresh_keeps_progress(self):
        saved = len(self.history())
        self.page.reload()
        expect(self.sidebar.get_by_role("heading", name="Security+ SY0-701")).to_be_visible()
        self.wait_idle()
        self.go("Dashboard")
        self.assertEqual(self.metric("Answers saved"), str(saved))
        self.go("PBQ Practice")  # past PBQ attempts are on disk; the page itself starts a fresh attempt
        self.assertEqual(len(self.history("pbq_history.json")), 2)
        self.go("Readiness")
        expect(self.main.get_by_text(re.compile(r"^PBQs: 1 distinct attempted"))).to_be_visible()
        self.shot("16-after-refresh")
        self.assert_clean()

    def test_17_objective_mastery_reports_unreachable_concepts(self):
        """AC-02: concepts the reviewed bank cannot demonstrate are labelled as a content gap, per dimension."""
        self.go("Objective Mastery")
        expect(self.main.locator('[data-testid="stTable"] th').filter(has_text="cannot be demonstrated yet").first
               ).to_be_visible()
        expect(self.main.get_by_text(re.compile(r"not a sign that you are weak"))).to_be_visible()
        box = self.main.get_by_role("combobox", name="Concept detail for objective")
        box.scroll_into_view_if_needed()
        self.wait_idle()
        box.click()
        # 4.5-C01 had an unreachable dimension while levels came from the labels. With the reviewed evidence levels
        # installed (policy v6) every concept may be reachable: then the row must NOT claim a content gap.
        from security_plus_engine import main, mastery
        reach = mastery.reachability(main.QUESTIONS)
        gaps = sorted(c for c, r in reach.items() for d in mastery.CORE
                      if isinstance(r.get(d), dict) and not r[d].get("reachable", True) and not r[d].get("not_applicable"))
        cid = gaps[0] if gaps else "4.5-C01"
        objective = cid.split("-")[0]
        box.press_sequentially(objective)  # the 28-item list is virtualised; filter so the option is rendered
        self.page.get_by_role("option", name=objective, exact=True).click()
        self.wait_idle()
        row = self.main.locator('[data-testid="stTable"] tr').filter(has_text=cid)
        if gaps:
            expect(row).to_contain_text("Cannot be demonstrated yet: not enough reviewed questions")
        else:
            expect(row).to_be_visible()
            expect(row).not_to_contain_text("Cannot be demonstrated yet")
        self.no_exception()
        self.shot("17-objective-mastery-unreachable")
        self.assert_clean()

    # --- 19 keyboard and labels --------------------------------------------------------------------------------------

    def test_19_keyboard_focus_and_labels(self):
        self.go("Adaptive Session")
        if self.main.get_by_role("button", name="End session").count():
            self.main.get_by_role("button", name="End session").first.click()
        expect(self.main.get_by_role("button", name="Start adaptive session")).to_be_visible()
        self.click_button("Start adaptive session")
        expect(self.main.get_by_role("button", name="Submit answer")).to_be_visible()
        self.wait_idle()
        self.assertGreaterEqual(self.main.get_by_role("heading", level=2).count(), 1, "page has no h2 heading")
        self.assertGreaterEqual(self.page.get_by_role("heading", level=1).count(), 1, "page has no h1 heading")
        reached, unfocused = set(), []
        self.page.evaluate("() => document.activeElement && document.activeElement.blur()")
        for _ in range(80):
            self.page.keyboard.press("Tab")
            info = self.page.evaluate("""() => {
                const e = document.activeElement; if (!e || e === document.body) return null;
                const main = document.querySelector('[data-testid="stMain"]');
                const group = e.closest('[role="radiogroup"]');
                const target = e.closest('label') || e;
                const cs = getComputedStyle(e), ts = getComputedStyle(target);
                const ring = [cs, ts].some(s => (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0)
                                             || (s.boxShadow && s.boxShadow !== 'none'));
                return {inMain: !!(main && main.contains(e)), tag: e.tagName, type: e.type || '',
                        name: e.getAttribute('aria-label') || (group && group.getAttribute('aria-label')) || e.innerText || '',
                        ring: ring || e.matches(':focus-visible') && ring};
            }""")
            if not info or not info["inMain"]:
                continue
            key = ("radio:" + info["name"][:20]) if info["type"] == "radio" else f"{info['tag']}:{info['name'][:30]}"
            reached.add(key)
            if not info["ring"] and info["tag"] in {"INPUT", "BUTTON", "TEXTAREA", "SELECT", "A", "SECTION"}:
                unfocused.append(key)  # BR-03: the focusable main SECTION must show a focus ring too
        names = " | ".join(sorted(reached))
        for want in ("radio:Your answer", "radio:How confident", "BUTTON:Submit answer"):
            self.assertTrue(any(k.startswith(want) for k in reached), f"Tab never reached {want}; reached {names}")
        type(self).focus_report = {"reached": sorted(reached), "no_visible_ring": sorted(set(unfocused))}
        unlabeled = self.page.evaluate("""() => [...document.querySelectorAll(
              '[data-testid="stMain"] input:not([type=hidden]), [data-testid="stMain"] textarea, [data-testid="stMain"] [role=combobox], [data-testid="stMain"] button, [data-testid="stSidebar"] input')]
            .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 || e.type === 'radio'; })
            .filter(e => !(e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || (e.labels && e.labels.length
                           && [...e.labels].some(l => l.innerText.trim())) || e.closest('[role=radiogroup][aria-label]')
                           || (e.tagName === 'BUTTON' && e.innerText.trim())))
            .map(e => e.outerHTML.slice(0, 160))""")
        support.ARTIFACTS.joinpath("logs").mkdir(parents=True, exist_ok=True)
        support.ARTIFACTS.joinpath("logs", "a11y-focus.json").write_text(
            json.dumps({**self.focus_report, "unlabeled_controls": unlabeled}, indent=2), encoding="utf-8")
        self.shot("19-keyboard-focus")
        self.assertEqual(unlabeled, [], "controls without an accessible name")
        self.assertEqual(sorted(set(unfocused)), [], "focused controls without a visible focus indicator")
        self.assert_clean()

    @classmethod
    def tearDownClass(cls):
        support.ARTIFACTS.joinpath("logs").mkdir(parents=True, exist_ok=True)
        support.ARTIFACTS.joinpath("logs", "adaptive-decisions.json").write_text(
            json.dumps([{k: v for k, v in d.items() if k != "text"} | {"text": d["text"][:600]} for d in cls.decisions],
                       indent=2), encoding="utf-8")
        super().tearDownClass()


if __name__ == "__main__":
    unittest.main()

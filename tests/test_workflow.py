"""Guided study workflow: sequencing, scoring, remediation, selection, persistence, resume."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from security_plus_engine import curriculum, study, workflow
from security_plus_engine.main import QUESTIONS, main as cli_main, run_quiz

BANK = {q.question_id: q for q in QUESTIONS}


def args(**overrides):
    values = dict(adaptive=False, limit=None, objective=None, lessons=False, lesson=None, exercise=None,
                  coverage=None, study=None)
    values.update(overrides)
    return SimpleNamespace(**values)


def right(session):
    """1-based displayed choice that is correct for the current question."""
    view = session.current()
    q = BANK[view["question_id"]]
    return view["display_order"].index(q.correct_answer - 1) + 1


def wrong(session):
    return 1 if right(session) != 1 else 2


class TestSequencingAndScoring(unittest.TestCase):
    def setUp(self):
        self.module = curriculum.load_module("1.1")
        self.session = workflow.StudySession(self.module, BANK)

    def test_full_path_order(self):
        s = self.session
        phases = []
        for section in self.module["sections"]:
            self.assertEqual(s.current()["phase"], "learn")
            self.assertEqual(s.current()["section_id"], section["id"])
            self.assertEqual([c["concept_id"] for c in s.current()["concepts"]], section["concept_ids"])
            s.finish_learning()
            for qid in section["knowledge_checks"]:
                view = s.current()
                self.assertEqual((view["phase"], view["question_id"]), ("check", qid))
                feedback = s.answer(right(s), "sure")
                self.assertTrue(feedback["correct"])
                self.assertIsNone(feedback["remediation"])
                s.acknowledge()
            phases.append(s.current()["phase"])
            self.assertEqual(s.current()["score"]["first_try_correct"], len(section["knowledge_checks"]))
            s.acknowledge()
        self.assertEqual(phases, ["section_summary"] * len(self.module["sections"]))
        view = s.current()
        self.assertEqual(view["phase"], "assessment")
        self.assertEqual(view["assessment_questions"], self.module["check_questions"])
        s.complete_assessment()
        self.assertEqual(s.current()["phase"], "complete")

    def test_wrong_answer_gets_remediation_and_a_reordered_retry(self):
        s = self.session
        s.finish_learning()
        first_qid = s.current()["question_id"]
        feedback = s.answer(wrong(s), "sure")
        self.assertFalse(feedback["correct"])
        concept = BANK[first_qid].concept_id
        self.assertEqual(feedback["remediation"]["concept_id"], concept)
        self.assertTrue(feedback["remediation"]["definition"])
        self.assertEqual(len(feedback["option_explanations"]), 4)
        s.acknowledge()
        for _ in self.module["sections"][0]["knowledge_checks"][1:]:
            s.answer(right(s), "unsure")
            s.acknowledge()
        view = s.current()
        self.assertEqual((view["phase"], view["question_id"]), ("retry", first_qid))
        self.assertNotEqual(view["display_order"], workflow.display_order(first_qid, 4))  # reordered vs first try
        retry = s.answer(right(s), "sure")
        self.assertTrue(retry["correct"] and retry["retry"])
        s.acknowledge()
        score = s.current()["score"]
        self.assertEqual(score, {"first_try_correct": 3, "answered": 4, "retried": 1, "retry_correct": 1,
                                 "sure_but_wrong": 1})

    def test_retry_choice_maps_back_to_original_option(self):
        s = self.session
        s.finish_learning()
        qid = s.current()["question_id"]
        s.answer(wrong(s), "guess")
        s.acknowledge()
        while s.current()["phase"] == "check":
            s.answer(right(s), "sure")
            s.acknowledge()
        feedback = s.answer(right(s), "sure")
        self.assertEqual(feedback["chosen"], BANK[qid].correct_answer)
        self.assertEqual(s.state["results"]["1.1-S01"][qid]["retry"]["answer"], BANK[qid].correct_answer)

    def test_invalid_actions_rejected(self):
        s = self.session
        with self.assertRaisesRegex(ValueError, "No question is waiting"):
            s.answer(1, "sure")
        s.finish_learning()
        with self.assertRaisesRegex(ValueError, "Confidence"):
            s.answer(1, "certain")
        with self.assertRaisesRegex(ValueError, "Choose an option"):
            s.answer(5, "sure")
        with self.assertRaisesRegex(ValueError, "Expected phase learn"):
            s.finish_learning()


class TestQuestionSelection(unittest.TestCase):
    def test_checks_and_assessments_are_disjoint_pools(self):
        for entry in curriculum.load_index()["modules"]:
            module = curriculum.load_module(entry["objective_id"])
            checks = {q for s in module["sections"] for q in s["knowledge_checks"]}
            self.assertFalse(checks & set(module["check_questions"]))
            self.assertTrue(all(BANK[q].purpose == "knowledge_check" for q in checks))

    def test_checks_are_not_near_copies_of_assessments(self):
        stop = {"the", "a", "an", "of", "to", "is", "which", "what", "and", "or", "in", "for", "this", "that", "it",
                "does", "not", "are", "be"}
        words = lambda t: {w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in stop and len(w) > 2}
        for entry in curriculum.load_index()["modules"]:
            module = curriculum.load_module(entry["objective_id"])
            assessments = [BANK[q] for q in module["check_questions"]]
            for section in module["sections"]:
                for qid in section["knowledge_checks"]:
                    check = BANK[qid]
                    for other in assessments:
                        if other.concept_id != check.concept_id:
                            continue
                        a, b = words(check.prompt), words(other.prompt)
                        # Jaccard catches restated scenarios; the min-normalized ratio catches a
                        # short check embedded in a longer assessment prompt.
                        self.assertLess(len(a & b) / len(a | b), 0.5, (qid, other.question_id))
                        if min(len(a), len(b)) >= 4:  # a one-word prompt ("What is a honeypot?") overlaps anything on the topic
                            self.assertLess(len(a & b) / min(len(a), len(b)), 0.75, (qid, other.question_id))
                        self.assertNotEqual(check.prompt, other.prompt)

    def test_first_attempt_key_positions_are_not_patterned(self):
        # Some batches store check keys in a 1-2-3-4 cycle; the first display rotation must break it.
        for entry in curriculum.load_index()["modules"]:
            module = curriculum.load_module(entry["objective_id"])
            shown = []
            for section in module["sections"]:
                for qid in section["knowledge_checks"]:
                    q = BANK[qid]
                    shown.append(workflow.display_order(qid, len(q.options)).index(q.correct_answer - 1) + 1)
            with self.subTest(module=entry["objective_id"]):
                if len(shown) >= 8:
                    cyc = sum(shown[i] % 4 + 1 == shown[i + 1] for i in range(len(shown) - 1)) / (len(shown) - 1)
                    self.assertLess(cyc, 0.6, shown)

    def test_retry_display_moves_every_option_from_first_display(self):
        for qid, q in BANK.items():
            if q.purpose == "knowledge_check":
                first, retry = workflow.display_order(qid, len(q.options)), workflow.display_order(qid, len(q.options), retry=True)
                self.assertTrue(all(a != b for a, b in zip(first, retry)), qid)

    def test_retry_moves_every_option(self):
        for qid, q in BANK.items():
            if q.purpose == "knowledge_check":
                order = workflow.rotated(q.options, workflow.retry_shift(qid, len(q.options)))
                self.assertTrue(all(order[i] != i for i in range(len(order))), qid)

    def test_plain_and_objective_quizzes_also_skip_checks(self):
        for kwargs in ({}, {"objective": "1.1"}):
            with self.subTest(kwargs=kwargs), patch("security_plus_engine.main.QUESTIONS", [BANK["Q0132"], BANK["Q0034"]]), \
                    patch("security_plus_engine.main.load_history", return_value=[]), \
                    patch("security_plus_engine.main.save_quiz_attempt") as save, \
                    patch("builtins.input", side_effect=["2", "sure"]), patch("sys.stdout", new_callable=StringIO):
                run_quiz(**kwargs)
            self.assertEqual([r["question_id"] for r in save.call_args.args[0]], ["Q0034"])

    def test_invalid_purpose_rejected_by_loader(self):
        from security_plus_engine.main import Question
        from security_plus_engine.question_bank import load_question_bank
        record = json.loads((Path(curriculum.DATA_DIRECTORY) / "questions/domain_1_objective_1_1_checks.json").read_text())[0]
        for bad in (["knowledge_check"], "practice"):
            with self.subTest(purpose=bad), tempfile.TemporaryDirectory() as directory:
                Path(directory, "domain_1.json").write_text(json.dumps([dict(record, purpose=bad)]))
                with self.assertRaisesRegex(ValueError, "purpose must be one of"):
                    load_question_bank(Path(directory), Question)

    def test_checks_are_not_reversed_copies_of_assessments(self):
        """Review finding: a check like "What do bollards stop?" (key: vehicles) gives away an
        assessment like "Which control stops vehicles?" (key: bollards). Flag a pair when each
        question's key is mostly contained in the other's prompt."""
        stop = set("a an the and or of to in on for with by is are be as at from that this it its their they which "
                   "what who when only one two each any all not no can may must after before into than then so if do does".split())
        words = lambda t: {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in stop and len(w) > 2}
        share = lambda a, b: len(words(a) & words(b)) / max(1, len(words(a)))
        for entry in curriculum.load_index()["modules"]:
            module = curriculum.load_module(entry["objective_id"])
            assessments = [BANK[q] for q in module["check_questions"]]
            for section in module["sections"]:
                for qid in section["knowledge_checks"]:
                    check = BANK[qid]
                    check_key = check.options[check.correct_answer - 1]
                    for other in assessments:
                        if other.concept_id != check.concept_id:
                            continue
                        other_key = other.options[other.correct_answer - 1]
                        reversed_copy = share(check_key, other.prompt) >= 0.6 and share(other_key, check.prompt) >= 0.6
                        self.assertFalse(reversed_copy, (qid, other.question_id))

    def test_quizzes_never_use_knowledge_checks(self):
        check = BANK["Q0132"]
        assessment = BANK["Q0034"]
        with patch("security_plus_engine.main.QUESTIONS", [check, assessment]), \
                patch("security_plus_engine.main.load_history", return_value=[]), \
                patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("builtins.input", side_effect=["2", "sure"]), patch("sys.stdout", new_callable=StringIO) as out:
            run_quiz(adaptive=True)
        self.assertIn("You have 1 questions.", out.getvalue())
        self.assertEqual([r["question_id"] for r in save.call_args.args[0]], ["Q0034"])


class TestPersistence(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "data/user/learning_progress.json"
        self.module = curriculum.load_module("1.1")

    def tearDown(self):
        self.directory.cleanup()

    def test_round_trip_and_resume_mid_section(self):
        session = workflow.StudySession(self.module, BANK)
        session.finish_learning()
        session.answer(right(session), "sure")
        session.acknowledge()
        workflow.save_progress({"schema_version": 1, "objectives": {"1.1": session.state}}, self.path)
        resumed = workflow.StudySession(self.module, BANK, workflow.load_progress(self.path)["objectives"]["1.1"])
        self.assertEqual(resumed.current()["question_id"], self.module["sections"][0]["knowledge_checks"][1])

    def test_missing_file_starts_fresh(self):
        self.assertEqual(workflow.load_progress(self.path), {"schema_version": 1, "objectives": {}})

    def test_unrecognized_file_is_reported_and_left_unchanged(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{"schema_version": 99}')
        with self.assertRaisesRegex(ValueError, "left unchanged"):
            workflow.load_progress(self.path)
        self.assertEqual(self.path.read_text(), '{"schema_version": 99}')

    def test_failed_save_keeps_previous_file(self):
        workflow.save_progress({"schema_version": 1, "objectives": {}}, self.path)
        before = self.path.read_text()
        with patch("security_plus_engine.workflow.json.dump", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                workflow.save_progress({"schema_version": 1, "objectives": {"x": {}}}, self.path)
        self.assertEqual(self.path.read_text(), before)
        # No temp file is left behind; the shared writer lock file (Phase 3 overnight) is expected.
        self.assertEqual([p.name for p in self.path.parent.iterdir() if p.name != ".study_history.lock"],
                         ["learning_progress.json"])

    def test_module_change_keeps_valid_answers_and_restarts_safely(self):
        session = workflow.StudySession(self.module, BANK)
        session.finish_learning()
        session.answer(right(session), "sure")
        changed = deepcopy(self.module)
        changed["sections"] = changed["sections"][:1]
        changed["sections"][0]["knowledge_checks"] = changed["sections"][0]["knowledge_checks"][:2]
        state = deepcopy(session.state)
        state["section_index"] = 3  # stale index; the section is found again by its id
        resumed = workflow.StudySession(changed, BANK, state)
        self.assertEqual((resumed.state["section_index"], resumed.current()["phase"]), (0, "feedback"))
        self.assertIn(self.module["sections"][0]["knowledge_checks"][0], resumed.state["results"]["1.1-S01"])

    def state_at(self, phase, position=0, **extra):
        session = workflow.StudySession(self.module, BANK)
        session.state.update(phase=phase, position=position, **extra)
        return session.state

    def answered_session(self, wrong_ids=(), stop_after=None):
        """Answer section 1 in order; questions in wrong_ids are answered wrong."""
        session = workflow.StudySession(self.module, BANK)
        session.finish_learning()
        for count, qid in enumerate(self.module["sections"][0]["knowledge_checks"], start=1):
            choice = wrong(session) if qid in wrong_ids else right(session)
            session.answer(choice, "sure")
            session.acknowledge()
            if stop_after == count:
                break
        return session

    def test_removing_an_answered_check_does_not_skip_the_next_one(self):
        session = self.answered_session(stop_after=2)  # Q0132, Q0133 answered; Q0134 pending
        changed = deepcopy(self.module)
        changed["sections"][0]["knowledge_checks"].remove("Q0132")
        changed["sections"][0]["concept_ids"].remove("1.1-C01")
        resumed = workflow.StudySession(changed, BANK, deepcopy(session.state))
        self.assertEqual(resumed.current()["question_id"], "Q0134")
        self.assertEqual(resumed.state["archived"][0]["question_id"], "Q0132")  # archived, not dropped

    def test_reordering_checks_neither_repeats_nor_skips(self):
        session = self.answered_session(stop_after=2)
        changed = deepcopy(self.module)
        checks = changed["sections"][0]["knowledge_checks"]
        checks.remove("Q0134")
        checks.insert(0, "Q0134")
        resumed = workflow.StudySession(changed, BANK, deepcopy(session.state))
        self.assertEqual(resumed.current()["question_id"], "Q0134")
        resumed.answer(right(resumed), "sure")
        resumed.acknowledge()
        self.assertEqual(resumed.current()["question_id"], "Q0135")
        self.assertEqual(resumed.state["archived"], [])

    def test_retry_queue_is_derived_from_answers(self):
        session = self.answered_session(wrong_ids={"Q0132", "Q0133"})
        self.assertEqual(session.current()["question_id"], "Q0132")  # first retry
        session.answer(right(session), "sure")
        session.acknowledge()
        changed = deepcopy(self.module)
        changed["sections"][0]["knowledge_checks"].remove("Q0132")
        changed["sections"][0]["concept_ids"].remove("1.1-C01")
        resumed = workflow.StudySession(changed, BANK, deepcopy(session.state))
        self.assertEqual((resumed.current()["phase"], resumed.current()["question_id"]), ("retry", "Q0133"))

    def test_stale_retry_with_nothing_left_goes_to_summary(self):
        session = self.answered_session(wrong_ids={"Q0132"})  # waiting to retry Q0132
        changed = deepcopy(self.module)
        changed["sections"][0]["knowledge_checks"].remove("Q0132")
        changed["sections"][0]["concept_ids"].remove("1.1-C01")
        resumed = workflow.StudySession(changed, BANK, deepcopy(session.state))
        self.assertEqual(resumed.current()["phase"], "section_summary")
        self.assertEqual(resumed.current()["score"]["answered"], 3)

    def test_feedback_without_saved_feedback_resumes_at_next_question(self):
        resumed = workflow.StudySession(self.module, BANK, self.state_at("feedback", 0, last_feedback=None))
        self.assertEqual((resumed.current()["phase"], resumed.current()["question_id"]), ("check", "Q0132"))

    def test_corrupt_answer_records_are_reported(self):
        for record in ({}, "x", {"answer": 1, "correct": "yes", "confidence": "sure"}):
            state = self.state_at("check", 0, results={"1.1-S01": {"Q0132": {"first": record}}})
            with self.subTest(record=record), self.assertRaises(workflow.CorruptProgress):
                workflow.StudySession(self.module, BANK, state)

    def test_reopened_path_asks_only_new_checks_and_keeps_old_answers(self):
        session = workflow.StudySession(self.module, BANK)
        for section in self.module["sections"]:
            session.finish_learning()
            for _ in section["knowledge_checks"]:
                session.answer(right(session), "sure")
                session.acknowledge()
            session.acknowledge()
        started = session.state["assessment_started_at"]
        session.complete_assessment()
        changed = deepcopy(self.module)
        # Swap one check between sections S02 and S03 (each is new to its section).
        changed["sections"][1]["knowledge_checks"].append("Q0139")
        changed["sections"][1]["concept_ids"].append("1.1-C07")
        changed["sections"][2]["knowledge_checks"].remove("Q0139")
        changed["sections"][2]["concept_ids"].remove("1.1-C07")
        changed["sections"][2]["knowledge_checks"].append("Q0136")
        changed["sections"][2]["concept_ids"].append("1.1-C05")
        changed["sections"][1]["knowledge_checks"].remove("Q0136")
        changed["sections"][1]["concept_ids"].remove("1.1-C05")
        reopened = workflow.StudySession(changed, BANK, deepcopy(session.state))
        self.assertEqual((reopened.current()["phase"], reopened.current()["section_id"]), ("learn", "1.1-S02"))
        asked = []
        while reopened.current()["phase"] not in ("assessment", "complete"):
            view = reopened.current()
            if view["phase"] == "learn":
                reopened.finish_learning()
                continue
            if view["phase"] == "check":
                asked.append(view["question_id"])
                reopened.answer(right(reopened), "sure")
            reopened.acknowledge()
        self.assertEqual(asked, ["Q0139", "Q0136"])  # only the moved checks, each once
        self.assertEqual(reopened.current()["phase"], "assessment")
        self.assertEqual(reopened.state["assessment_started_at"], started)
        self.assertEqual({a["question_id"] for a in reopened.state["archived"]}, {"Q0136", "Q0139"})

    def test_check_added_to_an_earlier_section_mid_path_is_asked(self):
        session = workflow.StudySession(self.module, BANK)
        for _ in range(2):  # finish S01 and S02
            session.finish_learning()
            while session.current()["phase"] in ("check", "feedback"):
                if session.current()["phase"] == "check":
                    session.answer(right(session), "sure")
                session.acknowledge()
            session.acknowledge()
        self.assertEqual(session.current()["section_id"], "1.1-S03")
        changed = deepcopy(self.module)
        changed["sections"][0]["knowledge_checks"].append("Q0136")  # now also listed in S01
        changed["sections"][0]["concept_ids"].append("1.1-C05")
        changed["sections"][1]["knowledge_checks"].remove("Q0136")
        changed["sections"][1]["concept_ids"].remove("1.1-C05")
        resumed = workflow.StudySession(changed, BANK, deepcopy(session.state))
        asked = []
        while resumed.current()["phase"] not in ("assessment", "complete"):
            view = resumed.current()
            if view["phase"] == "learn":
                resumed.finish_learning()
                continue
            if view["phase"] == "check":
                asked.append((view["section_id"], view["question_id"]))
                resumed.answer(right(resumed), "sure")
            resumed.acknowledge()
        self.assertIn(("1.1-S01", "Q0136"), asked)

    def test_check_added_to_current_section_at_summary_is_asked(self):
        session = self.answered_session()
        self.assertEqual(session.current()["phase"], "section_summary")
        changed = deepcopy(self.module)
        changed["sections"][0]["knowledge_checks"].append("Q0136")
        changed["sections"][0]["concept_ids"].append("1.1-C05")
        changed["sections"][1]["knowledge_checks"].remove("Q0136")
        changed["sections"][1]["concept_ids"].remove("1.1-C05")
        resumed = workflow.StudySession(changed, BANK, deepcopy(session.state))
        self.assertEqual((resumed.current()["phase"], resumed.current()["question_id"]), ("check", "Q0136"))

    def test_old_assessment_state_without_start_time_asks_everything(self):
        state = workflow.StudySession(self.module, BANK).state
        record = {"answer": 1, "correct": True, "confidence": "sure", "timestamp": "2026-11-01T00:00:00+00:00"}
        state["results"] = {sec["id"]: {q: {"first": dict(record)} for q in sec["knowledge_checks"]}
                            for sec in self.module["sections"]}  # every check answered before the upgrade
        state.update(phase="assessment")
        state.pop("assessment_started_at")
        resumed = workflow.StudySession(self.module, BANK, state)
        self.assertIsNotNone(workflow.parse_time(resumed.state["assessment_started_at"]))
        workflow.save_progress({"schema_version": 1, "objectives": {"1.1": resumed.state}}, self.path)
        old_history = [{"question_id": q, "timestamp": "2026-01-10T12:00:00+00:00", "correct": True}
                       for q in self.module["check_questions"]]
        remaining = study.remaining_assessment(self.module, old_history, self.path)
        self.assertEqual(remaining, self.module["check_questions"])  # old quiz answers do not count

    def test_bad_assessment_start_time_is_reported(self):
        for value in (5, "zzz"):
            state = self.state_at("assessment", 0, assessment_started_at=value)
            with self.subTest(value=value), self.assertRaises(workflow.CorruptProgress):
                workflow.StudySession(self.module, BANK, state)

    def test_reordered_sections_resume_in_the_same_section(self):
        session = workflow.StudySession(self.module, BANK)
        session.finish_learning()
        session.answer(right(session), "sure")
        session.acknowledge()
        changed = deepcopy(self.module)
        changed["sections"][0], changed["sections"][1] = changed["sections"][1], changed["sections"][0]
        resumed = workflow.StudySession(changed, BANK, deepcopy(session.state))
        view = resumed.current()
        self.assertEqual((view["section_id"], view["phase"], view["question_id"]), ("1.1-S01", "check", "Q0133"))

    def test_corrupt_fields_are_reported_not_guessed(self):
        bad_states = [
            self.state_at("bogus"), self.state_at("check", -1), self.state_at("check", "x"),
            self.state_at("check", 0, section_index=True), self.state_at("check", 0, results=[]),
            self.state_at("check", 0, retry_queue="Q0132"), self.state_at("check", 0, last_feedback="text"),
            ["not", "a", "state"],
        ]
        for state in bad_states:
            with self.subTest(state=str(state)[:60]), self.assertRaises(workflow.CorruptProgress):
                workflow.StudySession(self.module, BANK, state)

    def test_finished_path_reopens_when_new_checks_are_added(self):
        session = workflow.StudySession(self.module, BANK)
        session.state.update(phase="complete")
        for section in self.module["sections"]:
            session.state["results"][section["id"]] = {q: {"first": {"answer": 1, "correct": True, "confidence": "sure",
                                                                    "timestamp": "2026-11-05T00:00:00+00:00"}}
                                                       for q in section["knowledge_checks"]}
        unchanged = workflow.StudySession(self.module, BANK, deepcopy(session.state))
        self.assertEqual(unchanged.current()["phase"], "complete")
        changed = deepcopy(self.module)
        changed["sections"][2]["knowledge_checks"].append("Q0136")  # a check this learner has not answered there
        reopened = workflow.StudySession(changed, BANK, deepcopy(session.state))
        self.assertEqual((reopened.current()["phase"], reopened.current()["section_id"]), ("learn", "1.1-S03"))

    def test_progress_for_other_objective_rejected(self):
        state = workflow.StudySession(curriculum.load_module("1.2"), BANK).state
        with self.assertRaisesRegex(ValueError, "different objective"):
            workflow.StudySession(self.module, BANK, state)


class TestStudyCli(unittest.TestCase):
    """End to end through main(): answers, interruption, resume, assessment hand-off."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.previous = os.getcwd()
        os.chdir(self.directory.name)
        self.module = curriculum.load_module("1.1")

    def tearDown(self):
        os.chdir(self.previous)
        self.directory.cleanup()

    def correct_replies(self, section):
        replies = [""]  # finish reading
        for qid in section["knowledge_checks"]:
            shown = workflow.display_order(qid, len(BANK[qid].options)).index(BANK[qid].correct_answer - 1) + 1
            replies += [str(shown), "1", ""]
        return replies + [""]  # section summary

    def test_interrupt_then_resume_without_losing_progress(self):
        first = self.correct_replies(self.module["sections"][0])
        with patch("builtins.input", side_effect=first + [EOFError()]), patch("sys.stdout", new_callable=StringIO) as out, \
                patch("security_plus_engine.main.save_quiz_attempt") as history:
            self.assertEqual(cli_main(args(study="1.1")), 0)
        history.assert_not_called()  # knowledge checks never enter study history
        self.assertIn("Your progress is saved", out.getvalue())
        state = json.loads(Path("data/user/learning_progress.json").read_text())["objectives"]["1.1"]
        self.assertEqual((state["section_index"], state["phase"]), (1, "learn"))
        self.assertFalse(Path("data/user/study_history.json").exists())
        with patch("builtins.input", side_effect=[EOFError()]), patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(study="1.1")), 0)
        self.assertIn("Resuming objective 1.1", out.getvalue())
        self.assertIn(self.module["sections"][1]["title"], out.getvalue())

    def test_wrong_answer_shows_remediation_before_advancing(self):
        section = self.module["sections"][0]
        qid = section["knowledge_checks"][0]
        shown = workflow.display_order(qid, len(BANK[qid].options)).index(BANK[qid].correct_answer - 1) + 1
        bad = "1" if shown != 1 else "2"
        with patch("builtins.input", side_effect=["", bad, "sure", EOFError()]), \
                patch("sys.stdout", new_callable=StringIO) as out:
            cli_main(args(study="1.1"))
        text = out.getvalue()
        self.assertIn("Not quite", text)
        self.assertIn("Review before moving on", text)
        self.assertIn("You will see this question again", text)
        state = json.loads(Path("data/user/learning_progress.json").read_text())["objectives"]["1.1"]
        self.assertEqual(state["phase"], "feedback")  # saved before feedback; resume re-shows it

    def finish_sections(self):
        return [r for s in self.module["sections"] for r in self.correct_replies(s)]

    def test_finishing_hands_off_to_assessment_quiz_with_explicit_questions(self):
        all_ids = self.module["check_questions"]
        with patch("builtins.input", side_effect=self.finish_sections() + ["y"]), \
                patch("sys.stdout", new_callable=StringIO) as out, \
                patch("security_plus_engine.main.run_quiz") as quiz, \
                patch("security_plus_engine.study.remaining_assessment", side_effect=[list(all_ids), list(all_ids), []]):
            self.assertEqual(cli_main(args(study="1.1")), 0)
        quiz.assert_called_once_with(adaptive=True, objective="1.1", question_ids=all_ids)
        self.assertIn("different questions you have not seen", out.getvalue())
        self.assertIn("assessment complete", out.getvalue())
        state = json.loads(Path("data/user/learning_progress.json").read_text())["objectives"]["1.1"]
        self.assertEqual(state["phase"], "complete")

    def test_assessment_resumes_with_unanswered_questions_only(self):
        with patch("builtins.input", side_effect=self.finish_sections() + ["n"]), patch("sys.stdout", new_callable=StringIO):
            cli_main(args(study="1.1"))
        state = json.loads(Path("data/user/learning_progress.json").read_text())["objectives"]["1.1"]
        self.assertEqual(state["phase"], "assessment")
        first = self.module["check_questions"][0]
        answer = BANK[first].correct_answer
        # Answer one assessment question, then stop: it is saved to study history.
        with patch("builtins.input", side_effect=["y", str(answer), "sure", EOFError()]), \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(study="1.1")), 0)
        self.assertIn("Your progress is saved", out.getvalue())
        history = json.loads(Path("data/user/study_history.json").read_text())
        self.assertEqual([r["question_id"] for r in history], [first])
        remaining = study.remaining_assessment(self.module, history)
        self.assertEqual(len(remaining), len(self.module["check_questions"]) - 1)
        self.assertNotIn(first, remaining)

    def test_no_assessment_prompt_when_nothing_is_left(self):
        replies = self.finish_sections()  # no y/n answer is supplied
        with patch("builtins.input", side_effect=replies), patch("sys.stdout", new_callable=StringIO) as out, \
                patch("security_plus_engine.study.remaining_assessment", return_value=[]), \
                patch("security_plus_engine.main.run_quiz") as quiz:
            self.assertEqual(cli_main(args(study="1.1")), 0)
        quiz.assert_not_called()
        self.assertNotIn("Start (or continue)", out.getvalue())
        self.assertIn("assessment complete", out.getvalue())

    def test_unusable_progress_file_is_reported_and_kept(self):
        Path("data/user").mkdir(parents=True)
        bad = {"schema_version": 1, "objectives": {"1.1": {"objective_id": "1.1", "phase": "bogus", "section_index": 0,
                                                            "position": 0, "retry_queue": [], "results": {}}}}
        Path("data/user/learning_progress.json").write_text(json.dumps(bad))
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(study="1.1")), 1)
        self.assertIn("left unchanged", out.getvalue())
        self.assertEqual(json.loads(Path("data/user/learning_progress.json").read_text()), bad)

    def test_save_failure_is_reported(self):
        with patch("security_plus_engine.workflow.save_progress", side_effect=PermissionError("read-only")), \
                patch("builtins.input", side_effect=self.correct_replies(self.module["sections"][0])), \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(study="1.1")), 1)
        self.assertIn("Could not save study progress", out.getvalue())

    def test_study_conflicts_with_quiz_flags(self):
        with patch("sys.stdout", new_callable=StringIO):
            self.assertEqual(cli_main(args(study="1.1", adaptive=True)), 2)

    def test_unknown_study_objective(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(study="9.9")), 1)
        self.assertIn("No lesson module exists yet", out.getvalue())


class TestFeedbackText(unittest.TestCase):
    def test_feedback_lists_every_option_and_marks_key(self):
        session = workflow.StudySession(curriculum.load_module("1.2"), BANK)
        session.finish_learning()
        feedback = session.answer(wrong(session), "unsure")
        text = study.feedback_text(feedback)
        q = BANK[feedback["question_id"]]
        for option in q.options:
            self.assertIn(option, text.replace("\n", " ").replace("    ", " "))
        self.assertIn("Review before moving on", text)


if __name__ == "__main__":
    unittest.main()

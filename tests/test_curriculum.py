"""Curriculum structure, pilot objective 1.1 content checks and lesson CLI.

These tests check structure, traceability and selected answer-key facts. They
cannot prove lesson prose is correct; module review status records that.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import Counter
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from security_plus_engine import curriculum
from security_plus_engine.main import QUESTIONS, Question, main as cli_main
from security_plus_engine.question_bank import load_question_bank

ROOT = Path(__file__).resolve().parents[1]
PILOT_FILE = ROOT / "src/security_plus_engine/data/questions/domain_1_objective_1_1.json"
PILOT_IDS = [f"Q{n:04d}" for n in range(34, 54)]
ORIGINAL_IDS = [f"Q{n:04d}" for n in range(1, 34)]
CUE_WORDS = ("BEST", "MOST", "FIRST", "PRIMARILY", "PREVENT")


def args(**overrides):
    values = dict(adaptive=False, limit=None, objective=None, lessons=False, lesson=None, exercise=None, coverage=None)
    values.update(overrides)
    return SimpleNamespace(**values)


class TestProductionCurriculum(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = curriculum.load_module("1.1")

    def test_curriculum_validates(self):
        self.assertEqual(curriculum.validate_curriculum(QUESTIONS), [])

    def test_status_covers_all_28_objectives(self):
        rows = curriculum.curriculum_status()
        self.assertEqual(len(rows), 28)
        statuses = {oid: status for oid, _, status in rows}
        self.assertNotEqual(statuses["1.1"], "not_started")
        authored = sorted(e["objective_id"] for e in curriculum.load_index()["modules"])
        self.assertEqual(sorted(oid for oid, s in statuses.items() if s != "not_started"), authored)
        self.assertTrue({"1.1", "1.2", "1.3", "1.4"} <= set(authored))
        self.assertNotIn("partial", statuses["1.2"])

    def test_pilot_covers_each_concept_once_with_blueprint_names(self):
        sections = {s["concept_id"]: s["name"] for s in self.module["concepts"]}
        self.assertEqual(sections, self.blueprint["1.1"]["concepts"])
        self.assertEqual(len(self.module["concepts"]), 10)

    def test_pilot_is_not_claimed_human_verified(self):
        self.assertIs(self.module["independently_verified"], False)
        self.assertNotEqual(self.module["module_status"], "human_verified")
        self.assertIn("not been reviewed by a human", " ".join(self.module["caveats"]))

    def test_pilot_cites_fetched_nist_definitions_for_categories(self):
        refs = {s["concept_id"]: s["source_refs"] for s in self.module["concepts"]}
        self.assertIn("nist-management-controls", refs["1.1-C01"])
        self.assertIn("nist-operational-controls", refs["1.1-C02"])
        self.assertIn("nist-technical-controls", refs["1.1-C03"])
        self.assertIn("nist-compensating-controls", refs["1.1-C09"])

    def test_exercise_axes_separate_categories_and_types(self):
        axes = self.module["exercises"][0]["axes"]
        self.assertEqual(axes[0]["options"], ["1.1-C01", "1.1-C02", "1.1-C03", "1.1-C04"])
        self.assertEqual(axes[1]["options"], [f"1.1-C{n:02d}" for n in range(5, 11)])


class TestModuleValidationRejectsDefects(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = curriculum.load_module("1.1")

    def errors(self, mutate):
        broken = deepcopy(self.module)
        mutate(broken)
        return curriculum.validate_module(broken, self.blueprint, QUESTIONS)

    def assertRejected(self, mutate, fragment):
        errors = self.errors(mutate)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_missing_concept_section(self):
        self.assertRejected(lambda m: m["concepts"].pop(), "concepts without lesson sections")

    def test_duplicate_concept_section(self):
        self.assertRejected(lambda m: m["concepts"].append(deepcopy(m["concepts"][0])), "more than once")

    def test_foreign_concept_section(self):
        def mutate(m):
            m["concepts"][0]["concept_id"] = "1.2-C01"
        self.assertRejected(mutate, "is not a concept of objective 1.1")

    def test_renamed_concept(self):
        def mutate(m):
            m["concepts"][0]["name"] = "Administrative controls"
        self.assertRejected(mutate, "name must match")

    def test_title_mismatch(self):
        self.assertRejected(lambda m: m.update(title="Security controls"), "title must match")

    def test_too_few_examples(self):
        def mutate(m):
            m["concepts"][0]["examples"] = ["one"]
        self.assertRejected(mutate, "examples needs at least 2")

    def test_unknown_source_reference(self):
        def mutate(m):
            m["concepts"][0]["source_refs"] = ["made-up"]
        self.assertRejected(mutate, "unknown source 'made-up'")

    def test_official_source_required(self):
        def mutate(m):
            for source in m["sources"]:
                source["authority"] = "supplemental_reference"
        self.assertRejected(mutate, "official_objective source is required")

    def test_insecure_source_url(self):
        def mutate(m):
            m["sources"][1]["url"] = "http://csrc.nist.gov/"
        self.assertRejected(mutate, "must use https")

    def test_diagram_needs_text_alternative(self):
        def mutate(m):
            m["diagrams"][0]["text_alternative"] = ""
        self.assertRejected(mutate, "text_alternative")

    def test_exercise_answer_outside_axis(self):
        def mutate(m):
            m["exercises"][0]["items"][0]["accepted"][0] = ["1.1-C05"]
        self.assertRejected(mutate, "nonempty subset")

    def test_exercise_axes_must_not_overlap(self):
        def mutate(m):
            m["exercises"][0]["axes"][1]["options"].append("1.1-C01")
        self.assertRejected(mutate, "must not share options")

    def test_check_question_from_other_objective(self):
        self.assertRejected(lambda m: m["check_questions"].append("Q0002"), "belongs to objective 1.2")

    def test_unknown_check_question(self):
        self.assertRejected(lambda m: m["check_questions"].append("Q9999"), "unknown check question")

    def test_concept_question_minimum(self):
        self.assertRejected(lambda m: m["check_questions"].remove("Q0034"), "fewer than 2 check questions")

    def test_invalid_prerequisite(self):
        def mutate(m):
            m["prerequisites"]["objectives"] = ["1.1"]
        self.assertRejected(mutate, "invalid prerequisite")

    def test_reviewed_status_requires_review_record(self):
        def mutate(m):
            m["module_status"] = "independent_agent_reviewed"
            m["review"]["reviews"] = [r for r in m["review"]["reviews"] if r["type"] != "independent_agent_review"]
        self.assertRejected(mutate, "requires a independent_agent_review record")

    def test_human_verified_requires_human_review(self):
        self.assertRejected(lambda m: m.update(module_status="human_verified"), "requires a human_sme_review")

    def test_verification_flag_cannot_be_set_without_human_review(self):
        self.assertRejected(lambda m: m.update(independently_verified=True), "independently_verified must be true exactly when")

    def test_unknown_fields_flagged(self):
        self.assertRejected(lambda m: m.update(overveiw="typo"), "unknown module fields")
        self.assertRejected(lambda m: m["concepts"][0].update(exampels=[]), "unknown fields")

    def test_overview_must_cite_source(self):
        self.assertRejected(lambda m: m.update(overview_source_refs=[]), "overview_source_refs")
        self.assertRejected(lambda m: m.update(overview_source_refs=["nope"]), "overview cites unknown source")

    def test_definition_basis_enforced(self):
        def bad_value(m):
            m["concepts"][4]["definition_basis"] = "trust me"
        self.assertRejected(bad_value, "definition_basis must be one of")

        def unsupported_primary(m):
            m["concepts"][4]["definition_basis"] = "primary_source"  # C05 cites only the objectives PDF
        self.assertRejected(unsupported_primary, "cites no primary technical reference")

        def caveat_removed(m):
            m["caveats"] = [c for c in m["caveats"] if "primary definitional source" not in c]
        self.assertRejected(caveat_removed, "must name 'preventive'")

        def physical_unnamed(m):
            m["caveats"] = [c.replace("physical", "tangible").replace("Physical", "Tangible") for c in m["caveats"]]
        self.assertRejected(physical_unnamed, "must name 'physical'")

    def test_status_and_verification_flag_must_agree(self):
        def human_without_flag(m):
            m["module_status"] = "human_verified"
            m["review"]["reviews"].append({"type": "human_sme_review", "reviewer": "SME", "date": "2026-11-05",
                                           "outcome": "ok", "findings": []})
        self.assertRejected(human_without_flag, "independently_verified must be true exactly when")

        def flag_on_draft(m):
            m["module_status"] = "agent_draft"
            m["independently_verified"] = True
            m["review"]["reviews"].append({"type": "human_sme_review", "reviewer": "SME", "date": "2026-11-05",
                                           "outcome": "ok", "findings": []})
        self.assertRejected(flag_on_draft, "independently_verified must be true exactly when")

    def test_independent_reviewer_must_differ_from_author(self):
        def self_review(m):
            m["review"]["reviews"].append({"type": "independent_agent_review", "reviewer": m["review"]["author"],
                                           "date": "2026-11-05", "outcome": "ok", "findings": []})
        self.assertRejected(self_review, "different from review.author")

    def test_exercise_cannot_accept_every_option_or_duplicates(self):
        def accept_all(m):
            m["exercises"][0]["items"][0]["accepted"][0] = ["1.1-C01", "1.1-C02", "1.1-C03", "1.1-C04"]
        self.assertRejected(accept_all, "must not accept every option")

        def duplicate(m):
            m["exercises"][0]["items"][0]["accepted"][0] = ["1.1-C04", "1.1-C04"]
        self.assertRejected(duplicate, "must be distinct")

    def test_comparison_concept_ids_type_checked(self):
        def mutate(m):
            m["comparisons"][0]["concept_ids"] = "1.1-C01"
        self.assertRejected(mutate, "concept_ids must be a list")

    def test_exercise_ids_and_axis_options_unique(self):
        def duplicate_exercise(m):
            m["exercises"].append(deepcopy(m["exercises"][0]))
        self.assertRejected(duplicate_exercise, "exercise IDs must be unique")
        self.assertRejected(lambda m: m["exercises"][0]["axes"][0]["options"].append("1.1-C01"), "axis options must be distinct")
        self.assertRejected(lambda m: m["exercises"][0]["axes"][0]["options"].append({"id": "x"}), "must be concept ID strings")

    def test_open_finding_blocks_reviewed_status(self):
        def mutate(m):
            m["module_status"] = "independent_agent_reviewed"
            m["review"]["reviews"].append({
                "type": "independent_agent_review", "reviewer": "x", "date": "2026-11-05",
                "outcome": "x", "findings": [{"summary": "wrong key", "resolution": "open"}]})
        self.assertRejected(mutate, "open finding blocks")


class TestCurriculumIndex(unittest.TestCase):
    def write(self, directory, index, files=()):
        Path(directory, "index.json").write_text(json.dumps(index))
        for name, text in files:
            Path(directory, name).write_text(text)

    def test_index_path_cannot_escape_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            self.write(directory, {"schema_version": 1, "modules": [{"objective_id": "1.1", "file": "../x.json"}]})
            errors = curriculum.validate_curriculum(QUESTIONS, directory)
            self.assertTrue(any("directly inside" in e for e in errors), errors)
            with self.assertRaises(ValueError):
                curriculum.load_module("1.1", directory)

    def test_malformed_module_json_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            self.write(directory, {"schema_version": 1, "modules": [{"objective_id": "1.1", "file": "m.json"}]},
                       [("m.json", "{not json")])
            errors = curriculum.validate_curriculum(QUESTIONS, directory)
            self.assertTrue(any("not valid JSON" in e for e in errors), errors)

    def test_missing_module_is_lesson_not_found(self):
        with self.assertRaises(curriculum.LessonNotFound):
            curriculum.load_module("9.9")


class TestQuestionContentReview(unittest.TestCase):
    def load_with(self, review):
        record = dict(json.loads(PILOT_FILE.read_text(encoding="utf-8"))[0], content_review=review)
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "domain_1.json").write_text(json.dumps([record]))
            return load_question_bank(Path(directory), Question)

    def test_valid_review_metadata_is_loaded(self):
        review = {"batch": "b", "status": "agent_draft", "independently_verified": False}
        self.assertEqual(self.load_with(review)[0].content_review, review)

    def test_invalid_review_metadata_rejected(self):
        for review in (
            {"batch": "b", "status": "agent_draft", "independantly_verified": True},
            {"batch": "b", "status": "agent_draft", "independently_verified": True},
            {"batch": "b", "status": "human_verified", "independently_verified": False},
            {"batch": "b", "status": "approved", "independently_verified": False},
            {"batch": "", "status": "agent_draft", "independently_verified": False},
            "draft",
        ):
            with self.subTest(review=review), self.assertRaisesRegex(ValueError, "content_review"):
                self.load_with(review)


def installed_batch_ids():
    manifest = Path(__file__).resolve().parents[1] / "docs" / "completion" / "installed-batches.json"
    if not manifest.exists():
        return []
    return [i for b in json.loads(manifest.read_text(encoding="utf-8"))["batches"] for i in b["installed"]]


def installed_count(objective=None, concept=None, purpose="assessment"):
    """How many completion-plan items (manifest) fall in a scope: count snapshots become baseline + this."""
    ids = set(installed_batch_ids())
    return sum(1 for q in QUESTIONS if q.question_id in ids and q.purpose == purpose
               and (objective is None or q.objective_id == objective) and (concept is None or q.concept_id == concept))


class TestPilotQuestions(unittest.TestCase):
    def setUp(self):
        self.records = json.loads(PILOT_FILE.read_text(encoding="utf-8"))
        self.bank = {q.question_id: q for q in QUESTIONS}

    def test_original_questions_preserved_and_pilot_added(self):
        later = [f"Q{n:04d}" for n in range(54, 2624)]  # 28 objectives + Q2217-Q2350 acronym supplement + Q2351-Q2611 hard bank + Q2612-Q2623 C2-N1 (contiguous)
        later += installed_batch_ids()  # completion-plan batches, exactly as recorded by tools/new_items.py install
        self.assertEqual(sorted(self.bank), sorted(ORIGINAL_IDS + PILOT_IDS + later))
        self.assertEqual([r["question_id"] for r in self.records], PILOT_IDS)

    def test_two_questions_per_concept(self):
        counts = Counter(r["concept_id"] for r in self.records)
        self.assertEqual(counts, Counter({f"1.1-C{n:02d}": 2 for n in range(1, 11)}))

    def test_answer_positions_are_balanced(self):
        counts = Counter(r["correct_answer"] for r in self.records)
        self.assertLessEqual(max(counts.values()), 0.4 * len(self.records))
        self.assertEqual(set(counts), {1, 2, 3, 4})

    def test_every_option_explained_and_cues_justified(self):
        for record in self.records:
            with self.subTest(record["question_id"]):
                question = self.bank[record["question_id"]]
                self.assertEqual(len(question.option_explanations), 4)
                if any(cue in question.prompt for cue in CUE_WORDS):
                    self.assertTrue(question.selection_explanation)

    def test_review_metadata_never_claims_verification(self):
        module = curriculum.load_module("1.1")
        for record in self.records:
            with self.subTest(record["question_id"]):
                review = record["content_review"]
                self.assertEqual(review["batch"], "1.1-pilot")
                self.assertIs(review["independently_verified"], False)
                # Each question carries its own review status; a module can be re-drafted when new
                # content (e.g. knowledge checks) is added without un-reviewing older questions.
                self.assertIn(review["status"], ("agent_draft", "independent_agent_reviewed"))

    def test_options_unique_and_prompts_distinct(self):
        prompts = [r["prompt"] for r in self.records]
        self.assertEqual(len(prompts), len(set(prompts)))
        for record in self.records:
            self.assertEqual(len(set(record["options"])), 4, record["question_id"])

    def test_selected_answer_keys(self):
        """Keys for Q0035/Q0036/Q0038/Q0050 rest on fetched FIPS 200 / NIST compensating-control
        definitions. The others (physical and the five remaining types) are checked only against
        this module's agent-written definitions (definition_basis official_term_only)."""
        expected = {
            "Q0038": "Technical", "Q0036": "Operational", "Q0035": "A quarterly risk assessment that sets security priorities",
            "Q0042": "Preventive", "Q0046": "Detective", "Q0048": "Corrective", "Q0050": "Compensating",
            "Q0044": "Deterrent", "Q0052": "Directive", "Q0041": "Physical",
        }
        for qid, answer in expected.items():
            question = self.bank[qid]
            self.assertEqual(question.options[question.correct_answer - 1], answer, qid)


class TestLessonRendering(unittest.TestCase):
    def setUp(self):
        self.module = curriculum.load_module("1.1")
        self.text = curriculum.render_lesson(self.module)

    def test_renders_all_sections_and_status(self):
        for section in self.module["concepts"]:
            self.assertIn(section["name"], self.text)
        label = curriculum.STATUS_LABELS[self.module["module_status"]]
        self.assertIn(f"Status: {label}", self.text.replace("\n", " "))
        self.assertIn("Caveats and limits of this lesson", self.text)
        self.assertIn("--exercise 1.1", self.text)

    def test_diagrams_have_text_descriptions(self):
        self.assertEqual(self.text.count("Text description:"), len(self.module["diagrams"]))

    def test_prose_wrapped_for_narrow_terminals(self):
        diagram_lines = {line for d in self.module["diagrams"] for line in d["text"].splitlines()}
        long_lines = [line for line in self.text.splitlines()
                      if len(line) > curriculum.WRAP_WIDTH and line not in diagram_lines]
        self.assertEqual(long_lines, [])


class TestExercise(unittest.TestCase):
    def setUp(self):
        self.module = curriculum.load_module("1.1")
        self.exercise = self.module["exercises"][0]

    def answers(self, pick):
        replies = []
        for item in self.exercise["items"]:
            for axis, accepted in zip(self.exercise["axes"], item["accepted"]):
                replies.append(str(axis["options"].index(pick(axis["options"], accepted)) + 1))
        return replies

    def run_with(self, replies):
        output = []
        replies = iter(replies)
        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as directory:
            os.chdir(directory)
            try:
                with patch("security_plus_engine.main.save_quiz_attempt") as save:
                    score = curriculum.run_exercise(self.module, input_func=lambda prompt: next(replies),
                                                    print_func=lambda *a: output.append(" ".join(map(str, a))))
                self.assertEqual(os.listdir(directory), [], "exercise must not write files")
            finally:
                os.chdir(previous)
        save.assert_not_called()
        return score, "\n".join(output)

    def test_all_accepted_answers_score_full(self):
        score, text = self.run_with(self.answers(lambda options, accepted: accepted[0]))
        self.assertEqual(score, len(self.exercise["items"]))
        self.assertIn("not saved", text)

    def test_wrong_answers_explained_and_invalid_input_retried(self):
        replies = ["0", "x"] + self.answers(lambda options, accepted: next(o for o in options if o not in accepted))
        score, text = self.run_with(replies)
        self.assertEqual(score, 0)
        self.assertIn("Please enter a number from 1 to 4.", text)
        self.assertIn("Not the best fit", text)
        self.assertEqual(text.count("Why:"), len(self.exercise["items"]))


class TestLessonCli(unittest.TestCase):
    def test_lessons_list(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(lessons=True)), 0)
        self.assertIn(f"{len(curriculum.load_index()['modules'])} of 28 objectives authored", out.getvalue())
        # Every authored module is complete (1.4 Parts A-C finished 2026-11-06).
        self.assertEqual(out.getvalue().count("[partial"), 0)
        self.assertEqual(len(curriculum.load_index()["modules"]), 28)  # all objectives authored
        self.assertNotIn("not started", out.getvalue())

    def test_lesson_print_and_unknown_lesson(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(lesson="1.1")), 0)
        self.assertIn("Objective 1.1", out.getvalue())
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(lesson="9.9")), 1)
        self.assertIn("No lesson module exists yet for objective 9.9", out.getvalue())

    def test_exercise_interrupt_exits_cleanly(self):
        with patch("builtins.input", side_effect=EOFError), patch("sys.stdout", new_callable=StringIO) as out, \
                patch("security_plus_engine.main.save_quiz_attempt") as save:
            self.assertEqual(cli_main(args(exercise="1.1")), 0)
        save.assert_not_called()
        self.assertIn("Nothing was saved", out.getvalue())

    def test_conflicting_modes_rejected(self):
        for bad in (args(lesson="1.1", exercise="1.1"), args(lessons=True, adaptive=True),
                    args(lesson="1.1", objective="1.1"), args(exercise="1.1", limit=3)):
            with self.subTest(bad=bad), patch("security_plus_engine.main.run_quiz") as quiz, \
                    patch("sys.stdout", new_callable=StringIO) as out:
                self.assertEqual(cli_main(bad), 2)
            quiz.assert_not_called()
            self.assertIn("Choose one mode", out.getvalue())

    def test_malformed_module_reports_validation_errors(self):
        broken = deepcopy(curriculum.load_module("1.1"))
        broken["concepts"][0]["source_refs"] = ["made-up"]
        with patch("security_plus_engine.curriculum.load_module", return_value=broken), \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(lesson="1.1")), 1)
        self.assertIn("failed validation", out.getvalue())
        self.assertIn("unknown source 'made-up'", out.getvalue())
        self.assertNotIn("--lessons to see", out.getvalue())

    def test_unloadable_module_reported_without_traceback(self):
        with patch("security_plus_engine.curriculum.load_module", side_effect=ValueError("bad path")), \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(lesson="1.1")), 1)
        self.assertIn("could not be loaded: bad path", out.getvalue())

    def test_quiz_marks_untracked_original_questions(self):
        # The test builds its own untracked item: Q0001 used to be one, but it now carries an independently reviewed
        # legacy revision (docs/completion/final-run/review-revisions-legacy.json), so it no longer exercises this path.
        from dataclasses import replace
        untracked = replace(next(q for q in QUESTIONS if q.purpose == "assessment"), question_id="Q9990",
                            content_review={})
        with patch("security_plus_engine.main.QUESTIONS", [untracked]), \
                patch("security_plus_engine.main.load_history", return_value=[]), \
                patch("security_plus_engine.main.save_quiz_attempt"), \
                patch("builtins.input", side_effect=["1", "sure"]), \
                patch("sys.stdout", new_callable=StringIO) as out:
            cli_main(args(limit=1))
        self.assertIn("Question 1:", out.getvalue())
        self.assertIn("Content review: not recorded (question predates review tracking)", out.getvalue())

    def test_quiz_shows_question_review_status(self):
        with patch("security_plus_engine.main.load_history", return_value=[]), \
                patch("security_plus_engine.main.save_quiz_attempt"), \
                patch("builtins.input", side_effect=["1", "sure"]), \
                patch("sys.stdout", new_callable=StringIO) as out:
            cli_main(args(objective="1.1", limit=1))
        first = next(q for q in QUESTIONS if q.objective_id == "1.1" and q.purpose == "assessment")
        label = curriculum.STATUS_LABELS[first.content_review["status"]]
        self.assertIn(f"Content review: {label}", out.getvalue())

    def test_objective_filter_asks_only_that_objective(self):
        with patch("security_plus_engine.main.load_history", return_value=[]), \
                patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("builtins.input", side_effect=["1", "sure"] * 3), \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(objective="1.1", limit=3)), 0)
        saved = save.call_args.args[0]
        self.assertEqual([r["question_id"] for r in saved], ["Q0034", "Q0035", "Q0036"])
        self.assertTrue(all(r["objective_id"] == "1.1" for r in saved))
        self.assertIn("You have 3 questions.", out.getvalue())

    def test_unknown_objective_rejected_without_quiz(self):
        with patch("security_plus_engine.main.run_quiz") as quiz, patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(objective="9.9")), 1)
        quiz.assert_not_called()
        self.assertIn("Unknown objective 9.9", out.getvalue())


if __name__ == "__main__":
    unittest.main()


class TestRetiredConcepts(unittest.TestCase):
    """Retired legacy concepts (replaced_by) are out of scope for lessons and cannot be taught."""

    def test_https_legacy_concept_is_retired_not_in_scope(self):
        blueprint = curriculum.load_blueprint()
        self.assertEqual(blueprint["4.1"]["retired"], {"4.1-C01": "4.5-C01"})
        self.assertNotIn("4.1-C01", [c for c in blueprint["4.1"]["concepts"] if c not in blueprint["4.1"]["retired"]])

    def test_teaching_a_retired_concept_is_rejected(self):
        import copy
        blueprint = curriculum.load_blueprint()
        module = copy.deepcopy(curriculum.load_module("4.5"))
        fake = copy.deepcopy(blueprint)
        fake["4.5"]["retired"] = {"4.5-C02": "4.5-C29"}
        errors = curriculum.validate_module(module, fake, QUESTIONS)
        self.assertTrue(any("retired concepts cannot be taught" in e for e in errors), errors)

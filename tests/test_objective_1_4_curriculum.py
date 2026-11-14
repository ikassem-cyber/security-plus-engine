"""Objective 1.4, complete: Parts A (encryption foundations), B (tools, obfuscation, hashing, signatures,
blockchain) and C (PKI, key escrow, certificates): module, coverage, question guards, integration.

Structural and statistical guards only; they cannot prove cryptographic accuracy. The module's
review record states what review happened (AI agent review, not human/SME verification).
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import Counter
from io import StringIO
import json
from pathlib import Path
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from security_plus_engine import coverage, curriculum, workflow, web_service
from security_plus_engine.main import QUESTIONS, main as cli_main

ROOT = Path(__file__).resolve().parents[1]
QDIR = ROOT / "src/security_plus_engine/data/questions"
PART_A = ["1.4-C01", "1.4-C02"] + [f"1.4-C{n:02d}" for n in range(4, 16)] + ["1.4-C41"]
PART_B = [f"1.4-C{n:02d}" for n in range(16, 29)] + ["1.4-C42"]
PART_C = ["1.4-C03"] + [f"1.4-C{n:02d}" for n in range(29, 41)] + ["1.4-C43"]
NEW_IDS = [f"Q{n:04d}" for n in range(242, 276)]
CHECK_IDS = [f"Q{n:04d}" for n in range(276, 291)]
B_IDS = [f"Q{n:04d}" for n in range(291, 321)]
B_CHECK_IDS = [f"Q{n:04d}" for n in range(321, 335)]
C_IDS = [f"Q{n:04d}" for n in range(335, 366)]
C_CHECK_IDS = [f"Q{n:04d}" for n in range(366, 380)]
TAUGHT = PART_A + PART_B + PART_C
UNSOURCED = {"1.4-C04", "1.4-C05", "1.4-C06", "1.4-C07", "1.4-C08", "1.4-C09", "1.4-C10",
             "1.4-C17", "1.4-C19", "1.4-C21", "1.4-C22", "1.4-C26", "1.4-C28", "1.4-C42",
             "1.4-C33", "1.4-C39"}
CUES = re.compile(r"\b(BEST|MOST|FIRST|MAIN|MAINLY|PRIMARILY|LEAST|NEXT|EASIEST|BOTH)\b")
BANK = {q.question_id: q for q in QUESTIONS}


def records(name):
    return json.loads((QDIR / name).read_text(encoding="utf-8"))


def args(**overrides):
    values = dict(adaptive=False, limit=None, objective=None, lessons=False, lesson=None, exercise=None, coverage=None)
    values.update(overrides)
    return SimpleNamespace(**values)


class ModuleTests(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = curriculum.load_module("1.4")

    def test_validates_as_a_complete_module(self):
        self.assertEqual(curriculum.validate_module(self.module, self.blueprint, QUESTIONS), [])
        self.assertEqual(self.module["scope"], {"status": "complete"})
        self.assertEqual(sorted(c["concept_id"] for c in self.module["concepts"]), sorted(TAUGHT))
        self.assertEqual(set(TAUGHT), set(self.blueprint["1.4"]["concepts"]))
        self.assertNotIn("Scope: PARTIAL", curriculum.render_lesson(self.module))

    def test_every_official_item_taught_and_assessed(self):
        rows = [r for r in coverage.item_status(coverage.load_matrix(), QUESTIONS) if r["objective_id"] == "1.4"]
        self.assertEqual(len(rows), 42)
        for row in rows:
            with self.subTest(item=row["item_id"]):
                self.assertTrue(row["taught"] and row["assessed"])

    def test_definition_basis_is_honest(self):
        basis = {c["concept_id"]: c["definition_basis"] for c in self.module["concepts"]}
        c1 = Path(__file__).resolve().parents[1] / "docs" / "phase3" / "c1"
        upgraded = {c for p in sorted(c1.glob("applied*.json"))
                    for c in json.loads(p.read_text(encoding="utf-8"))["applied"]["upgraded"]}  # documented C1 upgrades
        self.assertEqual({c for c, b in basis.items() if b == "official_term_only"}, UNSOURCED - upgraded)
        caveats = " ".join(self.module["caveats"]).lower()
        for concept in self.module["concepts"]:
            if concept["definition_basis"] == "official_term_only":
                self.assertIn(concept["name"].lower(), caveats)
        self.assertIn("404", caveats)
        self.assertIn("rfc 9846", caveats, "the obsolete-RFC finding is disclosed")
        for term in ("hardware security module", "secure enclave", "tokenization", "data masking", "key stretching", "obfuscation"):
            self.assertIn(term, caveats, "each NIST 404 is disclosed")

    def test_supplemental_agent_written_concepts_are_not_called_official_terms(self):
        by_id = {c["concept_id"]: c for c in self.module["concepts"]}
        self.assertEqual(curriculum.definition_note(by_id["1.4-C39"]), curriculum.SUPPLEMENTAL_NOTE)  # pinning
        self.assertEqual(curriculum.definition_note(by_id["1.4-C33"]), curriculum.OFFICIAL_TERM_NOTE)  # third-party
        self.assertIsNone(curriculum.definition_note(by_id["1.4-C29"]))
        rendered = " ".join(curriculum.render_lesson(self.module).split())
        self.assertIn(curriculum.SUPPLEMENTAL_NOTE, rendered)

    def test_sources_are_official_or_fetched_primary_references(self):
        self.assertEqual(Counter(s["authority"] for s in self.module["sources"])["official_objective"], 1)
        for source in self.module["sources"]:
            self.assertTrue(source["url"].startswith(("https://csrc.nist.gov/", "https://assets.ctfassets.net/", "https://www.rfc-editor.org/",
                                                      # Phase 3 C1 primary publishers (fetched, docs/phase3/c1)
                                                      "https://nvlpubs.nist.gov/", "https://www.wi-fi.org/", "https://attack.mitre.org/",
                                                      "https://standards.ieee.org/", "https://eur-lex.europa.eu/", "https://www.cisa.gov/",
                                                      "https://www.iana.org/", "https://learn.microsoft.com/",
                                                      "https://www.archives.gov/", "https://www.law.cornell.edu/",
                                                      "https://cheatsheetseries.owasp.org/", "https://owasp.org/", "https://cwe.mitre.org/", "https://docs.aws.amazon.com/", "https://docs.oasis-open.org/", "https://www.wipo.int/", "https://www.cisco.com/",
                                                      "https://support.apple.com/")), source["id"])

    def test_sections_and_question_lists(self):
        self.assertEqual([q for s in self.module["sections"] for q in s["knowledge_checks"]], CHECK_IDS + B_CHECK_IDS + C_CHECK_IDS)
        self.assertEqual(sorted(BANK[q].concept_id for q in CHECK_IDS + B_CHECK_IDS + C_CHECK_IDS), sorted(TAUGHT))
        self.assertEqual(self.module["check_questions"], ["Q0003"] + NEW_IDS + B_IDS + C_IDS)

    def test_key_use_diagram_states_the_core_rules(self):
        table = next(d for d in self.module["diagrams"] if d["title"] == "Who uses which key")["text"]
        self.assertIn("Confidential message A->B   B's PUBLIC key          B's PRIVATE key", table)
        self.assertIn("Signed message from A       A's PRIVATE key         A's PUBLIC key", table)


class QuestionQualityTests(unittest.TestCase):
    def setUp(self):
        self.assessment = records("domain_1_objective_1_4_part_a.json")
        self.checks = records("domain_1_objective_1_4_part_a_checks.json")

    def test_ids_mapping_and_purpose(self):
        self.assertEqual([r["question_id"] for r in self.assessment], NEW_IDS)
        self.assertEqual([r["question_id"] for r in self.checks], CHECK_IDS)
        for r in self.assessment + self.checks:
            self.assertEqual((r["domain"], r["objective_id"]), ("1.0", "1.4"))
            self.assertIn(r["concept_id"], PART_A)

    def test_two_or_more_assessment_questions_per_taught_concept(self):
        counts = Counter(r["concept_id"] for r in self.assessment)
        counts["1.4-C11"] += 1  # Q0003, the original symmetric-encryption question
        self.assertEqual(set(counts), set(PART_A))
        self.assertGreaterEqual(min(counts.values()), 2)
        self.assertLessEqual(max(counts.values()), 3)

    def test_every_option_explained_and_cues_reasoned(self):
        for r in self.assessment + self.checks:
            with self.subTest(question=r["question_id"]):
                self.assertEqual(len(set(r["options"])), 4)
                self.assertEqual(len(r["option_explanations"]), 4)
                if CUES.search(r["prompt"]):
                    self.assertTrue(r.get("selection_explanation", "").strip())
                self.assertEqual(r["source"], "Original Security+ SY0-701 practice question")
                self.assertFalse(r["content_review"]["independently_verified"])

    def test_answer_positions_and_lengths_are_not_give_aways(self):
        for batch in (self.assessment, self.checks):
            self.assertLessEqual(max(Counter(r["correct_answer"] for r in batch).values()) / len(batch), 0.4)
            key = lambda r: len(r["options"][r["correct_answer"] - 1])
            self.assertLessEqual(sum(key(r) >= max(map(len, r["options"])) for r in batch) / len(batch), 0.25)
            self.assertLessEqual(sum(key(r) <= min(map(len, r["options"])) for r in batch) / len(batch), 0.35)

    def test_assessment_is_scenario_based(self):
        self.assertTrue(all(r["question_type"] == "scenario" for r in self.assessment))

    def test_original_q0003_is_unchanged(self):
        # Q0003 now carries the reviewed legacy revision (docs/completion/final-run/review-revisions-legacy.json:
        # verdict approve, no text change). Its original fields must be unchanged and content_review must be exactly
        # the legacy-final reviewed record (AI review only, not independently verified).
        original = next(r for r in records("domain_1.json") if r["question_id"] == "Q0003")
        expected = {
            "question_id": "Q0003", "domain": "1.0", "objective_id": "1.4", "concept_id": "1.4-C11",
            "difficulty": "foundational", "question_type": "MCQ",
            "prompt": "Which cryptographic method uses the same secret key to encrypt and decrypt data?",
            "options": ["Asymmetric encryption", "Hashing", "Symmetric encryption", "Digital signatures"],
            "correct_answer": 3,
            "explanation": "Symmetric encryption uses the same secret key for encryption and decryption.",
            "source": "Original sample question",
            "option_explanations": [
                "Asymmetric encryption uses a related public/private key pair rather than one shared secret.",
                "Hashing produces a digest; it is not reversible encryption with a decryption key.",
                "Symmetric encryption uses the same secret key for encryption and decryption.",
                "Digital signatures use a private signing key and public verification key to support authenticity "
                "and integrity, not shared-key encryption."],
        }
        self.assertEqual({k: v for k, v in original.items() if k != "content_review"}, expected)
        self.assertEqual(original["content_review"], {"batch": "legacy-final", "status": "independent_agent_reviewed",
                                                      "independently_verified": False})


class PartBQuestionQualityTests(QuestionQualityTests):
    def setUp(self):
        self.assessment = records("domain_1_objective_1_4_part_b.json")
        self.checks = records("domain_1_objective_1_4_part_b_checks.json")

    def test_ids_mapping_and_purpose(self):
        self.assertEqual([r["question_id"] for r in self.assessment], B_IDS)
        self.assertEqual([r["question_id"] for r in self.checks], B_CHECK_IDS)
        for r in self.assessment + self.checks:
            self.assertEqual((r["domain"], r["objective_id"]), ("1.0", "1.4"))
            self.assertIn(r["concept_id"], PART_B)

    def test_two_or_more_assessment_questions_per_taught_concept(self):
        counts = Counter(r["concept_id"] for r in self.assessment)
        self.assertEqual(set(counts), set(PART_B))
        self.assertGreaterEqual(min(counts.values()), 2)
        self.assertLessEqual(max(counts.values()), 3)

    def test_original_q0003_is_unchanged(self):
        self.skipTest("Part A only")

    def test_key_concept_distinctions(self):
        bank = {r["question_id"]: r for r in self.assessment}
        key = lambda qid: bank[qid]["options"][bank[qid]["correct_answer"] - 1].lower()
        self.assertIn("pin", key("Q0292"), "TPM-only unlock is fixed by adding a pre-boot PIN")
        self.assertIn("private key", key("Q0312"), "signatures are made with the signer's private key")
        self.assertIn("not be secret", key("Q0311"), "salts are non-secret (NIST SP 800-63-4)")
        self.assertIn("collision", key("Q0309"))
        self.assertIn("static", key("Q0306"))

class PartCQuestionQualityTests(PartBQuestionQualityTests):
    def setUp(self):
        self.assessment = records("domain_1_objective_1_4_part_c.json")
        self.checks = records("domain_1_objective_1_4_part_c_checks.json")

    def test_ids_mapping_and_purpose(self):
        self.assertEqual([r["question_id"] for r in self.assessment], C_IDS)
        self.assertEqual([r["question_id"] for r in self.checks], C_CHECK_IDS)
        for r in self.assessment + self.checks:
            self.assertEqual((r["domain"], r["objective_id"]), ("1.0", "1.4"))
            self.assertIn(r["concept_id"], PART_C)

    def test_two_or_more_assessment_questions_per_taught_concept(self):
        counts = Counter(r["concept_id"] for r in self.assessment)
        self.assertEqual(set(counts), set(PART_C))
        self.assertGreaterEqual(min(counts.values()), 2)
        self.assertLessEqual(max(counts.values()), 3)

    def test_key_concept_distinctions(self):
        bank = {r["question_id"]: r for r in self.assessment}
        key = lambda qid: bank[qid]["options"][bank[qid]["correct_answer"] - 1].lower()
        self.assertEqual(key("Q0354"), "shop.example.com", "a wildcard matches one left-most label (RFC 9525)")
        self.assertIn("csr", key("Q0348").replace("certificate signing request", "csr"))
        self.assertIn("offline", key("Q0336"))
        self.assertIn("stapling", key("Q0362"))
        self.assertIn("intermediate", key("Q0346"))

class IntegrationTests(unittest.TestCase):
    def test_cli_lesson_shows_complete_scope_and_all_sections(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(lesson="1.4")), 0)
        text = out.getvalue()
        self.assertNotIn("Scope: PARTIAL", text)
        for concept in curriculum.load_module("1.4")["concepts"]:
            self.assertIn(concept["name"], text)

    def test_cli_exercises_run_and_save_nothing(self):
        module = curriculum.load_module("1.4")
        replies = [str(e["axes"][0]["options"].index(i["accepted"][0][0]) + 1) for e in module["exercises"] for i in e["items"]]
        with patch("builtins.input", side_effect=replies), patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("security_plus_engine.history.save_history") as save2, patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(exercise="1.4")), 0)
        save.assert_not_called()
        save2.assert_not_called()
        self.assertEqual(out.getvalue().count("Correct"), len(replies))

    def test_guided_study_and_web_service_see_all_parts(self):
        session = workflow.StudySession(curriculum.load_module("1.4"), BANK)
        self.assertEqual(session.current()["section_id"], "1.4-S01")
        checks = [q for _, qs in web_service.knowledge_checks(web_service.load_lesson("1.4")) for q in qs]
        self.assertEqual([q.question_id for q in checks], CHECK_IDS + B_CHECK_IDS + C_CHECK_IDS)
        row = next(o for o in web_service.dashboard([])["objectives"] if o["objective_id"] == "1.4")
        self.assertEqual((row["has_lesson"], row["questions"], row["concepts_with_questions"]), (True, 142 + __import__("tests.test_curriculum", fromlist=["x"]).installed_count("1.4"), 43))  # 96 module + 32 acronym supplement/crypto batch + 14 hard-bank items

    def test_progress_reports_all_1_4_concepts_questioned(self):
        row = next(o for o in web_service.dashboard([])["objectives"] if o["objective_id"] == "1.4")
        self.assertEqual((row["concepts"], row["concepts_with_questions"]), (43, 43))

if __name__ == "__main__":
    unittest.main()

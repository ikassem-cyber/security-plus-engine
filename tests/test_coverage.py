"""Official-item coverage matrix: traceability, mapping rules, status dimensions and CLI.

The PDF itself is not redistributed. Set SY0701_PDF=/path/to/objectives.pdf to also
re-extract the outline and check it word-for-word against the transcription.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest
from tests.evidence_ctx import ctx as _ctx  # CDX3: required evidence context
from unittest.mock import patch

from security_plus_engine import coverage, curriculum
from security_plus_engine.main import QUESTIONS, main as cli_main

ROOT = Path(__file__).resolve().parents[1]
TSV = ROOT / "docs/sources/sy0-701-v5-objectives.tsv"
INVENTORY = json.loads((ROOT / "src/security_plus_engine/data/sy0_701_acronyms.json").read_text(encoding="utf-8"))
EXPECTED_COUNTS = {
    "1.1": 12, "1.2": 36, "1.3": 21, "1.4": 42, "2.1": 22, "2.2": 32, "2.3": 29, "2.4": 47, "2.5": 20,
    "3.1": 35, "3.2": 34, "3.3": 30, "3.4": 30, "4.1": 41, "4.2": 12, "4.3": 38, "4.4": 23, "4.5": 33,
    "4.6": 41, "4.7": 24, "4.8": 21, "4.9": 13, "5.1": 36, "5.2": 38, "5.3": 20, "5.4": 24, "5.5": 21, "5.6": 22,
}
# Concepts with no official item: explicitly supplemental certificate topics and the HTTPS pair.
UNLINKED_CONCEPTS = {"1.4-C37", "1.4-C38", "1.4-C39", "4.1-C01", "4.5-C01"}


def args(**overrides):
    values = dict(adaptive=False, limit=None, objective=None, lessons=False, lesson=None, exercise=None, coverage=None)
    values.update(overrides)
    return SimpleNamespace(**values)


class TestMatrixTraceability(unittest.TestCase):
    def setUp(self):
        self.matrix = coverage.load_matrix()
        self.blueprint = curriculum.load_blueprint()
        self.items = {i["item_id"]: i for i in self.matrix["items"]}

    def test_matrix_validates_against_blueprint_inventory_and_transcription(self):
        self.assertEqual(coverage.validate_matrix(self.matrix, self.blueprint, INVENTORY, TSV), [])

    def test_source_is_the_recorded_v5_pdf(self):
        recorded = json.loads((ROOT / "src/security_plus_engine/data/sy0_701_coverage.json").read_text())["source"]
        self.assertEqual(self.matrix["source"]["pdf_sha256"], recorded["sha256"])
        self.assertEqual(self.matrix["source"]["document_version"], "5.0")
        self.assertIn("not independently human-verified", self.matrix["source"]["method"])

    def test_item_counts_per_objective(self):
        self.assertEqual(dict(Counter(i["objective_id"] for i in self.matrix["items"])), EXPECTED_COUNTS)
        self.assertEqual(len(self.matrix["items"]), 797)

    def test_matrix_is_reproducible_from_builder(self):
        sys.path.insert(0, str(ROOT / "tools"))
        try:
            import build_coverage_matrix
            self.assertEqual(build_coverage_matrix.build(), self.matrix)
        finally:
            sys.path.remove(str(ROOT / "tools"))

    def test_every_item_mapped_and_unlinked_concepts_are_only_supplemental(self):
        effective = coverage.effective_concepts(self.matrix["items"])
        self.assertTrue(all(effective.values()))
        linked = {cid for ids in effective.values() for cid in ids}
        all_concepts = {cid for o in self.blueprint.values() for cid in o["concepts"]}
        self.assertEqual(all_concepts - linked, UNLINKED_CONCEPTS)

    def test_selected_official_structure(self):
        """Spot checks read directly from PDF page 4 and 8 (structure that is easy to garble)."""
        def children(path):
            return [i["text"] for i in self.matrix["items"] if i["path"].startswith(path + " / ")
                    and i["path"].count(" / ") == path.count(" / ") + 1]
        self.assertEqual(children("Zero Trust / Control Plane"),
                         ["Adaptive identity", "Threat scope reduction", "Policy-driven access control",
                          "Policy Administrator", "Policy Engine"])
        self.assertEqual(children("Zero Trust / Data Plane"),
                         ["Implicit trust zones", "Subject/System", "Policy Enforcement Point"])
        air = next(i for i in self.matrix["items"] if i["text"] == "Air-gapped")
        self.assertEqual((air["objective_id"], air["level"]), ("3.1", 4))
        self.assertTrue(air["path"].endswith("Physical isolation / Air-gapped"))
        steg = next(i for i in self.matrix["items"] if i["text"] == "Steganography")
        self.assertEqual(steg["path"], "Obfuscation / Steganography")  # drawn with 'o' but level 2

    def test_repeated_names_map_by_parent(self):
        def concept(oid, path):
            return next(i for i in self.matrix["items"] if i["objective_id"] == oid and i["path"] == path)["concept_ids"]
        self.assertEqual(concept("5.1", "Policies / Change management"), ["5.1-C09"])
        self.assertEqual(concept("5.1", "Procedures / Change management"), ["5.1-C14"])
        self.assertEqual(concept("2.5", "Hardening techniques / Encryption"), ["2.5-C13"])
        self.assertEqual(concept("2.5", "Encryption"), ["2.5-C06"])

    def test_acronyms_split_objective_text_from_appendix_vocabulary(self):
        rows = {r["term"] + "|" + r["entry_id"]: r for r in self.matrix["acronyms"]}
        by_term = {}
        for r in self.matrix["acronyms"]:
            by_term.setdefault(r["term"], []).append(r)
        self.assertEqual(len(self.matrix["acronyms"]), 327)
        self.assertEqual(by_term["SIEM"][0]["objective_text_match"], "acronym")
        self.assertEqual(by_term["SHTTP"][0]["objective_text_match"], "appendix_only")
        self.assertIn("4.3-T22", by_term["CVE"][0]["item_ids"])
        usage = Counter(r["objective_text_match"] for r in rows.values())
        self.assertEqual(usage, Counter({"appendix_only": 233, "acronym": 81, "expansion": 13}))
        # Spelling and plural variants found in review: inventory "SE Linux" vs official "SELinux",
        # "Certificate Authority" vs official "Certificate authorities".
        self.assertEqual(by_term["SE Linux"][0]["item_ids"], ["4.5-T18"])
        self.assertEqual((by_term["CA"][0]["objective_text_match"], by_term["CA"][0]["item_ids"]), ("expansion", ["1.4-T35"]))


class TestMatrixValidationRejectsDefects(unittest.TestCase):
    def setUp(self):
        self.matrix = coverage.load_matrix()
        self.blueprint = curriculum.load_blueprint()

    def assertRejected(self, mutate, fragment, **kwargs):
        broken = deepcopy(self.matrix)
        mutate(broken)
        errors = coverage.validate_matrix(broken, self.blueprint, **kwargs)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def item(self, matrix, item_id):
        return next(i for i in matrix["items"] if i["item_id"] == item_id)

    def test_cross_objective_concept(self):
        self.assertRejected(lambda m: self.item(m, "1.1-T02").update(concept_ids=["1.2-C01"]), "does not belong to objective 1.1")

    def test_unmapped_leaf(self):
        self.assertRejected(lambda m: self.item(m, "1.1-T02").update(concept_ids=[], mapping_basis="unmapped"), "mapping_basis must be one of")

    def test_leaf_cannot_rely_on_children(self):
        self.assertRejected(lambda m: self.item(m, "1.1-T02").update(concept_ids=[], mapping_basis="children"), "only grouping headings")

    def test_kind_page_and_duplicate_ids_checked(self):
        self.assertRejected(lambda m: self.item(m, "1.2-T27").update(kind="leaf"), "kind must be heading")
        self.assertRejected(lambda m: self.item(m, "1.2-T20").update(kind="heading"), "kind must be leaf")
        self.assertRejected(lambda m: self.item(m, "1.2-T20").update(concept_ids=["1.2-C21", "1.2-C21"]), "duplicate concept_ids")
        self.assertRejected(lambda m: self.item(m, "1.2-T20").update(page=9), "differs from transcription", transcription_path=TSV)
        broken = deepcopy(self.matrix)
        self.item(broken, "1.2-T20").pop("concept_ids")
        self.assertTrue(any("concept_ids must be a list" in e for e in coverage.validate_matrix(broken, self.blueprint)))
        self.item(broken, "1.2-T20")["concept_ids"] = None  # must be reported, not raise TypeError
        self.assertTrue(any("concept_ids must be a list" in e for e in coverage.validate_matrix(broken, self.blueprint)))

    def test_heading_roles_enforced(self):
        # Risk register is substantive: it may not hide behind its children.
        self.assertRejected(lambda m: next(i for i in m["items"] if i["text"] == "Risk register").update(mapping_basis="children"),
                            "only grouping headings")
        self.assertRejected(lambda m: self.item(m, "1.1-T01").update(mapping_basis="missing_concept"), "only for substantive headings")
        self.assertRejected(lambda m: self.item(m, "1.1-T01").pop("heading_role"), "heading_role must be one of")

    def test_heading_with_no_mapped_descendants(self):
        def mutate(m):
            for i in m["items"]:
                if i["objective_id"] == "1.1" and i["path"].startswith("Categories /"):
                    i["concept_ids"], i["mapping_basis"] = [], "children"
        self.assertRejected(mutate, "1.1-T01: not mapped directly or through children")

    def test_manual_needs_note(self):
        self.assertRejected(lambda m: next(i for i in m["items"] if i["mapping_basis"] == "manual").pop("mapping_note"), "needs a mapping_note")

    def test_non_sequential_ids(self):
        self.assertRejected(lambda m: self.item(m, "1.1-T02").update(item_id="1.1-T99"), "sequential")

    def test_transcription_drift(self):
        self.assertRejected(lambda m: self.item(m, "1.1-T02").update(text="Technical controls"), "differs from transcription", transcription_path=TSV)

    def test_missing_or_stale_acronym_rows(self):
        self.assertRejected(lambda m: m["acronyms"].pop(), "every appendix row exactly once", inventory=INVENTORY)
        self.assertRejected(lambda m: m["acronyms"][0].update(disposition="supplemental"), "out of date", inventory=INVENTORY)
        self.assertRejected(lambda m: m["acronyms"][0].update(item_ids=[]), "exactly when", inventory=INVENTORY)


class TestStatusDimensions(unittest.TestCase):
    def setUp(self):
        self.matrix = coverage.load_matrix()
        self.rows = {r["item_id"]: r for r in coverage.item_status(self.matrix, QUESTIONS)}

    def test_dimensions_are_independent(self):
        pilot = self.rows["1.1-T07"]  # Preventive
        self.assertEqual((pilot["mapped"], pilot["taught"], pilot["assessed"]), (True, True, True))
        from tests.test_curriculum import installed_count
        self.assertEqual(pilot["question_count"], 2 + installed_count(concept="1.1-C05"))
        self.assertIsNone(pilot["evidence_supported"])  # no history supplied
        actor = next(r for r in self.rows.values() if r["objective_id"] == "2.1" and r["text"] == "Nation-state")
        self.assertEqual((actor["mapped"], actor["taught"], actor["assessed"]), (True, True, True))  # 2.1 lesson added 2026-11-07
        vector = self.rows["3.4-T02"]  # every objective now has a lesson module (28 of 28)
        self.assertEqual((vector["mapped"], vector["taught"], vector["assessed"]), (True, True, True))
        self.assertIsNotNone(vector["reviewed"])  # taught, so it has a combined review status

    def test_review_status_is_the_lowest_involved(self):
        self.assertEqual(self.rows["1.1-T07"]["reviewed"], curriculum.load_module("1.1")["module_status"])

    def test_heading_rolls_up_children(self):
        heading = self.rows["1.1-T06"]  # Control types
        # 12 + 4 reviewed hard-bank items (Q2351+), plus completion-plan items: recount on the bank WITHOUT them.
        from tests.test_curriculum import installed_batch_ids
        ids = set(installed_batch_ids())
        base = {r["item_id"]: r for r in coverage.item_status(coverage.load_matrix(),
                                                              [q for q in QUESTIONS if q.question_id not in ids])}
        self.assertEqual(base["1.1-T06"]["question_count"], 16)
        self.assertGreaterEqual(heading["question_count"], 16)
        self.assertTrue(heading["taught"])

    def test_evidence_from_history_without_writing(self):
        now = datetime(2026, 11, 10, tzinfo=timezone.utc)
        # cycle 7 (engine-notes section 19): records carry the learner's answer, as every writer stores it
        key = {q.question_id: q.correct_answer for q in QUESTIONS}
        history = [
            {"question_id": "Q0042", "concept_id": "1.1-C05", "objective_id": "1.1", "correct": True,
             "answer": key["Q0042"], "confidence": "sure", "timestamp": (now - timedelta(days=3)).isoformat()},
            {"question_id": "Q0043", "concept_id": "1.1-C05", "objective_id": "1.1", "correct": True,
             "answer": key["Q0043"], "confidence": "sure", "timestamp": (now - timedelta(days=1)).isoformat()},
        ]
        snapshot = deepcopy(history)
        with patch("security_plus_engine.history.save_history") as save:
            rows = {r["item_id"]: r for r in coverage.item_status(self.matrix, QUESTIONS, history=history, now=now,
                                                                    context=_ctx(history, now))}
        save.assert_not_called()
        self.assertEqual(history, snapshot)
        self.assertTrue(rows["1.1-T07"]["evidence_supported"])
        self.assertFalse(rows["1.1-T08"]["evidence_supported"])
        self.assertFalse(rows["1.1-T06"]["evidence_supported"])  # heading needs every child concept

    def test_report_states_limits(self):
        text = coverage.render_report(list(self.rows.values()))
        self.assertIn("not human-verified", text)
        self.assertIn("not proof of mastery", text)
        self.assertIn("Total | 797 | 797 | 0 |", text)
        self.assertIn("missing_concept = a testable heading with no concept of its own", text)
        self.assertIn("counts are per linked concept", text)

    def test_former_gaps_resolved_by_concepts_or_documented_exceptions(self):
        self.assertEqual([r for r in self.rows.values() if r["missing_concept"]], [])
        # All 28 objectives now have lesson modules, so every mapped item is also taught: no mapped-but-untaught remain.
        self.assertEqual([r["item_id"] for r in self.rows.values() if r["mapped"] and not r["taught"]], [])
        exceptions = [i for i in self.matrix["items"] if i.get("mapping_note", "").startswith("Reviewed exception")]
        # Four former gaps plus three borderline grouping headings recorded after the batch 3 review.
        self.assertEqual(sorted(i["item_id"] for i in exceptions),
                         ["2.3-T20", "3.3-T08", "4.6-T11", "5.3-T07", "5.4-T01", "5.5-T19", "5.6-T05"])
        self.assertTrue(all(i["heading_role"] == "grouping" and i["mapping_basis"] == "children" for i in exceptions))

    def test_missing_concept_status_dimensions(self):
        """No live gaps remain, so check the behavior on a synthetic gap."""
        broken = deepcopy(self.matrix)
        register = next(i for i in broken["items"] if i["text"] == "Risk register")
        register.update(concept_ids=[], mapping_basis="missing_concept")
        rows = {r["item_id"]: r for r in coverage.item_status(broken, QUESTIONS)}
        row = rows[register["item_id"]]
        self.assertEqual((row["mapped"], row["missing_concept"], row["taught"], row["assessed"]), (False, True, False, False))
        self.assertIn("Total | 797 | 796 | 1 |", coverage.render_report(list(rows.values())))

    def test_heading_concepts_link_exactly_their_official_descendants(self):
        blueprint = json.loads((ROOT / "src/security_plus_engine/data/sy0_701_objectives.json").read_text())
        concepts = {c["concept_id"]: c for d in blueprint["domains"] for o in d["objectives"] for c in o["concepts"]}
        items = self.matrix["items"]
        for index, item in enumerate(items):
            if item.get("heading_role") != "substantive":
                continue
            cid = item["concept_ids"][0]
            descendants = set()
            for child in items[index + 1:]:
                if child["objective_id"] != item["objective_id"] or child["level"] <= item["level"]:
                    break
                descendants |= set(child["concept_ids"])
            same_objective = {c for c in concepts[cid]["related_concepts"] if c.startswith(item["objective_id"] + "-")}
            with self.subTest(heading=item["path"]):
                self.assertEqual(same_objective, descendants - {cid})

    def test_invalid_lesson_module_blocks_coverage(self):
        broken = curriculum.load_module("1.1")
        broken["concepts"][0]["definition"] = ""
        real = curriculum.load_module
        with patch("security_plus_engine.curriculum.load_module", side_effect=lambda oid, d=None: broken if oid == "1.1" else real(oid)):
            with self.assertRaisesRegex(ValueError, "failed validation"):
                coverage.item_status(self.matrix, QUESTIONS)


class TestCoverageCli(unittest.TestCase):
    def test_coverage_report_reads_history_only(self):
        with patch("security_plus_engine.main.load_history", return_value=[]) as load, \
                patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(coverage="1.2")), 0)
        load.assert_called_once()
        save.assert_not_called()
        self.assertIn("Items in 1.2:", out.getvalue())
        self.assertIn("1.2-T08 Zero Trust", out.getvalue())

    def test_corrupt_history_and_invalid_matrix_reported(self):
        with patch("security_plus_engine.main.load_history", side_effect=ValueError("Study history must contain a list.")), \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(coverage="ALL")), 1)
        self.assertIn("Could not read study history", out.getvalue())
        broken = coverage.load_matrix()
        broken["items"][1]["concept_ids"] = ["9.9-C01"]
        with patch("security_plus_engine.coverage.load_matrix", return_value=broken), \
                patch("security_plus_engine.main.load_history") as load, patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(coverage="ALL")), 1)
        load.assert_not_called()
        self.assertIn("failed validation", out.getvalue())

    def test_unknown_objective_and_conflicts(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(coverage="9.9")), 1)
        self.assertIn("Unknown objective 9.9", out.getvalue())
        with patch("sys.stdout", new_callable=StringIO):
            self.assertEqual(cli_main(args(coverage="ALL", lesson="1.1")), 2)


@unittest.skipUnless(os.environ.get("SY0701_PDF"), "set SY0701_PDF to the official v5.0 PDF to re-extract")
class TestAgainstPdf(unittest.TestCase):
    def test_reextraction_matches_transcription_word_for_word(self):
        sys.path.insert(0, str(ROOT / "tools"))
        try:
            import official_objectives
            from pdf_text import extract
        finally:
            sys.path.remove(str(ROOT / "tools"))
        runs = extract(os.environ["SY0701_PDF"], 4, 16)
        items, titles = official_objectives.parse(runs)
        official_objectives.outline(items)
        matrix = coverage.load_matrix()
        self.assertEqual([(i["objective_id"], i["level"], i["path"]) for i in items],
                         [(i["objective_id"], i["level"], i["path"]) for i in matrix["items"]])
        body = Counter(w for _, _, y, t in runs if 40 <= y <= 700 for w in re.findall(r"[A-Za-z0-9]+", t))
        used = Counter(w for i in items for w in re.findall(r"[A-Za-z0-9]+", i["text"]))
        for text in titles.values():
            used.update(re.findall(r"[A-Za-z0-9]+", text))
        for _, x, y, t in runs:
            if 40 <= y <= 700 and (re.fullmatch(r"\s*[1-5]\.\d\s*", t) or (x < 100 and re.match(r"[1-5]\.0 ", t.strip()))
                                   or t.strip() == "and Oversight"):
                used.update(re.findall(r"[A-Za-z0-9]+", t))
        self.assertEqual(body - used, Counter({"o": 94}))  # only level-3 bullet glyphs
        self.assertEqual(used - body, Counter())
        blueprint = curriculum.load_blueprint()
        self.assertEqual({oid: t.rstrip(".") for oid, t in titles.items()},
                         {oid: o["title"].rstrip(".") for oid, o in blueprint.items()})


if __name__ == "__main__":
    unittest.main()

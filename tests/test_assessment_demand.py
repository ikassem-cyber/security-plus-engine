"""Phase 3 B6 — measured assessment demand (heuristic). Calibration examples are real bank items whose demand was
judged by reading them (AI judgement, not SME); the classifier must keep agreeing with them."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import unittest

from security_plus_engine import assessment_demand as ad
from security_plus_engine.main import QUESTIONS

BY_ID = {q.question_id: q for q in QUESTIONS}
EXPECTED = {
    # labelled scenario/medium but one-line recall
    "Q1442": "recall", "Q1391": "recall", "Q1190": "recall",
    # short why/how/difference
    "Q0882": "understanding", "Q2173": "understanding", "Q1443": "understanding",
    # a described situation that only asks to name or classify it
    "Q1201": "understanding", "Q1828": "understanding", "Q1909": "understanding",
    # situations that require a decision
    "Q0776": "application", "Q0986": "application", "Q1113": "application", "Q0451": "application",
    "Q0853": "application", "Q0679": "application", "Q2377": "application",
    "Q1658": "application",  # rewritten in C2-R1 from recall to a short scenario
    # B6 review error patterns (now fixed): missed actors, short decisions, calculations, classify asks with BEST
    "Q2226": "application", "Q2228": "application", "Q0113": "application", "Q0881": "application",
    "Q1596": "application", "Q0041": "understanding", "Q1209": "understanding", "Q1979": "understanding",
    # final-verification regression: "Which approach BEST fits?" is a decision, not a classification
    "Q0266": "application", "Q0117": "application",
    # naming asks phrased "is a what?" / "are which?" / "is called what?" (overnight classifier fix)
    "Q1464": "understanding", "Q1711": "understanding", "Q1735": "understanding", "Q1891": "understanding",
    "Q1973": "understanding", "Q2176": "understanding",
    # R1 review: inflected classify asks ("BEST described as", "BEST classified")
    "Q1709": "understanding", "Q1721": "understanding", "Q1050": "understanding",
    # long, multi-constraint
    "Q2602": "advanced", "Q0189": "advanced", "Q2401": "advanced",
}


class DemandTests(unittest.TestCase):
    def test_calibration_examples(self):
        wrong = {qid: ad.classify(BY_ID[qid])[0] for qid, want in EXPECTED.items() if ad.classify(BY_ID[qid])[0] != want}
        self.assertEqual(wrong, {})

    def test_every_classification_explains_itself(self):
        for q in QUESTIONS[:200]:
            level, reasons = ad.classify(q)
            self.assertIn(level, ad.LEVELS)
            self.assertTrue(any("words" in r for r in reasons))

    def test_labels_overstate_demand(self):
        """Phase 2 finding (many medium labels were recall items; > 200 scenario/medium) was CORRECTED in the final
        run by independently reviewed relabels (tools/relabel_difficulty.py, CA-10). Every assessment item still
        labelled medium/hard but measured recall must now be one a relabel reviewer explicitly kept."""
        import json
        from pathlib import Path
        final = Path(__file__).resolve().parents[1] / "docs" / "completion" / "final-run"
        kept = {i["question_id"] for f in final.glob("relabel-review-*.json")
                for i in json.loads(f.read_text(encoding="utf-8"))["items"] if i["verdict"] == "keep"}
        mismatched = {q.question_id for q in QUESTIONS if q.purpose == "assessment"
                      and q.difficulty in {"medium", "hard"} and ad.classify(q)[0] == "recall"}
        log = final / "difficulty-relabels.json"
        if log.exists():  # a reviewer chose this label explicitly (e.g. hard -> medium for a one-distinction item)
            kept |= {r["question_id"] for r in json.loads(log.read_text(encoding="utf-8"))["relabels"]}
        reviewed_new = {q.question_id for q in QUESTIONS if q.purpose == "assessment"
                        and int(q.question_id[1:]) >= 3288}  # final-run batches: labels set by their own reviewers
        self.assertEqual(mismatched - kept - reviewed_new, set())


if __name__ == "__main__":
    unittest.main()

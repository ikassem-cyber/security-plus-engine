"""Repair round 11: B-27 / MODES10-01 measurement for the owner (evidence-spec section 12; PENDING OWNER DECISION).

MEASUREMENT ONLY. Input: page-written synthetic data dirs (tools/mastery_validity_sim.py --keep-histories: every
Adaptive answer written by the production writers under a controlled clock). For every dir the SAME history is judged
under the four family own-answer exemption rules (evidence.EXEMPTION_RULE):
  A status_valid  current authorised rule      B evidence    strict ("the mate answer is itself evidence")
  C key_honest    spec section 12 option C     E none        no own-answer exemption at all (literal FA-03 + gate
                                                             tests 3/4)
and reports per learner and objective: accepted sure-correct answers, answers accepted under A but blocked under the
rule (honest learners: the honest cost), in-gap acceptances (accepted although a unit showing lies inside the gap),
and the consequence of each rule for mastery (demonstrated / at_risk pairs, retention), FR-01 at-risk clearing and
readiness (unseen sure first attempts, supported concepts). For the blocked answers it says whether the answer only
duplicated a unit already credited in the same concept and dimension.
The histories were generated under rule A (selection depends on verdicts), so this measures the rules on identical
histories, not the histories each rule would produce. Synthetic learners are NOT real learners.

Usage: PYTHONPATH=src python3 tools/round11_b27_measure.py DIR [DIR ...] --out FILE.json [--md FILE.md]"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine import evidence, mastery, readiness  # noqa: E402
from security_plus_engine.learning import utc_time  # noqa: E402

RULES = {"A": "status_valid", "B": "evidence", "C": "key_honest", "E": "none"}
HONEST = ("transfer", "improver", "forgetter", "definitions")


def _rows(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def measure_dir(d, questions):
    d = Path(d)
    meta = json.loads((d / "meta.json").read_text())
    now = datetime.fromisoformat(meta["now"])
    study, pbqh = _rows(d / "study_history.json"), _rows(d / "pbq_history.json")
    mocks, ledger = _rows(d / "mock_exam_history.json"), _rows(d / "exposure_ledger.json")
    by_id = {q.question_id: q for q in questions}
    objective = meta["objective"]
    concepts = {q.concept_id for q in questions if q.objective_id == objective}
    policy = mastery.load_policy()
    gap = timedelta(days=policy["retention_gap_days"])
    out = {"objective": objective, "learner": meta["learner"], "answers": len(study),
           "sure_correct": sum(a.get("confidence") == "sure" and a.get("correct") is True for a in study), "rules": {}}
    saved = evidence.EXEMPTION_RULE
    try:
        for label, rule in RULES.items():
            evidence.EXEMPTION_RULE = rule
            ctx = evidence.build_context(questions, study, pbqh, mocks, ledger, now=now, session_showings=[])
            accepted, in_gap, first = [], [], []
            for a in study:
                if not (a.get("confidence") == "sure" and a.get("correct") is True):
                    continue
                if ctx.verdict(a).eligible:
                    accepted.append(a["attempt_id"])
                    t = utc_time(a["timestamp"])
                    prev = evidence.unit_previous_exposure(ctx.exposures, ctx.unit_index, a["question_id"], t,
                                                           evidence.own_tags(a))
                    if prev is not None and t - prev < gap:
                        in_gap.append(a["attempt_id"])
                if ctx.verdict(a, use="first_attempt").eligible:
                    first.append(a["attempt_id"])
            m = mastery.concept_mastery(questions, study, pbqh, now, exposures=ctx.exposures)
            dem = sorted((c, dim) for c in concepts for dim in mastery.CORE
                         if m.get(c, {}).get(dim, {}).get("level") == "demonstrated")
            risk = sorted((c, dim) for c in concepts for dim in mastery.CORE
                          if m.get(c, {}).get(dim, {}).get("level") == "at_risk")
            ret = sorted(c for c in concepts if m.get(c, {}).get("retention", {}).get("level") == "demonstrated")
            r = readiness.readiness(questions, study, pbqh, mocks, {by_id[study[0]["question_id"]].domain: 100}
                                    if study else {"1.0": 100}, now, exposure_ledger=ledger, session_showings=[])
            out["rules"][label] = {"accepted": accepted, "in_gap": in_gap, "first_attempts": first,
                                   "demonstrated": dem, "at_risk": risk, "retention": ret,
                                   "unseen_sure": (r["mcq"].get("unseen_sure") or {}).get("correct", 0),
                                   "concepts_supported": r.get("concepts_supported")}
            if label == "E":
                out["e_dup"] = _duplicates(study, accepted, out["rules"]["A"]["accepted"], ctx, by_id, policy)
    finally:
        evidence.EXEMPTION_RULE = saved
    return out


def _duplicates(study, accepted_e, accepted_a, ctx, by_id, policy):
    """For each answer accepted under A but blocked under E: did an EARLIER answer already credit its unit in the same
    concept and dimension under E (the block only removes a duplicate), or was it the unit's first credit there?"""
    acc_e = set(accepted_e)
    credited = defaultdict(set)  # (concept, dim) -> units credited so far under E
    dup = new = 0
    cases = []
    for a in sorted((x for x in study if x.get("attempt_id") in set(accepted_a) | acc_e),
                    key=lambda x: x["timestamp"]):
        q = by_id[a["question_id"]]
        key, unit = (q.concept_id, mastery.dimension_for(q, policy)), ctx.unit(q.question_id)
        if a["attempt_id"] in acc_e:
            credited[key].add(unit)
        else:
            if unit in credited[key]:
                dup += 1
            else:
                new += 1
            if len(cases) < 40:
                cases.append([a["question_id"], a["timestamp"], "duplicate_unit" if unit in credited[key]
                              else "first_credit_of_unit"])
    return {"duplicate_unit": dup, "first_credit_of_unit": new, "cases": cases}


def summarise(results):
    rows = []
    for r in results:
        A = r["rules"]["A"]
        row = {"objective": r["objective"], "learner": r["learner"], "answers": r["answers"],
               "sure_correct": r["sure_correct"]}
        for label in RULES:
            X = r["rules"][label]
            blocked = sorted(set(A["accepted"]) - set(X["accepted"]))
            row[label] = {"accepted": len(X["accepted"]), "blocked_vs_A": len(blocked),
                          "newly_accepted_vs_A": len(set(X["accepted"]) - set(A["accepted"])),
                          "in_gap_accepted": len(X["in_gap"]), "first_attempts": len(X["first_attempts"]),
                          "demonstrated": len(X["demonstrated"]),
                          "demonstrated_lost_vs_A": sorted(set(map(tuple, A["demonstrated"]))
                                                           - set(map(tuple, X["demonstrated"]))),
                          "at_risk": len(X["at_risk"]),
                          "at_risk_new_vs_A": sorted(set(map(tuple, X["at_risk"])) - set(map(tuple, A["at_risk"]))),
                          "retention": len(X["retention"]), "unseen_sure": X["unseen_sure"],
                          "concepts_supported": X["concepts_supported"],
                          "blocked_examples": blocked[:10]}
        row["E_blocked_detail"] = r.get("e_dup")
        rows.append(row)
    return rows


def render(rows):
    L = ["| learner | objective | sure-correct | A accepted | A in-gap | B accepted (blocked) | B in-gap | "
         "C accepted (blocked) | C in-gap | E accepted (blocked) | E in-gap | demonstrated A/B/C/E | "
         "at_risk A/B/C/E | retention A/B/C/E | readiness sure-correct first attempts A/B/C/E |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda x: (x["learner"], x["objective"])):
        f = lambda k: "/".join(str(r[x][k]) for x in RULES)  # noqa: E731
        L.append(f"| {r['learner']} | {r['objective']} | {r['sure_correct']} | {r['A']['accepted']} | "
                 f"{r['A']['in_gap_accepted']} | {r['B']['accepted']} ({r['B']['blocked_vs_A']}) | "
                 f"{r['B']['in_gap_accepted']} | {r['C']['accepted']} ({r['C']['blocked_vs_A']}) | "
                 f"{r['C']['in_gap_accepted']} | {r['E']['accepted']} ({r['E']['blocked_vs_A']}) | "
                 f"{r['E']['in_gap_accepted']} | {f('demonstrated')} | {f('at_risk')} | {f('retention')} | "
                 f"{f('unseen_sure')} |")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    from security_plus_engine.main import QUESTIONS
    results = []
    for d in a.dirs:
        results.append(measure_dir(d, QUESTIONS))
        print("measured", d, flush=True)
    rows = summarise(results)
    Path(a.out).write_text(json.dumps({"rows": rows, "raw": results}, indent=1, default=str), encoding="utf-8")
    if a.md:
        Path(a.md).write_text(render(rows), encoding="utf-8")
    print(render(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

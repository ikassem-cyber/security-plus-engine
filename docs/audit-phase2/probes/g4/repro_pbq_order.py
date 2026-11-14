"""Repro: PBQ public_view keeps author order for match/multi_select choices (correct answers cluster/align) and the
order-task shuffle leaves most steps in place; PBQ-0001 public_view keeps permitted_generalizations_rationale."""
import sys; sys.path.insert(0, "/home/kassemi/projects/security-plus-engine/src")
from security_plus_engine import pbq
for p in pbq.load_pbqs():
    v = pbq.public_view(p)
    for t, vt in zip(p["tasks"], v["tasks"]):
        if t["kind"] == "match":
            ch = [c["id"] for c in vt["choices"]]
            idx = [ch.index(s[0] if isinstance(s := t["solution"][i["id"]], list) else s) for i in vt["items"]]
            print(p["pbq_id"], t["task_id"], "match: displayed index of correct choice per item", idx,
                  "<- strictly increasing" if all(a < b for a, b in zip(idx, idx[1:])) else "")
        elif t["kind"] == "multi_select":
            ch = [c["id"] for c in vt["choices"]]
            print(p["pbq_id"], t["task_id"], "multi_select: correct positions", sorted(ch.index(s) for s in t["solution"]), "of", len(ch))
        elif t["kind"] == "order":
            sh = [i["id"] for i in vt["items"]]
            print(p["pbq_id"], t["task_id"], "order: shown", sh, "solution", t["solution"],
                  "already-correct positions", [i for i, (a, b) in enumerate(zip(sh, t["solution"])) if a == b])
        if "permitted_generalizations_rationale" in vt:
            print(p["pbq_id"], t["task_id"], "public_view rationale:", vt["permitted_generalizations_rationale"][:90])

import re, json
from types import SimpleNamespace as NS
from pathlib import Path
from security_plus_engine import adaptive_policy as ap
R = Path("/home/kassemi/projects/security-plus-engine")
doc = (R/"docs/adaptive-policy.md").read_text()
rows = {}
for line in doc.splitlines():
    m = re.match(r"\| ([a-z]+-(?:correct|incorrect)-(?:guess|unsure|sure)) \| (\w+) \| (\w+) \| (yes|no) \| (\w+) \((\d+) min\) \| (.*) \|$", line)
    if m: rows[m[1]] = m.groups()[1:]
pol = ap.load_policy()
print("doc rows:", len(rows), "policy cats:", len(pol["categories"]))
up = {"easy":"medium","medium":"hard","hard":"hard"}; down={"easy":"easy","medium":"easy","hard":"medium"}
fails = 0
for diff, tier in [("easy","easy"),("foundational","easy"),("medium","medium"),("hard","hard")]:
    for qt in ("MCQ","scenario"):
        for corr in (True, False):
            for conf in ("guess","unsure","sure"):
                q = NS(question_id="X1", concept_id="9.9-C01", difficulty=diff, question_type=qt)
                d = ap.decide(q, corr, conf, {}, {})
                cat = f"{tier}-{'correct' if corr else 'incorrect'}-{conf}"
                a, tgt, teach, rev, mins, why = rows[cat]
                exp_t = {"same":tier,"up":up[tier],"down":down[tier]}[tgt]
                ok = (d.category==cat and d.action==a and d.difficulty==exp_t and d.teach==(teach=="yes")
                      and d.review_in_minutes==int(mins) and why in d.explanation and d.modifiers==[]
                      and d.misconception_check==(a=="challenge_misconception"))
                # policy file agreement
                pr = pol["categories"][cat]
                ok2 = pr["action"]==a and pr["difficulty"]==tgt and pol["review_minutes"][pr["review"]]==int(mins) and pr["review"]==rev \
                      and (bool(pr.get("teach")) or pr["action"]=="teach")==(teach=="yes") and pr["why"]==why
                if not (ok and ok2):
                    fails += 1; print("FAIL", diff, qt, cat, d)
                elif qt=="MCQ" and diff!="foundational":
                    print("PASS", cat, d.action, d.difficulty, d.teach, d.review_in_minutes)
print("fails", fails)
# unknown confidence
for c in (None, "", "maybe", "SURE"):
    q = NS(question_id="X1", concept_id="9.9-C01", difficulty="medium", question_type="scenario")
    d = ap.decide(q, True, c, {}, {})
    print("conf", repr(c), d.category, d.action, d.modifiers, "unknown_confidence" in d.explanation)
    d = ap.decide(q, False, c, {}, {})
    print("conf", repr(c), d.category, d.action, d.modifiers)

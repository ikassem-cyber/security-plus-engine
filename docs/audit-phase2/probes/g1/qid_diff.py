"""Compare question IDs/meaning at git HEAD vs working tree (read-only git show)."""
import json, subprocess, glob, os
repo = "/home/kassemi/projects/security-plus-engine"
rel = "src/security_plus_engine/data/questions"
def load(text):
    d = json.loads(text)
    return d["questions"] if isinstance(d, dict) else d
head_files = subprocess.run(["git", "-C", repo, "ls-tree", "--name-only", "HEAD", rel + "/"], capture_output=True, text=True).stdout.split()
head, work = {}, {}
for f in head_files:
    for q in load(subprocess.run(["git", "-C", repo, "show", f"HEAD:{f}"], capture_output=True, text=True).stdout):
        head[q["question_id"]] = (os.path.basename(f), q)
for f in glob.glob(f"{repo}/{rel}/*.json"):
    for q in load(open(f).read()):
        assert q["question_id"] not in work, ("dup", q["question_id"])
        work[q["question_id"]] = (os.path.basename(f), q)
print("HEAD ids", len(head), "work ids", len(work), "removed", sorted(set(head) - set(work)), "added", len(set(work) - set(head)))
fields = ["prompt", "options", "correct_answer", "concept_id", "objective_id", "difficulty", "purpose", "question_type", "explanation"]
from collections import Counter
changes = Counter(); key_changes = []; concept_changes = []
for qid in sorted(set(head) & set(work)):
    h, w = head[qid][1], work[qid][1]
    for fld in fields:
        if h.get(fld) != w.get(fld):
            changes[fld] += 1
    if h.get("correct_answer") != w.get("correct_answer"):
        same_text = h["options"][h["correct_answer"] - 1] == w["options"][w["correct_answer"] - 1]
        key_changes.append((qid, head[qid][0], h["correct_answer"], w["correct_answer"], "same-correct-text" if same_text else "DIFFERENT-TEXT"))
    if h.get("concept_id") != w.get("concept_id") or h.get("objective_id") != w.get("objective_id"):
        concept_changes.append((qid, h.get("concept_id"), w.get("concept_id")))
    moved = head[qid][0] != work[qid][0]
    if moved: changes["file_moved"] += 1
print("field change counts:", dict(changes))
print("correct_answer changes:", len(key_changes))
for k in key_changes: print("  ", k)
print("concept/objective changes:", concept_changes[:20])
import difflib
stats = Counter(); samples = []
for qid in sorted(set(head) & set(work)):
    h, w = head[qid][1], work[qid][1]
    if h["options"] == w["options"]: continue
    k = h["correct_answer"] - 1
    hc, wc = h["options"][k], w["options"][k]
    which = [i for i in range(4) if h["options"][i] != w["options"][i]]
    stats["correct_option_changed" if k in which else "only_distractors"] += 1
    if sorted(h["options"]) == sorted(w["options"]): stats["REORDERED"] += 1
    if k in which:
        r = difflib.SequenceMatcher(None, hc, wc).ratio()
        stats["key_ratio<0.5"] += r < 0.5
        if r < 0.6 and len(samples) < 6: samples.append((qid, hc, wc))
    # did a distractor become identical to the old correct text?
    if any(w["options"][i] == hc for i in range(4) if i != k): stats["OLD_KEY_NOW_DISTRACTOR"] += 1
print(dict(stats))
for s in samples: print(" ", s[0], "|", s[1][:110], "=>", s[2][:110])
dchg = Counter((head[q][1]["difficulty"], work[q][1]["difficulty"]) for q in set(head) & set(work) if head[q][1]["difficulty"] != work[q][1]["difficulty"])
print("difficulty transitions", dict(dchg))

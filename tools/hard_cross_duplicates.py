"""Cross-batch duplicate audit for the hard bank: similar pairs among accepted new items (read-only)."""
from itertools import combinations
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
STOP = set("a an the of to and or in on for with by is are be it its this that as at from which what who how why "
           "can will should must does do not no your their they them has have was were than then into".split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 2}


def pairs(same_concept=0.35, any_concept=0.45):
    items = [i for p in sorted((ROOT / "tools" / "hard_batches").glob("*.json"))
             for i in json.loads(p.read_text(encoding="utf-8"))["items"] if i["status"] == "accepted"]
    sig = [(i, words(i["prompt"] + " " + i["options"][i["correct_answer"] - 1])) for i in items]
    found = []
    for (a, wa), (b, wb) in combinations(sig, 2):
        j = len(wa & wb) / len(wa | wb)
        if j >= (same_concept if a["concept_id"] == b["concept_id"] else any_concept):
            found.append((round(j, 2), a["draft_id"], b["draft_id"], a["concept_id"], b["concept_id"]))
    return sorted(found, reverse=True)


if __name__ == "__main__":
    result = pairs()
    print(len(result), "candidate pairs")
    for row in result:
        print(" ", row)
    sys.exit(0)

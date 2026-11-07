"""Advisory check: lesson sentences that restate an assessment question's scenario AND its answer.

Read-only. Compares each sentence of a module's concept explanations, examples, misconceptions, exam cues,
comparison points and worked examples with each assessment question's prompt and keyed option. A hit means the
lesson may pre-answer the question, so the question tests recall of lesson wording instead of transfer.
Exam cues that teach a general rule will sometimes match legitimately; a human or reviewer decides. This is not a
substitute for factual review, and it reads no learner history.

Usage: python tools/lesson_overlap.py 4.9 [--prompt 0.5] [--key 0.4]
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from security_plus_engine import curriculum  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402

STOP = set("a an the and or of to in on for with by is are be as at from that this it its their they which what who when "
           "only one two each any all not no can may must after before into than then so if do does was were has have had but "
           "should would could will most best first next team company analyst".split())


def words(text):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 2}


def segments(module):
    for c in module["concepts"]:
        sentences = re.split(r"(?<=[.!?])\s+", c["explanation"])
        for sentence in sentences:
            yield f"{c['concept_id']} explanation", sentence
        for first, second in zip(sentences, sentences[1:]):  # give-aways often span two sentences
            yield f"{c['concept_id']} explanation (2 sentences)", first + " " + second
        for field in ("examples", "misconceptions", "exam_cues"):
            for text in c[field]:
                yield f"{c['concept_id']} {field}", text
    for comp in module["comparisons"]:
        for point in comp["points"]:
            yield f"comparison '{comp['title']}'", point
    for number, example in enumerate(module["worked_examples"], start=1):
        yield f"worked example {number}", example["scenario"] + " " + example["analysis"]


def hits(oid, prompt_threshold=0.5, key_threshold=0.4):
    bank = {q.question_id: q for q in QUESTIONS}
    module = curriculum.load_module(oid)
    found = []
    for qid in module["check_questions"]:
        question = bank[qid]
        prompt, key = words(question.prompt), words(question.options[question.correct_answer - 1])
        for where, text in segments(module):
            seg = words(text)
            if len(seg) < 4:
                continue
            p, k = len(seg & prompt) / len(seg), len(seg & key) / max(1, len(key))
            if p >= prompt_threshold and k >= key_threshold:
                found.append((qid, where, round(p, 2), round(k, 2), text))
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("objective")
    parser.add_argument("--prompt", type=float, default=0.5)
    parser.add_argument("--key", type=float, default=0.4)
    a = parser.parse_args(argv)
    found = hits(a.objective, a.prompt, a.key)
    for qid, where, p, k, text in found:
        print(f"{qid}  {where}  prompt={p} key={k}\n    {text[:160]}")
    print(f"{len(found)} possible give-aways (advisory; judge each one)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

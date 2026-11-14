"""Guided study workflow: learn -> knowledge check -> feedback/remediation -> next section
-> objective assessment -> adaptive spaced review.

`StudySession` is a pure state machine with no input/output, so a CLI or a future visual
interface can drive it the same way. Its state is plain JSON and is saved to a separate
private file (data/user/learning_progress.json). Knowledge-check answers never go into
study_history.json, so they cannot inflate objective-assessment evidence or spaced review.

What is pending is always derived from the recorded answers, never from a stored list
position: the next check is the first one in the section without a first-try answer, and
the retry queue is the checks answered wrong on the first try without a retry yet. Editing
a section's checks therefore cannot skip, repeat or misattribute a question on resume.
"""
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile

from security_plus_engine.history import data_dir as _data_dir  # noqa: E402
PROGRESS_PATH = _data_dir() / "learning_progress.json"
STATE_VERSION = 1
CONFIDENCE = ("sure", "unsure", "guess")
PHASES = ("learn", "check", "feedback", "retry", "retry_feedback", "section_summary", "assessment", "complete")


class CorruptProgress(ValueError):
    """Saved state cannot be interpreted. The file is reported and never overwritten."""


def _now():
    return datetime.now(timezone.utc).isoformat()


def parse_time(value):
    try:
        moment = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return moment.astimezone(timezone.utc) if moment.tzinfo is not None else None


def load_progress(path=PROGRESS_PATH):
    path = Path(path)
    if not path.exists():
        return {"schema_version": STATE_VERSION, "objectives": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != STATE_VERSION or not isinstance(data.get("objectives"), dict):
        raise ValueError(f"Unrecognized learning progress format in {path}; it was left unchanged.")
    return data


def save_progress(progress, path=PROGRESS_PATH):
    """Atomic replace, like study history: a failed write keeps the previous file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    from security_plus_engine import history
    with history.locked(path):  # same lock as every other learner-file writer (and backups)
        _save_progress_locked(progress, path)


def _save_progress_locked(progress, path):
    # Final-run CS-06: NamedTemporaryFile creates the file 0600 and os.replace keeps that mode. This is deliberate:
    # lesson progress is private learner data, readable only by its owner (see history.atomic_write_text).
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, prefix=".learning_progress_",
                                         suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(progress, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def rotated(options, shift):
    """Option order for a retry: returns the display order as original indexes."""
    order = list(range(len(options)))
    shift %= len(order)
    return order[shift:] + order[:shift]


def retry_shift(question_id, count=4):
    """A per-question rotation of 1..count-1, so every option (and the key) moves on retry."""
    return 1 + sum(map(ord, question_id)) % (count - 1)


def first_shift(question_id, count=4):
    """A deterministic per-question rotation for the first attempt.

    Knowledge checks are shown in stored order, and some batches store their keys in a regular pattern, so the
    first display is rotated too. History still records the original option number, so stored data is unaffected.
    """
    return int(hashlib.sha256(question_id.encode("utf-8")).hexdigest(), 16) % count


def display_order(question_id, count, retry=False):
    """Original option indexes in display order; a retry moves every option relative to the first attempt."""
    shift = first_shift(question_id, count) + (retry_shift(question_id, count) if retry else 0)
    return rotated(range(count), shift)


def _fingerprint(sections):
    return [[s["id"], list(s["knowledge_checks"])] for s in sections]


def _valid_record(record):
    return (isinstance(record, dict) and type(record.get("correct")) is bool
            and record.get("confidence") in CONFIDENCE and type(record.get("answer")) is int)


class StudySession:
    """One objective's guided path. Phases: learn, check, feedback, retry, retry_feedback,
    section_summary, assessment, complete."""

    def __init__(self, module, questions_by_id, state=None):
        self.module = module
        self.sections = module["sections"]
        self.questions = questions_by_id
        self.concepts = {c["concept_id"]: c for c in module["concepts"]}
        self.state = state if state is not None else self.new_state()
        self._reconcile()

    # ----- state -----
    def new_state(self):
        return {"objective_id": self.module["objective_id"], "section_index": 0, "section_id": self.sections[0]["id"],
                "phase": "learn", "position": 0, "retry_queue": [], "last_feedback": None, "results": {},
                "archived": [], "fingerprint": _fingerprint(self.sections), "assessment_started_at": None,
                "started_at": _now(), "updated_at": _now()}

    def _check_types(self):
        s = self.state
        if not isinstance(s, dict):
            raise CorruptProgress("Saved study progress is not a JSON object; the file was left unchanged.")
        if s.get("objective_id") != self.module["objective_id"]:
            raise CorruptProgress("Saved progress belongs to a different objective; the file was left unchanged.")
        problems = []
        if s.get("phase") not in PHASES:
            problems.append(f"unknown phase {s.get('phase')!r}")
        for field in ("section_index", "position"):
            if type(s.get(field)) is not int or s[field] < 0:  # bool is rejected: type(True) is bool
                problems.append(f"{field} must be a non-negative integer")
        if not isinstance(s.get("retry_queue", []), list):
            problems.append("retry_queue must be a list")
        results = s.get("results")
        if not isinstance(results, dict) or not all(
                isinstance(r, dict) and all(isinstance(v, dict) and all(_valid_record(v[k]) for k in ("first", "retry") if k in v)
                                            for v in r.values())
                for r in results.values()):
            problems.append("results must map sections to valid answer records")
        if s.get("last_feedback") is not None and not isinstance(s["last_feedback"], dict):
            problems.append("last_feedback must be an object")
        started = s.get("assessment_started_at")
        if started is not None and parse_time(started) is None:
            problems.append("assessment_started_at must be a timezone-aware ISO timestamp")
        if problems:
            raise CorruptProgress("Saved study progress for objective " + self.module["objective_id"]
                                  + " is not usable (" + "; ".join(problems) + "); the file was left unchanged.")

    def _archive(self, section_id, question_id, record):
        self.state["archived"].append({"section_id": section_id, "question_id": question_id, "record": record,
                                       "archived_at": _now()})

    def _reconcile(self):
        """Resume safely when the module changed. Answers to questions no longer in a section are
        archived, never dropped; what is pending is recomputed from the remaining answers."""
        self._check_types()
        s = self.state
        s.setdefault("archived", [])
        s.setdefault("assessment_started_at", None)
        valid = {sec["id"]: set(sec["knowledge_checks"]) for sec in self.sections}
        for sid, records in list(s["results"].items()):
            for qid, record in list(records.items()):
                if qid not in valid.get(sid, set()):
                    self._archive(sid, qid, records.pop(qid))
            if not records:
                del s["results"][sid]
        ids = [sec["id"] for sec in self.sections]
        if s["phase"] in ("assessment", "complete"):
            unfinished = self._first_unfinished()
            if unfinished is not None:  # checks were added somewhere: answer only those, then continue
                self._goto(unfinished, "learn")
            if s["phase"] == "assessment" and s["assessment_started_at"] is None:
                s["assessment_started_at"] = _now()  # older saves: count only answers from now on
        else:
            sid = s.get("section_id")
            if sid in ids:
                index = ids.index(sid)
            elif sid is None and s["section_index"] < len(ids):
                index = s["section_index"]  # saved before section ids were stored; reordering cannot be detected
            else:
                index = self._first_unfinished() or 0
                s["phase"] = "learn"
            s["section_index"], s["section_id"] = index, ids[index]
            feedback = s.get("last_feedback")
            if s["phase"] in ("feedback", "retry_feedback") and not (
                    isinstance(feedback, dict) and feedback.get("question_id") in valid[ids[index]]):
                s["phase"] = "check"
            if s["phase"] in ("check", "retry", "section_summary"):
                s["phase"] = self._next_phase_in_section()
        s["fingerprint"] = _fingerprint(self.sections)
        self._sync_derived()

    @property
    def section(self):
        return self.sections[self.state["section_index"]]

    def _records(self, section):
        return self.state["results"].get(section["id"], {})

    def _pending_first(self, section):
        records = self._records(section)
        return next((q for q in section["knowledge_checks"] if "first" not in records.get(q, {})), None)

    def _retry_queue(self, section):
        records = self._records(section)
        return [q for q in section["knowledge_checks"] if records.get(q, {}).get("first", {}).get("correct") is False]

    def _pending_retry(self, section):
        records = self._records(section)
        return next((q for q in self._retry_queue(section) if "retry" not in records[q]), None)

    def _next_phase_in_section(self):
        if self._pending_first(self.section):
            return "check"
        if self._pending_retry(self.section):
            return "retry"
        return "section_summary"

    def _first_unfinished(self, start=0):
        for index in range(start, len(self.sections)):
            sec = self.sections[index]
            if self._pending_first(sec) or self._pending_retry(sec):
                return index
        return None

    def _goto(self, index, phase):
        self.state.update(section_index=index, section_id=self.sections[index]["id"], phase=phase, last_feedback=None)

    def _sync_derived(self):
        """Keep display fields consistent with the records (they are informational only)."""
        s = self.state
        if s["phase"] in ("assessment", "complete"):
            return
        section = self.section
        s["retry_queue"] = self._retry_queue(section)
        records = self._records(section)
        if s["phase"] in ("retry", "retry_feedback"):
            s["position"] = sum("retry" in records[q] for q in s["retry_queue"])
        else:
            s["position"] = sum("first" in records.get(q, {}) for q in section["knowledge_checks"])

    def _touch(self):
        self._sync_derived()
        self.state["updated_at"] = _now()

    # ----- views -----
    def current(self):
        s = self.state
        phase = s["phase"]
        if phase in ("assessment", "complete"):
            return {"phase": phase, "objective_id": self.module["objective_id"],
                    "assessment_questions": list(self.module["check_questions"]), "summary": self.summary()}
        section = self.section
        base = {"phase": phase, "section_number": s["section_index"] + 1, "section_count": len(self.sections),
                "section_id": section["id"], "section_title": section["title"]}
        if phase == "learn":
            base["concepts"] = [self.concepts[c] for c in section["concept_ids"]]
            wanted = set(section.get("diagram_titles", []))
            base["diagrams"] = [d for d in self.module.get("diagrams", []) if d["title"] in wanted]
            # Comparisons whose concepts are all taught in this section.
            base["comparisons"] = [c for c in self.module.get("comparisons", [])
                                   if c.get("concept_ids") and set(c["concept_ids"]) <= set(section["concept_ids"])]
        elif phase in ("check", "retry"):
            qid = self._pending_first(section) if phase == "check" else self._pending_retry(section)
            q = self.questions[qid]
            order = display_order(qid, len(q.options), retry=(phase == "retry"))
            records = self._records(section)
            if phase == "check":
                number = sum("first" in records.get(c, {}) for c in section["knowledge_checks"]) + 1
                total = len(section["knowledge_checks"])
            else:
                queue = self._retry_queue(section)
                number, total = sum("retry" in records[c] for c in queue) + 1, len(queue)
            base.update(question_id=qid, prompt=q.prompt, options=[q.options[i] for i in order],
                        display_order=order, number=number, total=total)
        elif phase in ("feedback", "retry_feedback"):
            base["feedback"] = s["last_feedback"]
        elif phase == "section_summary":
            base["score"] = self.section_score(section["id"])
        return base

    # ----- actions -----
    def finish_learning(self):
        self._expect("learn")
        self.state["phase"] = self._next_phase_in_section()
        self._touch()

    def answer(self, displayed_choice, confidence):
        """displayed_choice is 1-based in the order shown by current()."""
        if self.state["phase"] not in ("check", "retry"):
            raise ValueError(f"No question is waiting (phase {self.state['phase']}).")
        if confidence not in CONFIDENCE:
            raise ValueError("Confidence must be sure, unsure or guess.")
        view = self.current()
        if type(displayed_choice) is not int or not 1 <= displayed_choice <= len(view["options"]):
            raise ValueError(f"Choose an option from 1 to {len(view['options'])}.")
        q = self.questions[view["question_id"]]
        chosen = view["display_order"][displayed_choice - 1] + 1  # original 1-based option number
        correct = chosen == q.correct_answer
        retry = self.state["phase"] == "retry"
        kind = "retry" if retry else "first"
        record = self.state["results"].setdefault(self.section["id"], {}).setdefault(q.question_id, {})
        if kind in record:  # never overwrite an answer silently
            self._archive(self.section["id"], q.question_id, {kind: record[kind]})
        record[kind] = {"answer": chosen, "correct": correct, "confidence": confidence, "timestamp": _now()}
        feedback = {
            "question_id": q.question_id, "correct": correct, "chosen": chosen, "correct_answer": q.correct_answer,
            "options": list(q.options), "explanation": q.explanation,
            "option_explanations": list(q.option_explanations), "selection_explanation": q.selection_explanation,
            "remediation": None if correct else self.remediation(q.concept_id), "retry": retry,
        }
        self.state.update(phase="retry_feedback" if retry else "feedback", last_feedback=feedback)
        self._touch()
        return feedback

    def acknowledge(self):
        """Move on after feedback (and any remediation) has been shown."""
        s = self.state
        if s["phase"] in ("feedback", "retry_feedback"):
            s["last_feedback"] = None
            s["phase"] = self._next_phase_in_section()
        elif s["phase"] == "section_summary":
            following = self._first_unfinished(s["section_index"] + 1)
            if following is None:  # wrap round: checks may have been added to an earlier section
                following = self._first_unfinished()
            if following is None:
                s.update(phase="assessment", last_feedback=None)
                if s.get("assessment_started_at") is None:
                    s["assessment_started_at"] = _now()
            else:
                self._goto(following, "learn")
        else:
            raise ValueError(f"Nothing to acknowledge in phase {s['phase']}.")
        self._touch()

    def complete_assessment(self):
        self._expect("assessment")
        self.state["phase"] = "complete"
        self._touch()

    def _expect(self, phase):
        if self.state["phase"] != phase:
            raise ValueError(f"Expected phase {phase}, current phase is {self.state['phase']}.")

    # ----- teaching support -----
    def remediation(self, concept_id):
        c = self.concepts[concept_id]
        return {"concept_id": concept_id, "name": c["name"], "definition": c["definition"],
                "misconceptions": list(c["misconceptions"]), "exam_cues": list(c["exam_cues"])}

    def section_score(self, section_id):
        results = self.state["results"].get(section_id, {})
        first = [r["first"] for r in results.values() if "first" in r]
        retries = [r["retry"] for r in results.values() if "retry" in r]
        return {"first_try_correct": sum(r["correct"] for r in first), "answered": len(first),
                "retried": len(retries), "retry_correct": sum(r["correct"] for r in retries),
                "sure_but_wrong": sum(1 for r in first if r["confidence"] == "sure" and not r["correct"])}

    def summary(self):
        return {sec["id"]: {"title": sec["title"], **self.section_score(sec["id"])} for sec in self.sections}

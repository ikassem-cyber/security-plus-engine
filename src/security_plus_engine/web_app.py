"""Streamlit web interface for the Security+ SY0-701 study engine.

Launch from the repository root (study history is data/user/study_history.json there):
    .venv-web/bin/streamlit run src/security_plus_engine/web_app.py

All learning logic comes from the engine through web_service; this file only draws pages.
"""
import streamlit as st
from pathlib import Path

from security_plus_engine import curriculum, history, learning, reveal_gate as gate, test_sessions as ts
from security_plus_engine import web_service as ws
from security_plus_engine import study_release as sr


def md(text):
    """Escape '$' so amounts such as "$120,000 ... $60,000" are not rendered as LaTeX math by Streamlit markdown."""
    return text.replace("$", "\\$") if isinstance(text, str) else text


def _install_dollar_escape():
    """Content text (prompts, options, explanations, exhibits) reaches Streamlit through these calls; none of this
    app's own text uses LaTeX, so escaping '$' everywhere is safe. Guarded so reruns never double-wrap."""
    for name in ("markdown", "caption", "info", "success", "warning", "error", "subheader"):
        original = getattr(st, name)
        if getattr(original, "_dollar_safe", False):
            continue

        def wrapped(body, *args, _f=original, **kwargs):
            return _f(md(body), *args, **kwargs)
        wrapped._dollar_safe = True
        setattr(st, name, wrapped)


_install_dollar_escape()

PAGES = ("Dashboard", "Today", "Objective Mastery", "Study", "Sequential Learning", "Objective Test", "Domain Test",
         "Mixed Practice", "Custom Quiz", "Adaptive Session", "Adaptive Quiz", "Spaced Review", "PBQ Practice",
         "Mock Exam", "Readiness", "Progress Analytics", "Readiness Tracker", "Study Planner")
# The seven learning/testing modes (docs/completion/modes/spec.md). Adaptive Mastery is the Adaptive Session page and
# Full Mock Exam is the Mock Exam page (their page names are kept so existing links and tests stay valid).
LEARNING_MODES = ("Sequential Learning", "Objective Test", "Domain Test", "Mixed Practice",
                  "Adaptive Mastery (Adaptive Session page)", "Full Mock Exam (Mock Exam page)", "Custom Quiz")
STATUS_TEXT = {
    "weak": "Weak", "learning": "Learning", "supported": "Supported",
    "not_started": "Not started", "no_questions": "No questions yet",
}
EVIDENCE_NOTE = (f"**Demonstrated evidence** comes only from your saved answers (review policy v{learning.POLICY_VERSION} "
                 "heuristic: 'supported' = sure and correct on two different questions at least a day apart). "
                 "It is not an exam-readiness estimate. **Content coverage** is what the engine can teach and test; "
                 "objectives without questions cannot show any evidence here.")

# BR-05: status words, not glyphs (✓/✗/emoji render as empty boxes where no emoji font is installed). Colour is a
# second cue only; the word alone carries the meaning, so the status is never colour-only.
MARK_CORRECT = ":green[**[Correct]**]"
MARK_WRONG = ":red[**[Wrong]**]"
MARK_PROBLEM = ":orange[**[Problem]**]"

# AC-02: a dimension (or concept) the reviewed bank cannot demonstrate is a content gap, not a learner weakness.
UNREACHABLE_TEXT = "Cannot be demonstrated yet: not enough reviewed questions"
NOT_APPLICABLE_TEXT = "Not expected for this concept (reviewed)"
LEVEL_TEXT = {"none": "No evidence yet", "emerging": "Emerging", "demonstrated": "Demonstrated", "at_risk": "At risk"}

# BR-03: Streamlit's focusable main container and any focused control get a visible keyboard focus ring.
FOCUS_CSS = """<style>
[data-testid="stMain"]:focus-visible, section[tabindex]:focus-visible, [data-testid="stSidebar"] section:focus-visible {
  outline: 3px solid #1c83e1 !important; outline-offset: -3px;
}
</style>"""


def mastery_policy_version():
    """The active mastery policy version, read from the policy file (never hard-coded)."""
    from security_plus_engine import mastery
    return mastery.load_policy()["policy_version"]


def dimension_text(state, reach):
    """One cell of the per-concept dimension table: the learner's level (`state` = a concept_mastery dimension row,
    or None) plus, when the reviewed bank cannot demonstrate the dimension (`reach` = a mastery.reachability
    dimension row), an explicit reason instead of a bare 'no evidence' that reads like weakness."""
    level = (state or {}).get("level")
    text = LEVEL_TEXT.get(level, level or "No evidence yet")
    if (state or {}).get("basis") == "implied" and level == "demonstrated":
        text += " (implied)"
    if reach and reach.get("not_applicable"):
        # mastery policy v5: a reviewer marked advanced not applicable to this concept; not a gap and not weakness
        return NOT_APPLICABLE_TEXT if level in (None, "none") else f"{text}; {NOT_APPLICABLE_TEXT[0].lower()}{NOT_APPLICABLE_TEXT[1:]}"
    if reach and not reach["reachable"]:
        gap = f"{UNREACHABLE_TEXT} ({reach['reviewed_items']} of {reach['needed']})"
        return gap if level in (None, "none") else f"{text}; {gap[0].lower()}{gap[1:]}"
    return text


def score_cell(value, digits=1):
    """BR-01: points shown rounded (no 0.0000), None as '-'."""
    if value is None:
        return "-"
    return f"{round(float(value), digits):g}"


def percent_cell(value):
    """BR-01: a 0-100 percentage shown as '72.5%' (None as '-')."""
    return "-" if value is None else f"{round(float(value), 1):g}%"


def score_row(label_key, label, part):
    part = part if isinstance(part, dict) else {}
    return {label_key: label, "items": part.get("items", 0), "points": score_cell(part.get("points"), 2),
            "max": score_cell(part.get("max"), 2), "percent": percent_cell(part.get("percent"))}


def load_history():
    try:
        return ws.read_history()
    except ws.HistoryError as exc:
        st.error(str(exc))
        st.stop()


def load_pbq_history():
    try:
        return ws.read_pbq_history()
    except ws.HistoryError as exc:
        st.error(str(exc))
        st.stop()


def load_mock_history():
    try:
        return ws.read_mock_history()
    except ws.HistoryError as exc:
        st.error(str(exc))
        st.stop()


def load_exposure_map():
    """CDX4-02: the stored mock/ledger exposures; a damaged file shows a clear error and stops the page, so no
    mastery, readiness or selection is computed with missing exposures (fail closed)."""
    try:
        return ws.exposure_map()
    except ws.HistoryError as exc:
        st.error(str(exc))
        st.stop()


def guarded(fn, *args, **kwargs):
    """Run an engine call that reads exposure history; a damaged file shows st.error and stops the page (CDX4-02)."""
    try:
        return fn(*args, **kwargs)
    except ws.HistoryError as exc:
        st.error(str(exc))
        st.stop()


def load_evidence_context(hist):
    """CDX3: the page's evidence context (study, PBQ, mock history, exposure ledger); a damaged file shows a clear
    error and stops the page, like the other loaders (never partial evidence)."""
    try:
        return ws.evidence_context(hist)
    except ws.HistoryError as exc:
        st.error(str(exc))
        st.stop()


def pct(value):
    return "-" if value is None else f"{value:.0f}%"


def experimental_label(what, reliable=None):
    """Study Release (docs/completion/study-release.md): the one label for an experimental figure embedded in a
    page. Display only; nothing is shown when SPE_STUDY_RELEASE is off."""
    if sr.enabled():
        st.caption(sr.embedded_label(what, reliable))


# --- shared question widgets -----------------------------------------------------------------

def question_header(question):
    review = question.content_review.get("status")
    label = curriculum.STATUS_LABELS.get(review, "not recorded (question predates review tracking)")
    domain = ws.DOMAINS[question.domain]["name"]
    st.caption(f"{question.question_id} · Objective {question.objective_id} · {domain} · "
               f"concept {question.concept_id} · content review: {label}")


def answer_form(question, key):
    """Returns (answer, confidence) once both are chosen and submitted, else None."""
    with st.form(key=f"form-{key}"):
        st.markdown(question.prompt)
        choice = st.radio("Your answer", options=list(range(1, len(question.options) + 1)), index=None,
                          format_func=lambda i: md(f"{i}. {question.options[i - 1]}"), key=f"answer-{key}")
        confidence = st.radio("How confident are you? (required before the answer is revealed)",
                              options=list(ws.CONFIDENCE_LABELS), index=None, horizontal=True,
                              format_func=ws.CONFIDENCE_LABELS.get, key=f"confidence-{key}")
        submitted = st.form_submit_button("Submit answer")
    if not submitted:
        return None
    if choice is None or confidence is None:
        st.warning("Choose an answer and a confidence rating first. Nothing has been revealed or saved.")
        return None
    return choice, confidence


def revealed(fn, *args, **kwargs):
    """Round 5 (structural): the ONLY way a page obtains displayable feedback is a reveal_gate call, which records the
    reveal-time exposure first. If it cannot (ledger unwritable, item revised or removed, deferred feedback), the
    reason is shown and NOTHING is revealed. st.session_state only ever holds references, never a payload."""
    try:
        return fn(*args, **kwargs)
    except (ts.SessionError, ws.HistoryError, OSError) as exc:
        st.error(f"Feedback withheld: {exc}")
        return None


def show_feedback(result):
    if result["correct"]:
        st.success("Correct!")
    else:
        best = result["options"][result["correct_answer"] - 1]
        st.error(f"Not quite. The best answer is {result['correct_answer']}. {best}")
    st.markdown(f"**Why:** {result['explanation']}")
    st.markdown("**Every option:**")
    for number, (option, reason) in enumerate(zip(result["options"], result["option_explanations"]), start=1):
        mark = MARK_CORRECT if number == result["correct_answer"] else MARK_WRONG
        mine = " — **(your answer)**" if number == result["chosen"] else ""
        st.markdown(f"{mark} **{number}. {option}**{mine}  \n{reason}")
    if result["selection_explanation"]:
        st.info(f"**Reading the question (BEST / FIRST / MOST):** {result['selection_explanation']}")
    remedy = result.get("remediation")
    if remedy:
        with st.expander(f"Review before moving on: {remedy['name']}", expanded=True):
            st.markdown(f"**Definition:** {remedy['definition']}")
            for item in remedy["misconceptions"]:
                st.markdown(f"- Watch out: {item}")
            for item in remedy["exam_cues"][:2]:
                st.markdown(f"- Exam cue: {item}")
            st.caption(f"Full lesson: Study → objective {remedy['objective_id']}")


# --- Dashboard -------------------------------------------------------------------------------

def page_dashboard():
    st.header("Dashboard")
    hist = load_history()
    report = ws.dashboard(hist, context=load_evidence_context(hist))
    objectives = report["objectives"]
    rejected_note(report)
    due = sum(len(o["due"]) for o in objectives)
    weak = [o for o in objectives if o["status"] == "weak"]
    questioned = sum(o["questions"] > 0 for o in objectives)
    lessons = sum(o["has_lesson"] for o in objectives)
    st.subheader("Demonstrated evidence (your answers)")
    cols = st.columns(4)
    cols[0].metric("Answers saved", report["attempts"])
    cols[1].metric("Reviews due now", due)
    cols[2].metric("Weak objectives", len(weak))
    cols[3].metric("Objectives fully supported", sum(o["status"] == "supported" for o in objectives))
    st.subheader("Content coverage (what this engine can teach and test)")
    cols = st.columns(3)
    cols[0].metric("Objectives with lessons", f"{lessons} / {len(objectives)}")
    cols[1].metric("Objectives with questions", f"{questioned} / {len(objectives)}")
    cols[2].metric("Objectives with no questions yet", len(objectives) - questioned)
    st.markdown(EVIDENCE_NOTE)
    if questioned < len(objectives):
        st.warning(f"{len(objectives) - questioned} of {len(objectives)} objectives have no questions yet, so a "
                   "strong score here does not mean you are ready for the whole exam.")

    st.subheader("Exam domains")
    st.dataframe([{
        "Domain": f"{d['domain']} {d['name']}", "Exam weight": f"{d['weight']}%",
        "Objectives": d["objectives"], "With lessons": d["objectives_with_lessons"],
        "With questions": d["objectives_with_questions"],
        "Concepts with questions": f"{d['concepts_with_questions']} / {d['concepts']}",
        "Concepts supported": d["supported_concepts"], "Answers": d["attempts"], "Accuracy": pct(d["accuracy"]),
        "Weak objectives": ", ".join(d["weak_objectives"]) or "-", "Due": d["due"],
    } for d in report["domains"]], hide_index=True)

    st.subheader("All 28 objectives")
    st.dataframe([{
        "Objective": o["objective_id"], "Title": o["title"], "Status": STATUS_TEXT[o["status"]],
        "Lesson": "yes" if o["has_lesson"] else "no", "Questions": o["questions"],
        "Answers": o["attempts"], "Accuracy": pct(o["accuracy"]), "Weak concepts": len(o["weak_concepts"]),
        "Supported": f"{o['supported_concepts']} / {o['concepts_with_questions']}" if o["concepts_with_questions"] else "-",
        "Due": len(o["due"]),
    } for o in objectives], hide_index=True)

    st.subheader("Weak areas")
    if report["weak_concepts"]:
        for c in report["weak_concepts"][:10]:
            flag = " — **sure but wrong: likely misconception**" if c["misconception"] else ""
            st.markdown(f"- **{c['concept_id']} {c['name']}**: {c['correct']}/{c['attempts']} correct; "
                        f"revisit {', '.join(c['weak_questions'])}{flag}")
    else:
        st.write("No weak concepts in your saved answers." if report["attempts"] else "No answers saved yet.")
    st.subheader("Suggested next steps")
    for step in report["next_steps"] or ["Nothing due or weak. Continue with a lesson in Study."]:
        st.markdown(f"- {step}")


# --- Study -----------------------------------------------------------------------------------

def render_lesson(module):
    st.caption(f"Status: {curriculum.STATUS_LABELS[module['module_status']]} · about {module['estimated_minutes']} minutes")
    if module.get("scope", {}).get("status") == "partial":
        st.warning("This lesson is partial; some concepts are not covered yet.")
    st.markdown("**Learning outcomes**\n" + "\n".join(f"- {o}" for o in module["learning_outcomes"]))
    st.markdown("**Overview**")
    st.write(md(module["overview"]))
    for diagram in module["diagrams"]:
        st.markdown(f"**Diagram: {diagram['title']}**")
        st.code(diagram["text"], language=None)
        st.caption(diagram["text_alternative"])
    sources = {s["id"]: s for s in module["sources"]}
    for number, c in enumerate(module["concepts"], start=1):
        with st.expander(f"{number}. {c['name']} ({c['concept_id']})"):
            st.markdown(f"**Definition:** {c['definition']}")
            st.write(md(c["explanation"]))
            st.markdown("**Examples**\n" + "\n".join(f"- {e}" for e in c["examples"]))
            st.markdown("**Common mistakes**\n" + "\n".join(f"- {m}" for m in c["misconceptions"]))
            st.markdown("**Exam cues**\n" + "\n".join(f"- {e}" for e in c["exam_cues"]))
            st.caption("Sources: " + "; ".join(sources[r]["title"] for r in c["source_refs"]))
            note = curriculum.definition_note(c)
            if note:
                st.caption(note[0].upper() + note[1:])
    for comparison in module["comparisons"]:
        st.markdown(f"**Compare: {comparison['title']}**\n" + "\n".join(f"- {p}" for p in comparison["points"]))
    st.markdown("**Worked examples**")
    for example in module["worked_examples"]:
        st.markdown(f"- *Scenario:* {example['scenario']}  \n  *Analysis:* {example['analysis']}")
    st.markdown("**Summary**\n" + "\n".join(f"- {s}" for s in module["summary"]))
    st.markdown("**Caveats and limits of this lesson**\n" + "\n".join(f"- {c}" for c in module["caveats"]))
    st.markdown("**Sources**\n" + "\n".join(f"- [{s['id']}] {s['title']} ({s['authority'].replace('_', ' ')}). {s['url']}"
                                            for s in module["sources"]))


def render_exercises(module):
    """FL-14 (owner decision 2026-11-14): a READ-ONLY, prompt-only reference of the lesson's exercises. No answers,
    explanations, feedback, correctness marks or answer inputs are shown: web exercise feedback is deferred until a
    scanner-approved rendering path is designed (tracker FL-14 follow-up). The CLI --exercise mode is unchanged."""
    st.info("Practice prompts for self-study (read-only). Answers, explanations and feedback are **not shown** on the "
            "web yet. The command line can check the first exercise of this objective: "
            f"`python -m security_plus_engine.main --exercise {module['objective_id']}`.")
    names = {c["concept_id"]: c["name"] for c in module["concepts"]}
    for exercise in module["exercises"]:
        with st.expander(f"Exercise: {exercise['title']} ({len(exercise['items'])} prompts)"):
            st.markdown(exercise["instructions"])
            for axis in exercise["axes"]:
                st.markdown(f"**{axis['name']} choices:** " + "; ".join(names.get(c, c) for c in axis["options"]))
            st.markdown("\n".join(f"{n}. {item['prompt']}" for n, item in enumerate(exercise["items"], start=1)))


def page_study():
    st.header("Study")
    blueprint = curriculum.load_blueprint()
    lessons = set(ws.lesson_ids())
    objective = st.selectbox("Objective", list(blueprint), key="study-objective",
                             format_func=lambda o: f"{o} {blueprint[o]['title']}" + ("" if o in lessons else " (no lesson yet)"))
    info = blueprint[objective]
    st.subheader(f"{objective} {info['title']}")
    if objective not in lessons:
        count = len(ws.assessment_pool(objective))
        st.warning("No lesson has been written for this objective yet. The app does not generate lessons. "
                   + (f"{count} quiz question(s) exist for it (Adaptive Quiz)." if count else "It has no questions yet either."))
        st.markdown("**Official concepts in the objective map** (a list of names, not a lesson):")
        st.markdown("\n".join(f"- {cid} {name}" for cid, name in info["concepts"].items()))
        return
    try:
        module = ws.load_lesson(objective)
    except (ValueError, OSError) as exc:
        st.error(str(exc))
        return
    lesson_tab, exercises_tab, checks_tab = st.tabs(["Lesson", "Exercises", "Knowledge checks"])
    with lesson_tab:
        render_lesson(module)
    with exercises_tab:
        render_exercises(module)
    with checks_tab:
        # FL-14 (L-3): point to the reliable Study Release pages, not the experimental Adaptive Quiz / Spaced Review
        st.info("Knowledge-check practice here is **not saved** and does not count toward quiz evidence or the "
                "CLI's guided --study progress. Saved, scored practice for this objective is in Sequential Learning "
                "and Objective Test (also Domain Test, Mixed Practice and Custom Quiz).")
        for section, questions in ws.knowledge_checks(module):
            with st.expander(f"{section['title']} ({len(questions)} checks)"):
                for question in questions:
                    key = f"kc-{question.question_id}"
                    st.markdown("---")
                    question_header(question)
                    if key in st.session_state:  # a reference ({"chosen"}); the gate produces the feedback
                        st.markdown(question.prompt)
                        fb = revealed(gate.question_feedback, question.question_id, st.session_state[key]["chosen"],
                                      where="knowledge_check", sitting="study", ref=question.question_id,
                                      reveal_kind="immediate")
                        if fb:
                            show_feedback(fb)
                        if st.button("Try again", key=f"retry-{key}"):
                            del st.session_state[key]
                            st.rerun()
                        continue
                    submitted = answer_form(question, key)
                    if submitted:
                        st.session_state[key] = {"chosen": submitted[0]}
                        st.rerun()


# --- Quiz and Spaced Review (one session engine, two queues) -----------------------------------

def page_session(mode):
    review = mode == "review"
    st.header("Spaced Review" if review else "Adaptive Quiz")
    st.caption("Only questions whose review time has arrived, weakest concepts first." if review else
               "Unseen questions first, then due reviews, then the rest, ordered by your weakest concepts.")
    state_key = f"session-{mode}"
    session = st.session_state.get(state_key)
    by_id = ws.questions_by_id()

    if session is None:
        options = ["All"] + sorted({q.objective_id for q in ws.assessment_pool()})
        objective = st.selectbox("Objective", options, key=f"{mode}-objective")
        limit = st.number_input("Questions in this session", min_value=1, max_value=200, value=10, key=f"{mode}-limit")
        if st.button("Start", key=f"{mode}-start"):
            hist = load_history()
            chosen = None if objective == "All" else objective
            queue = guarded(ws.review_queue if review else ws.adaptive_queue, hist, chosen, int(limit))
            if not queue:
                upcoming = ws.next_review(hist, chosen) if review else None
                st.session_state[f"{mode}-empty"] = (
                    f"No reviews are due. Next review: {upcoming:%Y-%m-%d %H:%M} UTC." if upcoming else
                    "No reviews are due. Answer some questions first." if review else
                    "No questions are available for this filter.")
            else:
                st.session_state[state_key] = {"queue": queue, "index": 0, "attempt_id": ws.new_attempt_id(),
                                               "result": None, "correct": 0}
                st.session_state.pop(f"{mode}-empty", None)
            st.rerun()
        if st.session_state.get(f"{mode}-empty"):
            st.info(st.session_state[f"{mode}-empty"])
        return

    queue, index = session["queue"], session["index"]
    if index >= len(queue):
        st.success(f"Session complete: {session['correct']}/{len(queue)} correct.")
        st.write("Your answers were saved after each question. See Dashboard for updated evidence.")
        if st.button("Start a new session", key=f"{mode}-new"):
            del st.session_state[state_key]
            st.rerun()
        return

    question = by_id.get(queue[index])
    if question is None:  # removed from the bank since the queue was built
        st.warning(f"{queue[index]} is no longer in the question bank; it is skipped.")
        session.update(index=index + 1, attempt_id=ws.new_attempt_id(), result=None, shown_fp=None)
        if st.button("Next question", key=f"{mode}-skip"):
            st.rerun()
        return
    st.progress(index / len(queue), text=f"Question {index + 1} of {len(queue)}")
    question_header(question)
    if session["result"] is None:
        if not session.get("shown_fp"):  # round 6: the version shown is kept for recording and feedback
            session["shown_fp"] = ts.shown_version(question.question_id)
        submitted = answer_form(question, f"{mode}-{session['attempt_id']}")
        if submitted:
            if ts.shown_version(question.question_id) != session["shown_fp"]:
                st.error(f"{question.question_id} was revised after it was shown, so this answer was not graded or "
                         "saved. Move on to the next question.")
                return
            try:
                record, created = ws.record_attempt(question, submitted[0], submitted[1], session["attempt_id"])
            except ws.HistoryError as exc:
                st.error(str(exc))
                return
            done = load_history()
            try:  # CDX3-01: the caption is judged with full exposure and the shared evidence rule
                evidence = ws.concept_evidence(question.concept_id, done, context=ws.evidence_context(done))  # noqa
            except ws.HistoryError as exc:
                st.warning(str(exc))
                evidence = None
            session["result"] = {"chosen": record["answer"], "attempt_id": session["attempt_id"],  # a reference only
                                 "fingerprint": session["shown_fp"], "saved_correct": bool(record["correct"]),
                                 "evidence": None if evidence is None else (evidence["status"], evidence["due"]),
                                 "duplicate": not created}
            session["correct"] += bool(record["correct"]) and created
            st.rerun()
        if st.button("End session", key=f"{mode}-end"):
            del st.session_state[state_key]
            st.rerun()
        return

    result = session["result"]
    st.markdown(question.prompt)
    fb = revealed(gate.question_feedback, question.question_id, result["chosen"],
                  where="spaced_review" if review else "adaptive_quiz", sitting=result["attempt_id"],
                  ref=result["attempt_id"], shown_fingerprint=result["fingerprint"],
                  reveal_kind="immediate")  # round 14 (A3, MODES12-02): Spaced Review shows its OWN answer's feedback
    if fb:
        show_feedback(fb)
    else:
        st.markdown(f"Your saved result: **{'[Correct]' if result['saved_correct'] else '[Wrong]'}** (as recorded).")
    if result["evidence"]:
        status, due = result["evidence"]
        st.caption(f"Saved. Concept evidence: {status}; next review {due:%Y-%m-%d %H:%M} UTC.")
        experimental_label("The concept evidence status and next-review time (mastery evidence and review schedule)")
    if st.button("Next question", key=f"{mode}-next"):
        session.update(index=index + 1, attempt_id=ws.new_attempt_id(), result=None, shown_fp=None)
        st.rerun()


# --- Progress Analytics ----------------------------------------------------------------------

def rejected_note(report):
    """Overnight 2026-11-12 (MODES13-02, owner OQ-2): saved records the shared ingest step rejected are never counted
    as practice; say how many, as the CLI progress text does (progress.format_report)."""
    n = report.get("rejected_rows")
    if n:
        st.caption(f"Rejected records (not counted: malformed, contradictory or unidentified): {n}. Your saved file "
                   "is unchanged; these records are kept for diagnostics only.")


def page_analytics():
    st.header("Progress Analytics")
    hist = load_history()
    ctx = load_evidence_context(hist)
    report = ws.dashboard(hist, context=ctx)
    st.markdown(EVIDENCE_NOTE)
    rejected_note(report)

    st.subheader("Demonstrated evidence by objective")
    cal = report["calibration"]
    st.write("Confidence calibration (how often each rating was correct): " + "; ".join(
        f"{ws.CONFIDENCE_LABELS[c]} {cal[c][0]}/{cal[c][1]}" + (f" ({cal[c][0] / cal[c][1] * 100:.0f}%)" if cal[c][1] else "")
        for c in ("sure", "unsure", "guess")))
    attempted = [o for o in report["objectives"] if o["attempts"]]
    if attempted:
        st.bar_chart([{"Objective": o["objective_id"], "Accuracy %": round(o["accuracy"], 1)} for o in attempted],
                     x="Objective", y="Accuracy %")
        st.dataframe([{
            "Objective": o["objective_id"], "Status": STATUS_TEXT[o["status"]], "Answers": o["attempts"],
            "Correct": o["correct"], "Accuracy": pct(o["accuracy"]),
            "Concepts answered": f"{o['concepts_attempted']} / {o['concepts_with_questions']}",
            "Concepts supported": o["supported_concepts"], "Weak concepts": ", ".join(o["weak_concepts"]) or "-",
            "Sure but wrong": o["sure_wrong"], "Due": len(o["due"]),
        } for o in attempted], hide_index=True)
    else:
        st.write("No answers saved yet.")

    st.subheader("Content coverage of official SY0-701 items")
    st.caption("Agent transcription of the v5.0 objectives. Mapped ≠ taught ≠ assessed; reviewed L3 = independent "
               "AI-agent review, not human expert verification.")
    try:
        summary = ws.coverage_summary(hist, context=ctx)
    except ValueError as exc:
        st.error(str(exc))
        summary = {}
    st.dataframe([{"Objective": oid, "Official items": s["items"], "Mapped": s["mapped"], "Taught": s["taught"],
                   "Assessed": s["assessed"], "Reviewed (L3+)": s["reviewed_L3_or_better"],
                   "Your evidence supported": s["evidence_supported"]}
                  for oid, s in summary.items()], hide_index=True)

    untested = [o for o in report["objectives"] if o["status"] == "no_questions"]
    unanswered = [o for o in report["objectives"] if o["status"] == "not_started"]
    st.subheader("Untested areas")
    st.markdown(f"**No questions authored yet ({len(untested)}):** "
                + (", ".join(f"{o['objective_id']} {o['title']}" for o in untested) or "none")
                + ". Study these from other sources for now.")
    st.markdown(f"**Questions available but not yet answered ({len(unanswered)}):** "
                + (", ".join(o["objective_id"] for o in unanswered) or "none"))



# --- Phase 1 G: adaptive session, PBQ practice, mock exam, readiness -------------------------------------------------

def _now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


def page_adaptive():
    from security_plus_engine import adaptive_session
    st.header("Adaptive Session")
    st.caption("Learning mode: **Adaptive Mastery**. Each next question is chosen from your mastery evidence, your "
               "answer and your confidence. Confidence is required before the answer is revealed; every answer is "
               "saved immediately.")
    state = st.session_state.get("adaptive")
    by_id = ws.questions_by_id()
    if state is None:
        options = ["All"] + sorted({q.objective_id for q in ws.assessment_pool()})
        objective = st.selectbox("Objective", options, key="adaptive-objective")
        if st.button("Start adaptive session", key="adaptive-start"):
            guarded(ws.close_orphaned_adaptive_showings, load_history())  # MODES8-04: earlier open showings are spent
            chosen = None if objective == "All" else objective
            step = adaptive_session.start(_adaptive_pool(by_id), load_history(), load_pbq_history(), _now(), chosen,
                                          exposures=load_exposure_map())  # CX-4/CX-7: mock exposures are seen
            if not step.question_id:
                st.info(step.explanation + " " + ADAPTIVE_POOL_NOTE)
                show_hold_note(step.decision)
                return
            st.session_state["adaptive"] = {"step": step.to_dict(), "attempt_id": ws.new_attempt_id(), "result": None,
                                            "next": None, "session_id": ws.new_attempt_id()[:12], "objective": chosen,
                                            "answered": 0}
            st.rerun()
        return
    step = state["step"]
    question = by_id.get(step["question_id"])
    st.caption(f"Why this question: {step['explanation']}")
    if state["result"] is None:
        # round 6 (MODES6-01): only reviewed, non-retired items are served in this mode; the version shown is kept
        # and the item is re-checked (eligibility, version, spacing hold) before EVERY display and before recording
        if not state.get("shown_fp"):
            state["shown_fp"] = ts.shown_version(step["question_id"])
        problem = _adaptive_problem(step, state)
        if problem:
            st.warning(problem["explanation"])
            if st.button("Choose another question", key="adaptive-reselect"):
                _adaptive_leave(state)  # MODES7-03: a displayed, unanswered item is spent
                nxt = adaptive_session.start(_adaptive_pool(by_id), load_history(), load_pbq_history(), _now(),
                                             state["objective"], exposures=load_exposure_map())
                if not nxt.question_id:
                    st.info(nxt.explanation + " " + ADAPTIVE_POOL_NOTE)
                    show_hold_note(nxt.decision)
                    return
                state.update(step=nxt.to_dict(), attempt_id=ws.new_attempt_id(), result=None, shown_fp=None)
                st.rerun()
            if st.button("End session", key="adaptive-end-problem"):
                _adaptive_leave(state)
                del st.session_state["adaptive"]
                st.rerun()
            return
        lesson = step.get("lesson")
        if step["kind"] == "teach" and lesson and lesson.get("available"):
            with st.expander(f"Learn first: {lesson['name']}", expanded=True):
                st.markdown(f"**Definition:** {lesson['definition']}")
                for item in lesson.get("misconceptions", []):
                    st.markdown(f"- Watch out: {item}")
                for item in lesson.get("exam_cues", []):
                    st.markdown(f"- Exam cue: {item}")
                if lesson.get("definition_basis") == "official_term_only":
                    st.caption("This definition is AI-written and not yet verified against a primary source.")
        try:  # MODES7-03: the showing reaches the shared exposure ledger BEFORE the item is displayed
            ws.record_adaptive_showing(state["session_id"], state["attempt_id"], step["question_id"])
        except (OSError, ValueError) as exc:
            st.error(f"The exposure ledger could not be updated ({exc}); the question is not shown.")
            return
        state["displayed"] = state["attempt_id"]
        question_header(question)
        submitted = answer_form(question, f"adaptive-{state['attempt_id']}")
        if submitted:
            choice, confidence = submitted
            problem = _adaptive_problem(step, state)  # re-checked immediately before recording
            if problem:
                st.error(problem["explanation"] + " Your answer was not graded or saved.")
                return
            hist = load_history()
            record, nxt = adaptive_session.after_answer(question, choice, confidence, hist, load_pbq_history(), _now(),
                                                        step, session_id=state["session_id"],
                                                        objective=state["objective"], questions=_adaptive_pool(by_id),
                                                        exposures=load_exposure_map(),
                                                        attempt_id=state["attempt_id"])  # round 10: own showing
            extras = {k: record.get(k) for k in ("provisional", "source", "adaptive_decision", "session_id")}
            try:
                # round 11 (C1, U5): persist the record after_answer JUDGED (its timestamp), not a later write time
                saved, created = ws.record_attempt(question, choice, confidence, state["attempt_id"], extras=extras,
                                                   timestamp=record["timestamp"])
            except ws.HistoryError as exc:
                st.error(str(exc))
                return
            state.update(result={"chosen": saved["answer"], "attempt_id": state["attempt_id"],  # a reference only
                                 "provisional": bool(saved.get("provisional")), "fingerprint": state["shown_fp"],
                                 "saved_correct": bool(saved["correct"])},
                         next=nxt.to_dict(), answered=state["answered"] + created)
            st.rerun()
        if st.button("End session", key="adaptive-end"):
            _adaptive_leave(state)
            del st.session_state["adaptive"]
            st.rerun()
        return
    fb = revealed(gate.question_feedback, step["question_id"], state["result"]["chosen"], where="adaptive_session",
                  sitting=state["session_id"], ref=state["result"]["attempt_id"],
                  shown_fingerprint=state["result"]["fingerprint"], reveal_kind="immediate")
    if fb:
        st.markdown(fb["prompt"])
        show_feedback(fb)
    else:
        st.markdown(f"Your saved result: **{'[Correct]' if state['result']['saved_correct'] else '[Wrong]'}** "
                    "(as recorded).")
    if state["result"].get("provisional"):
        st.warning("Provisional practice item (not independently reviewed): it does not count toward mastery or readiness.")
    nxt = state["next"]
    st.info(f"**Next step:** {nxt['explanation']}")
    show_hold_note(nxt.get("decision"))
    if nxt["question_id"] and st.button("Continue", key="adaptive-next"):
        state.update(step=nxt, attempt_id=ws.new_attempt_id(), result=None, next=None, shown_fp=None)
        st.rerun()
    if not nxt["question_id"]:
        st.success(f"Session complete: {state['answered']} answers saved.")
    if st.button("End session", key="adaptive-end-after"):
        del st.session_state["adaptive"]
        st.rerun()


ADAPTIVE_POOL_NOTE = ("Adaptive Mastery serves only independently reviewed, non-retired questions; no such question is "
                      "available for this choice right now.")


def _adaptive_pool(by_id):
    """MODES7-05: Adaptive Mastery selects only eligible reviewed items (the same rule every other mode serves), so a
    draft is never chosen and then refused in a loop; exhaustion is reported by the engine's own explanation."""
    return [q for q in by_id.values() if ts.eligible_mcq(q)]


def _adaptive_leave(state):
    """MODES7-03: the displayed item is left unanswered: record the closing showing (never credit)."""
    if state.get("result") is None and state.get("displayed") == state.get("attempt_id"):
        try:
            ws.record_adaptive_unanswered(state["session_id"], state["attempt_id"], state["step"]["question_id"])
        except (OSError, ValueError) as exc:
            st.warning(f"The exposure ledger could not be updated ({exc}).")


def _adaptive_problem(step, state):
    """Why the Adaptive Session item may not be shown or recorded now (withdrawn: unreviewed, retired or removed;
    revised since shown; held for spacing), or None. The shared check Sequential Learning uses (ts.current_problem)."""
    cur = {"question_id": step["question_id"], "content_fingerprint": state.get("shown_fp")}
    holds = guarded(ts.holds_for, load_history(), exposures=load_exposure_map())
    return ts.current_problem(cur, holds) or ts.open_elsewhere_problem(step["question_id"])  # MODES6-02


def _exhibits(view):
    st.markdown(view["scenario"])
    for c in view.get("constraints", []):
        st.markdown(f"- {c}")
    for ex in view.get("exhibits", []):
        st.markdown(f"**{ex['title']}**")
        if ex["type"] == "table":
            st.table([dict(zip(ex["columns"], row)) for row in ex["rows"]])
        elif ex["type"] == "log":
            st.code("\n".join(f"{l['id']}  {l['text']}" for l in ex["lines"]))
        elif ex["type"] == "text":  # documented exhibit type (docs/pbq-framework.md); the CLI already renders it
            st.text(ex.get("text", ""))


def _blank(response):
    from security_plus_engine import pbq as pbq_engine
    return pbq_engine.is_blank_response(response)


def _restore(key, value):
    """Seed a widget from a saved answer once (widget state is dropped while the item is off screen)."""
    if key not in st.session_state and value is not None:
        st.session_state[key] = value


def _pbq_widgets(view, key, saved=None, problems=None):
    """Interactive inputs built ONLY from the public view (no solutions). Returns {task_id: response}.
    `saved` (a previously saved response) re-fills the widgets after navigation. Invalid rule-table lines are shown
    under the text area and collected in `problems` ({task_id: [messages]}) so callers can refuse to grade or save."""
    saved = saved or {}
    problems = {} if problems is None else problems
    responses = {}
    for task in view["tasks"]:
        tid, kind = task["task_id"], task["kind"]
        st.markdown(f"**{tid} ({task['points']} pts):** {task['prompt']}")
        k = f"{key}-{tid}"
        prior = saved.get(tid)
        if kind == "match":
            labels = {c["label"]: c["id"] for c in task["choices"]}
            names = {v: lbl for lbl, v in labels.items()}
            responses[tid] = {}
            for it in task["items"]:
                if isinstance(prior, dict) and isinstance(prior.get(it["id"]), str) and prior[it["id"]] in names:
                    _restore(f"{k}-{it['id']}", names[prior[it["id"]]])
                pick = st.selectbox(it["label"], ["—"] + list(labels), key=f"{k}-{it['id']}")
                if pick != "—":
                    responses[tid][it["id"]] = labels[pick]
        elif kind in {"multi_select", "order"}:
            # BR-02 (investigated 2026-11-08): one real mouse click opens this list once it is on screen. The
            # "click does not open" report came from Playwright scrolling the box into view during the click, which
            # makes react-aria close the just-opened popover (it closes on scroll); a person scrolls, then clicks.
            source = task["choices"] if kind == "multi_select" else task["items"]
            labels = {c["label"]: c["id"] for c in source}
            help_text = "Select in the correct order" if kind == "order" else "Select every applicable option"
            if kind == "order" and task.get("prerequisite_rule"):  # FL-11a: scoring transparency before submission
                st.warning(task["prerequisite_rule"])
            names = {v: lbl for lbl, v in labels.items()}
            if isinstance(prior, list):
                _restore(k, [names[x] for x in prior if isinstance(x, str) and x in names])
            responses[tid] = [labels[x] for x in st.multiselect(help_text, list(labels), key=k)]
        elif kind == "numeric":
            for f in task["fields"]:
                if isinstance(prior, dict) and isinstance(prior.get(f["id"]), str):
                    _restore(f"{k}-{f['id']}", prior[f["id"]])
            responses[tid] = {f["id"]: st.text_input(f"{f['label']} ({f.get('unit', '')})", key=f"{k}-{f['id']}")
                              for f in task["fields"]}
        else:
            fields = ["action"] + task["match_fields"]
            if task.get("critical_rule"):  # scoring transparency before submission (it names a category, no flows)
                st.warning(task["critical_rule"])
            st.caption("One rule per line: " + " ".join(fields) + ". Values: " +
                       "; ".join(f"{c}: {', '.join(task['columns'][c])}" for c in fields))
            if isinstance(prior, list):
                _restore(k, "\n".join(" ".join(str(r.get(f, "")) for f in fields).strip() for r in prior
                                      if isinstance(r, dict)))
            text = st.text_area("Rules (top to bottom)", key=k)
            rules, bad = ws.parse_rule_lines(task, text)  # final-run WA-02: strict, checked before grading
            if bad:
                problems[tid] = bad
                st.error(f"{tid}: fix these rule lines (nothing is graded or saved until they are valid):\n\n"
                         + "\n".join(f"- {b}" for b in bad))
            responses[tid] = rules
    return responses


def page_pbq():
    from security_plus_engine import pbq as pbq_engine, adaptive_session
    st.header("PBQ Practice")
    st.caption("Interactive performance-based practice. Partial credit is an internal practice policy, not CompTIA scoring.")
    items = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}
    state = st.session_state.setdefault("pbq", {})
    ids = list(items)
    # The page remembers its PBQ in non-widget state, so switching pages does not reset the choice or the result.
    pid = st.selectbox("PBQ", ids, index=ids.index(state["pbq_id"]) if state.get("pbq_id") in items else 0,
                       format_func=lambda i: f"{i} — {items[i]['title']}", key="pbq-choice")
    if state.get("pbq_id") != pid:
        state.clear()
        state.update(pbq_id=pid, attempt_id=ws.new_attempt_id(), result=None, shown_fp=ts.pbq_fingerprint(items[pid]))
    item = items[pid]
    view = pbq_engine.public_view(item, seed=state["attempt_id"])
    _exhibits(view)
    if state["result"] is None:
        problems = {}
        responses = _pbq_widgets(view, f"pbq-{state['attempt_id']}", problems=problems)
        confidence = st.radio("Confidence (required before grading)", list(ws.CONFIDENCE_LABELS), index=None,
                              horizontal=True, format_func=ws.CONFIDENCE_LABELS.get, key=f"pbq-conf-{state['attempt_id']}")
        # final-run WA-01: a partly blank PBQ is graded only after an explicit confirmation (as the mock exam does)
        incomplete = [] if _blank(responses) else ws.incomplete_pbq_tasks(view, responses)
        confirm = st.checkbox(f"I understand {', '.join(incomplete)} {'is' if len(incomplete) == 1 else 'are'} blank "
                              "or incomplete and will be graded as incomplete",
                              key=f"pbq-incomplete-{state['attempt_id']}") if incomplete else True
        if st.button("Submit PBQ", key=f"pbq-submit-{state['attempt_id']}"):
            if confidence is None:
                st.warning("Choose a confidence first. Nothing has been graded or saved.")
                return
            if problems:
                st.warning("Some rule lines are invalid (see above). Nothing has been graded or saved.")
                return
            if _blank(responses):
                st.warning("Nothing has been entered yet. A blank PBQ is not graded or saved.")
                return
            if not confirm:
                st.warning(f"Task(s) {', '.join(incomplete)} are blank or incomplete. Complete them, or tick the "
                           "confirmation box to grade anyway. Nothing has been graded or saved.")
                return
            if ts.pbq_fingerprint(item) != state.get("shown_fp"):  # MODES7-02: grade only the version shown
                st.error(f"{pid} was revised after it was shown, so this answer was not graded or saved. Start a new "
                         "attempt to answer the current version.")
                state.update(attempt_id=ws.new_attempt_id(), result=None, shown_fp=ts.pbq_fingerprint(item))
                return
            result = pbq_engine.grade(item, responses)
            try:
                ws.record_pbq_attempt(item, result, confidence, state["attempt_id"],
                                      content_fingerprint=state.get("shown_fp"), responses=responses)  # round 11 C1
            except ws.HistoryError as exc:
                st.error(str(exc))
                return
            # AC-04: the whole bank (retired items included), as the Adaptive Session passes it. Sourcing itself never
            # serves retired items or knowledge checks, but it needs their history for recency and similarity checks.
            step = adaptive_session.after_pbq(item, result, list(ws.questions_by_id().values()), load_history(),
                                              load_pbq_history(), _now(),
                                              exposures=load_exposure_map())  # round 11 (U8): the same exposures
            state.update(result={"responses": responses, "fingerprint": state.get("shown_fp")},  # references only
                         remediation=step.explanation)
            st.rerun()
        return
    graded = revealed(gate.pbq_feedback, pid, state["result"]["responses"], where="pbq_practice",
                      sitting=state["attempt_id"], ref=state["attempt_id"],
                      shown_fingerprint=state["result"]["fingerprint"], reveal_kind="immediate")
    if graded:
        show_pbq_result(graded)
    experimental_label("The next-step suggestion below (adaptive selection)",
                       "The PBQ score and feedback above are reliable practice grading.")
    st.markdown(f"**Next step:** {state.get('remediation')}")
    if st.button("Try again (new attempt)", key="pbq-again"):
        state.update(attempt_id=ws.new_attempt_id(), result=None, shown_fp=ts.pbq_fingerprint(item))
        st.rerun()


def show_pbq_result(result):
    """A graded PBQ: score, per-task feedback with the explanation of every item, and the debrief."""
    st.subheader(f"Score {result['score']:g}/{result['max']} ({result['fraction']:.0%})")
    st.caption(result["scoring_note"])
    for tid, task in result["tasks"].items():
        st.markdown(f"**{tid}: {task['status']}** ({task['score']:g}/{task['max']})")
        for row in task["feedback"]:
            if "problem" in row:
                st.markdown(f"- {MARK_PROBLEM} {row['problem']}")
            elif "flow" in row:
                st.markdown(f"- {MARK_CORRECT if row['correct'] else MARK_WRONG} {' → '.join(row['flow'].values())}: got {row['result']}, "
                            f"expected {row['expected']}. {row['explanation']}")
            elif "solution" in row:
                steps = row.get("solution_labels") or row["solution"]
                yours = row.get("given_labels") or row.get("given") or []
                st.markdown("- Correct order: " + " → ".join(f"({n}) {s}" for n, s in enumerate(steps, 1))
                            + f". {row['explanation']}")
                st.markdown("- Your order: " + (" → ".join(f"({n}) {s}" for n, s in enumerate(yours, 1)) or "—"))
            else:
                ok = row.get("correct", row.get("selected") == row.get("should_select"))
                picked = "" if "selected" not in row else (" (you selected it)" if row["selected"] else
                                                          " (you did not select it)")
                st.markdown(f"- {MARK_CORRECT if ok else MARK_WRONG} {row['item']}{picked}: {row['explanation']}")
    st.info(f"**Debrief:** {result['debrief']}")


MOCK_TIMER_REFRESH_SECONDS = 15
MOCK_WARN_MINUTES = 5


def _mock_countdown(deadline):
    """Final-run WA-03: time left, recomputed on every rerun and (where Streamlit supports fragments) refreshed every
    MOCK_TIMER_REFRESH_SECONDS without reloading the item. At the deadline it reruns the whole page, which submits
    the exam and shows the explicit "time expired" message."""
    from datetime import timedelta
    remaining = max(deadline - _now(), timedelta(0))
    st.markdown(f"**Time left: {str(remaining).split('.')[0]}** (deadline {deadline:%H:%M} UTC)")
    if remaining <= timedelta(0):
        st.error("Time expired. The exam is being submitted; answers entered after the deadline are not counted.")
        st.rerun()  # the next full run sees the expired exam and submits it (it never reaches this line again)
    elif remaining <= timedelta(minutes=MOCK_WARN_MINUTES):
        st.warning(f"Less than {MOCK_WARN_MINUTES} minutes left. Save your current answer; answers entered after "
                   "the deadline are not counted.")


if hasattr(st, "fragment"):
    _mock_countdown = st.fragment(run_every=MOCK_TIMER_REFRESH_SECONDS)(_mock_countdown)


def page_mock():
    from datetime import datetime
    from security_plus_engine import mock_exam, pbq as pbq_engine
    st.header("Mock Exam")
    st.caption("Timed, domain-weighted practice exam. No feedback until you submit. Raw percentage only — not a "
               "CompTIA scaled score or a pass prediction. Progress is saved after every action.")
    st.caption(MOCK_MODE_NOTE)
    profile = mock_exam.load_profile()
    pbqs = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}
    by_id = ws.questions_by_id()
    if "mock_result" in st.session_state:
        r = st.session_state["mock_result"]
        st.subheader(f"Result: {percent_cell(r['overall']['percent'])} raw ({score_cell(r['minutes_used'])} of "
                     f"{r['duration_minutes']} min)")
        if st.session_state.get("mock_expired_note"):
            st.warning(st.session_state["mock_expired_note"])
        # BR-01: rounded points and "%" strings, not raw floats such as 0.0000
        st.table([score_row("part", k, r[k]) for k in ("overall", "mcq", "pbq", "unseen", "repeated")])
        st.table([score_row("domain", d, v) for d, v in r["by_domain"].items()])
        st.caption(r["scoring_note"])
        extra = revealed(gate.mock_review, r)  # the gate records every reveal first; None = withheld
        if extra is None:
            st.error("The answer review is withheld until its exposure can be recorded.")
            st.stop()
        with st.expander("Review missed items", expanded=False):
            for row in extra["missed"]:
                show_missed_row(row)
        st.markdown("**Weak concepts in this mock:** " + (", ".join(
            f"{c['concept_id']} ({c['correct']}/{c['answered']}" + (", sure but wrong" if c["sure_but_wrong"] else "")
            + ")" for c in extra["weak_concepts"]) or "none"))
        with st.expander("Full answer review (every option explained)", expanded=False):
            for n, row in enumerate(extra["review"], 1):
                show_review_row(row, n)
        if st.button("Close result", key="mock-close"):
            del st.session_state["mock_result"]
            st.session_state.pop("mock_expired_note", None)
            st.rerun()
        return
    try:
        state = ws.load_mock_progress(question_ids=set(by_id), pbq_ids=set(pbqs))
    except ws.HistoryError as exc:
        st.warning(str(exc))
        state = None
    if state is None:
        st.session_state.pop("mock-submit", None)  # no exam in progress: a stale submit request means nothing
        size = st.selectbox("Length", [10, 30, 90], index=2, key="mock-size")
        st.caption("Only full-length (90-item) mocks count toward the experimental readiness gate; shorter ones are practice.")
        experimental_label("A mock's readiness qualification (whether it counts toward the readiness gate)",
                           "The mock's raw percentage and answer review are reliable practice scoring.")
        past = load_mock_history()
        if past:  # results persist in mock history, so they survive refreshes and restarts (audit G4 D6)
            with st.expander(f"Past mock results ({len(past)})", expanded="mock_result" not in st.session_state):
                def part(r, key, field):
                    value = r.get(key)
                    return value.get(field) if isinstance(value, dict) else None
                def num(value, fmt):  # odd history values (strings, lists) are shown as '-', never raise
                    ok = isinstance(value, (int, float)) and not isinstance(value, bool)
                    return fmt(value) if ok else "-"
                st.table([{"submitted (UTC)": str(r.get("submitted_at") or "")[:16], "items": part(r, "overall", "items"),
                           "raw %": num(part(r, "overall", "percent"), percent_cell),
                           "unseen %": num(part(r, "unseen", "percent"), percent_cell),
                           "minutes": num(r.get("minutes_used"), score_cell)}
                          for r in reversed(past[-10:]) if isinstance(r, dict)])
        if st.button("Start mock exam", key="mock-start"):
            if Path(ws.MOCK_PROGRESS_PATH).exists():  # an unreadable in-progress file was left in place: never overwrite
                st.error(f"A previous in-progress mock at {ws.MOCK_PROGRESS_PATH} could not be read and was left in "
                         "place. Move it aside (or fix its permissions) before starting a new mock.")
                return
            seed = int(_now().timestamp())
            validated = [q for q in ws.assessment_pool()
                         if (q.content_review or {}).get("status") in {"independent_agent_reviewed", "human_verified"}]
            try:
                # MODES6-02 (round 6): items on screen in an open quiz/Sequential session count as seen for selection
                ledger = ws.read_exposure_ledger() + ts.open_showing_ledger_rows()
            except (ws.HistoryError, ts.SessionError) as exc:
                st.error(str(exc))
                return
            # MODES7-06: only eligible PBQs (reviewed, not retired), the rule fixed-form sessions use
            form = mock_exam.assemble_form(validated, [p for p in pbqs.values() if ts.eligible_pbq(p)], load_history(),
                                           load_pbq_history(),
                                           profile, seed, total_items=size, pbq_count=1 if size < 30 else 3,
                                           mock_history=load_mock_history(), exposure_ledger=ledger)
            ws.save_mock_progress({"form": form, "started_at": _now().isoformat(), "responses": {}, "confidence": {},
                                   "flagged": [], "position": 0})
            st.rerun()
        return
    shown_key = f"mock-shown-{state['started_at']}"
    if st.session_state.get(shown_key) not in (None, state["position"]):
        st.warning(f"This exam was moved to item {state['position'] + 1} in another tab or window. Any answer you "
                   "had not saved on the item you were viewing was not recorded; check it before continuing.")
    st.session_state[shown_key] = state["position"]
    form, n = state["form"], len(state["form"]["items"])
    started = learning.utc_time(state["started_at"])  # validated by load_mock_progress with the same parser
    session = mock_exam.MockExamSession(form, started, {int(k): v for k, v in state["responses"].items()},
                                        {int(k): v for k, v in state["confidence"].items()}, set(state["flagged"]),
                                        state["position"])
    # Always consume the submit flag: a flag left over from an expired or already finished exam must never submit the
    # next one (audit M6).
    submit_requested = st.session_state.pop("mock-submit", False)
    expired = session.expired(_now())
    if expired or submit_requested:
        if expired and not submit_requested:  # final-run WA-03: say so explicitly, never drop answers silently
            st.session_state["mock_expired_note"] = (
                f"Time expired at {session.deadline:%H:%M} UTC, so the exam was submitted automatically. Answers "
                "saved before the deadline were scored; any answer entered or changed after it was not counted.")
        session.submit(_now())
        result = mock_exam.score_session(session, by_id, pbqs, profile)
        try:
            for row in result["items"]:
                # Only real responses with the learner's own confidence become PBQ evidence (never a default).
                # MODES7-02: never from a PBQ version other than the one shown (score_session leaves no result)
                if row["kind"] == "pbq" and row["answered"] and row.get("confidence") in ws.CONFIDENCE_LABELS \
                        and row.get("result") is not None and not row.get("version_changed_since_shown"):
                    saved_input = (state["responses"] or {}).get(str(row.get("index")))
                    ws.record_pbq_attempt(pbqs[row["id"]], row["result"], row["confidence"],
                                          f"mock-{state['started_at']}-{row['id']}", mode="mock_exam",
                                          shown_at=state["started_at"],
                                          content_fingerprint=row.get("content_fingerprint"),
                                          responses=saved_input if isinstance(saved_input, dict) else None)
            ws.finish_mock(mock_exam.mock_record(result))
        except ws.HistoryError as exc:
            st.error(f"{exc} Your in-progress exam file was kept; fix the history file and reopen this page.")
            st.stop()
        # round 5: keep the compact record (no PBQ solutions or other feedback) plus display facts; every review is
        # produced by the reveal gate on each render
        st.session_state["mock_result"] = ts.mock_display_record_with_inputs(result, state["form"], state["responses"])
        st.rerun()
    st.caption(f"Item {session.position + 1} of {n} · answered "
               f"{n - len(session.unanswered())} · flagged {len(session.flagged)} (resumes after refresh)")
    _mock_countdown(session.deadline)
    item = session.current()
    key = f"mock-{state['started_at']}-{session.position}"
    if item["kind"] == "mcq":
        q = by_id[item["id"]]
        st.markdown(q.prompt)
        prior = state["responses"].get(str(session.position))
        choice = st.radio("Answer", list(range(1, 5)), index=None if prior is None else prior - 1,
                          format_func=lambda i: md(f"{i}. {q.options[i - 1]}"), key=f"{key}-a")
        response = choice
    elif not ts.eligible_pbq(pbqs[item["id"]]) or (item.get("content_fingerprint")
                                                    and ts._revised(item, pbqs=pbqs)):
        # MODES8-05 / MODES8-02: a PBQ retired, unreviewed or changed since this mock was assembled is not shown; it
        # is left out of the score (mock_exam.score_session) and gives no evidence
        st.warning(f"{item['id']} was withdrawn or changed after this mock was assembled, so it is not shown and is "
                   "left out of your score. Continue with the next item.")
        response = None
    else:
        view = pbq_engine.public_view(pbqs[item["id"]], seed=state["started_at"])
        _exhibits(view)
        pbq_problems = {}
        response = _pbq_widgets(view, key, state["responses"].get(str(session.position)), problems=pbq_problems)
        if _blank(response) or pbq_problems:
            response = None  # an empty PBQ (or one with invalid rule lines, WA-02) is unanswered, never scored
    saved_conf = state["confidence"].get(str(session.position))
    conf_options = list(ws.CONFIDENCE_LABELS)
    conf = st.radio("Confidence", conf_options, index=conf_options.index(saved_conf) if saved_conf in conf_options else None,
                    horizontal=True, format_func=ws.CONFIDENCE_LABELS.get, key=f"{key}-c")
    pos = str(session.position)
    if pos in state["responses"]:
        st.caption("Saved: this answer and confidence are stored" if state["responses"][pos] == response
                   and state["confidence"].get(pos) == conf
                   else "Changed since last save")

    def stash():
        """Keep a complete answer when navigating, so a choice is never lost for want of clicking Save."""
        if response is not None and conf is not None:
            state["responses"][pos], state["confidence"][pos] = response, conf
            return True
        return False

    cols = st.columns(5)
    if cols[0].button("Save answer", key=f"{key}-save"):
        if not stash():
            st.warning("Choose an answer and a confidence to save.")
        else:
            ws.save_mock_progress(state)
            st.rerun()
    for col, label, suffix, move in ((cols[1], "Previous", "prev", -1), (cols[2], "Next", "next", 1)):
        if col.button(label, key=f"{key}-{suffix}"):
            stash()
            state["position"] = min(n - 1, max(0, session.position + move))
            st.session_state[shown_key] = state["position"]  # this tab moved it: not a move from another tab
            ws.save_mock_progress(state)
            st.rerun()
    if cols[3].button("Flag / unflag", key=f"{key}-flag"):
        stash()
        state["flagged"] = sorted(set(state["flagged"]) ^ {session.position})
        ws.save_mock_progress(state)
        st.rerun()
    if (response is not None or conf is not None) and not (pos in state["responses"] and state["responses"][pos] == response):
        st.caption("An answer is kept when you Save or move with Previous/Next/Flag once both answer and confidence are set.")
    with st.expander(f"Review and jump ({n - len(session.unanswered())} answered, {len(session.flagged)} flagged)"):
        status = {i: ("flagged, " if i in session.flagged else "") +
                  ("answered" if str(i) in state["responses"] else "unanswered") for i in range(n)}
        target = st.selectbox("Go to item", list(range(n)), index=session.position,
                              format_func=lambda i: f"{i + 1} ({status[i]})", key=f"{key}-jump-to")
        if st.button("Go to item", key=f"{key}-jump"):
            stash()
            state["position"] = target
            st.session_state[shown_key] = state["position"]
            ws.save_mock_progress(state)
            st.rerun()
    unanswered = len(set(session.unanswered()) - ({session.position} if response is not None and conf is not None
                                                  else set()))
    confirm = st.checkbox(f"I understand {unanswered} items are unanswered", key=f"{key}-confirm") if unanswered else True
    if cols[4].button("Submit exam", key=f"{key}-submit"):
        if not confirm:
            st.warning(f"{unanswered} items are unanswered. Tick the confirmation box to submit anyway.")
        else:
            stash()
            ws.save_mock_progress(state)
            st.session_state["mock-submit"] = True
            st.rerun()


def page_readiness():
    from security_plus_engine import mastery, mock_exam, readiness
    st.header("Readiness")
    st.warning("EXPERIMENTAL: these readiness heuristics have not been validated against real exam outcomes. They are "
               "not a CompTIA score, scaled-score estimate or pass prediction. Unreviewed and generated practice never "
               "counts.")
    hist = load_history()
    pool = list(ws.questions_by_id().values())
    try:
        ledger = ws.read_exposure_ledger()
    except ws.HistoryError as exc:  # CDX4-02: fail closed: no readiness from incomplete exposure
        st.error(f"{exc} Readiness and mastery are withheld until the exposure ledger is readable.")
        st.stop()
    # CYC8-01: the same exposure source as the evidence context (ledger + open test-session showings), fail closed
    report = guarded(ws.readiness_report, pool, hist, load_pbq_history(), load_mock_history(),
                     mock_exam.load_profile()["published_facts"]["domain_weights"], _now(), exposure_ledger=ledger)
    # RM-07: bank performance only; the best result is "bank targets met; external criteria not verified"
    st.info(f"**{report['scope']}** Not measured here: " + "; ".join(report["not_measured"]) + ". Bank mastery "
            "(Objective Mastery page) and these readiness gates are different things: neither is exam readiness.")
    st.subheader(f"Verdict: {report['verdict'].replace('_', ' ')}")
    c = report["counts"]
    st.markdown(f"**Qualifying fresh mocks:** {c['qualifying_fresh_mocks']}; mock domains covered: "
                f"{', '.join(c['mock_domains_covered']) or 'none'}; guess-heavy mocks flagged: {c['guess_heavy_mocks']}; "
                f"first attempts older than the evidence window (not counted): {c['stale_first_attempts']}")
    st.table([{"gate": g["gate"], "met": "yes" if g["met"] else "no", "evidence": g["detail"]} for g in report["gates"]])
    m = report["mcq"]
    st.table([{"measure": k, **m[k]} for k in ("unseen", "repeated", "retained", "recent", "recognition", "application") if k in m])
    if m.get("by_difficulty"):
        st.table([{"difficulty (first attempts, confident)": k, **v} for k, v in m["by_difficulty"].items()])
    state = guarded(ws.concept_mastery, pool, hist, load_pbq_history(), _now())  # CX-2: same exposures as the engine
    stages = {}
    for row in state.values():
        stages[row["stage"] or "none yet"] = stages.get(row["stage"] or "none yet", 0) + 1
    st.markdown(f"**Concept mastery stages** (concepts with evidence: {len(state)}): " +
                (", ".join(f"{k}: {v}" for k, v in sorted(stages.items())) or "none"))
    p, mk = report.get("pbq") or {}, report.get("mock_exams") or {}
    st.markdown(f"**PBQs:** {p.get('distinct_pbqs', 0)} distinct attempted; first-attempt mean "
                f"{pct(p.get('first_attempt_mean'))}. **Mock exams:** {mk.get('count', 0)} on {mk.get('days', 0)} day(s).")
    if report.get("untested_objectives"):
        st.markdown(f"**Objectives with no validated evidence yet:** {', '.join(report['untested_objectives'])}")
    at_risk = sorted(cid for cid, row in state.items() if any(row[d]["level"] == "at_risk" for d in mastery.CORE))
    st.markdown(f"**At risk (re-practise):** {', '.join(at_risk) or 'none'}")
    unreachable = mastery.reachability_summary(mastery.reachability(pool))["unreachable_concepts"]
    if unreachable:  # AC-02: a content gap, not a learner weakness
        st.info(f"**{UNREACHABLE_TEXT}** for {len(unreachable)} concept(s): the bank has fewer than the required "
                "reviewed questions in every dimension, so no amount of correct answers can show mastery there yet. "
                "This is a gap in the question bank, not a sign that you are weak: " + ", ".join(unreachable))
    st.markdown(f"**Weak objectives:** {', '.join(report['weak_objectives']) or 'none detected'}")


def page_today():
    from security_plus_engine import pbq as pbq_engine, study_plan
    st.header("Today's study plan")
    st.caption("A suggestion built from your saved, validated practice. Nothing here is saved; start any part from "
               "the matching page in the sidebar.")
    hist, pbq_hist = load_history(), load_pbq_history()
    plan = guarded(lambda: study_plan.build_plan(list(ws.questions_by_id().values()), hist, pbq_hist,
                                                 pbq_engine.load_pbqs(), _now(), exposures=ws.exposure_map()))  # CX-2
    st.markdown(f"**About {plan['estimated_minutes']} minutes.** {plan['note']}")
    titles = {"review": "1. Spaced review (Spaced Review page)", "remediation": "2. Fix weak spots (Study, then "
              "Adaptive Session)", "new": "3. New material (Adaptive Session)", "pbq": "4. Practical task "
              "(PBQ Practice)", "lesson": "5. Lesson to read (Study)"}
    for part in plan["parts"]:
        st.subheader(titles[part["kind"]])
        st.caption(f"Why: {part['why']}")
        if part["items"]:
            st.table(part["items"])
        else:
            st.markdown("Nothing needed here today.")


def _cell(value):
    """Table cells as text, so a column mixing numbers and "-" renders without type coercion."""
    return "-" if value is None else str(value)


def page_tracker():
    """Issue #2: the Student Readiness Tracker (readiness_tracker.build_tracker through ws.tracker_report; read-only)
    plus the external benchmark log form (the only write: a new record in external_benchmarks.json)."""
    from security_plus_engine import benchmark_log, readiness_tracker as rt
    st.header("Readiness Tracker")
    st.warning("EXPERIMENTAL: built from this engine's heuristics, which have not been validated against real exam "
               "outcomes. Nothing here is a CompTIA score, a scaled-score estimate or a pass prediction.")
    hist = load_history()
    tr = guarded(ws.tracker_report, hist, _now())
    o = tr["overall"]
    st.subheader(f"Overall status: {o['verdict_text']}")
    st.caption(f"Readiness verdict (verbatim): {o['verdict']}. Gates met: {o['gates_met']} of {o['gates_total']}.")
    st.info(o["note"] + " Not measured here: " + "; ".join(o["not_measured"]) + ".")
    f = tr["freshness"]
    st.markdown(f"**Report generated:** {f['generated_at']} UTC. **Latest valid evidence:** "
                f"{f['latest_valid_evidence_at'] or 'none yet'}"
                + (f" ({f['evidence_age_days']} day(s) ago)" if f["evidence_age_days"] is not None else "") + ".")
    if f["state"] == "insufficient_data":
        st.info("Insufficient data: no valid evidence has been recorded yet. Answers on reviewed questions, PBQs and "
                "full timed mocks will appear here as you study.")
    tt = tr["totals"]
    st.markdown(f"**Concepts:** {tt['concepts']}; **practised** {tt['practised']}; **lesson studied** "
                f"{tt['lesson_studied']}; **supported** {tt['supported']}; **demonstrated** (every intended dimension) "
                f"{tt['demonstrated']}; **weak** {tt['weak']}; **at risk** {tt['at_risk']}.")

    st.subheader("Coverage across all 28 objectives")
    st.caption("Practised and studied are practice; supported and demonstrated are valid evidence. 'Last evidence' "
               "is the latest answer the shared evidence rule accepts.")
    if tr["coverage"]["state"] == "withheld_error":
        st.error(tr["coverage"]["error"])
    if tr["lesson_progress"]["state"] == "withheld_error":
        st.error(tr["lesson_progress"]["error"])
    st.table([{"objective": ob["objective_id"], "domain": ob["domain"], "state": ob["state"].replace("_", " "),
               "concepts": ob["concepts"], "practised": ob["practised"], "studied": ob["lesson_studied"],
               "supported": ob["supported"], "demonstrated": ob["demonstrated"], "weak": ob["weak"],
               "at risk": ob["at_risk"], "due": ob["due_now"],
               "official items assessed": (f"{ob['official_items']['assessed']}/{ob['official_items']['items']}"
                                           if ob["official_items"] else "-"),
               "last evidence": _cell(ob["latest_valid_evidence_at"])} for ob in tr["objectives"]])

    st.subheader("Concept drill-down")
    oids = [ob["objective_id"] for ob in tr["objectives"]]
    titles = {ob["objective_id"]: ob["title"] for ob in tr["objectives"]}
    oid = st.selectbox("Objective", oids, format_func=lambda x: f"{x} {titles[x]}", key="tracker-objective")
    ob = next(x for x in tr["objectives"] if x["objective_id"] == oid)
    cid = st.selectbox("Concept", ob["concept_ids"], format_func=lambda c: f"{c} {tr['concepts'][c]['name']}",
                       key="tracker-concept")
    c = tr["concepts"][cid]
    st.markdown(f"**{cid} {c['name']}** - state: {c['state'].replace('_', ' ')}; reviewed questions: "
                f"{c['reviewed_questions']}; practised: {'yes' if c['practised'] else 'no'}; lesson studied: "
                f"{'yes' if c['lesson_studied'] else 'no'}; supported: {'yes' if c['supported'] else 'no'}; "
                f"demonstrated (all intended): {'yes' if c['intended_demonstrated'] else 'no'}.")
    st.table([{"dimension": rt.DIMENSION_LABEL[d], "level": LEVEL_TEXT.get(v["level"], v["level"]),
               "intended": "yes" if v["intended"] else "no",
               "can be demonstrated": "yes" if v["reachable"] else UNREACHABLE_TEXT,
               "sure-correct answers": v["sure_correct_answers"], "latest sure-correct": _cell(v["latest_sure_correct"]),
               "turns at risk on": _cell(v["turns_at_risk_on"]), "why at risk": _cell(v["at_risk_reason"])}
              for d, v in c["dimensions"].items()])
    st.markdown(f"**Retention:** {c['retention']}; **PBQ:** {c['pbq']}; **calibration:** {c['calibration']}; "
                f"**reviews due now:** {c['due_now']} (overdue {c['days_overdue']} day(s)); **next review:** "
                f"{c['next_review_at'] or '-'}; **last valid evidence:** {c['latest_valid_evidence_at'] or '-'}.")
    if c["weak"]:
        st.markdown("**Weak:** " + "; ".join(c["weak_reasons"]))
    if c["missing_evidence"]:
        st.markdown("**Missing evidence:**\n" + "\n".join(f"- {m}" for m in c["missing_evidence"]))
    st.caption(c["explanation"])

    st.subheader("Retained mastery per dimension")
    dims = tr["dimensions"]["overall"]
    st.table([{"dimension": rt.DIMENSION_LABEL.get(d, d.capitalize() if d != "pbq" else "PBQ"),
               "demonstrated": v["demonstrated"], "at risk": v["at_risk"], "emerging": v["emerging"],
               "none": v["none"], "intended for": _cell(v.get("intended"))} for d, v in dims.items()])

    st.subheader("Spaced review")
    r = tr["reviews"]
    st.markdown(f"**Due now:** {r['due_now']} (most overdue {r['most_overdue_days']} day(s)). **Next review:** "
                f"{r['next_review_at'] or 'none scheduled'}.")
    if r["due"]:
        st.table(r["due"][:20])

    st.subheader("Weak and at-risk concepts")
    if tr["weak"]["concepts"]:
        st.table(tr["weak"]["concepts"][:30])
    else:
        st.markdown("No weak concepts detected from valid evidence (insufficient data is not the same as strength).")
    if tr["at_risk"]["rows"]:
        st.table(tr["at_risk"]["rows"][:30])

    st.subheader("Attempts vs valid evidence")
    a = tr["evidence_accounting"]["mcq"]
    fa = tr["evidence_accounting"]["first_attempts"]
    st.table([{"measure": "answers recorded", "count": a["attempts"]},
              {"measure": "valid: sure and correct (positive evidence)", "count": a["positive_evidence"]},
              {"measure": "valid: wrong (counts against you)", "count": a["negative_evidence"]},
              {"measure": "valid but correct without 'sure' (never positive)", "count": a["correct_not_sure"]},
              {"measure": "excluded (no evidence)", "count": a["excluded_total"]},
              {"measure": "readiness first attempts counted (last 60 days)", "count": fa["first_attempts_counted"]},
              {"measure": "repeats (not first attempts)", "count": fa["repeats_not_counted"]},
              {"measure": "first attempts older than 60 days", "count": fa["older_than_window_not_counted"]}])
    if a["excluded"]:
        st.table([{"excluded because": rt.BLOCKER_TEXT.get(k, k), "code": k, "answers": v}
                  for k, v in a["excluded"].items()])

    st.subheader("Timed mock exams")
    m = tr["mocks"]
    st.markdown(f"**Qualifying fresh mocks:** {m['qualifying']} (the readiness gate needs {m['needed']}).")
    if m["results"]:
        st.table([{"submitted": row["day"], "score": percent_cell(row["percent"]),
                   "never-seen items": percent_cell(row["never_seen_percent"]), "fresh items": _cell(row["fresh_items"]),
                   "qualifying": "yes" + (" (counted)" if row["counted"] else "") if row["qualifying"] else "no",
                   "why not counted": "; ".join(row["reasons_text"]) or "-",
                   "by domain": ", ".join(f"{d} {_cell(v)}%" for d, v in row["by_domain"].items()) or "-"}
                  for row in m["results"]])
    else:
        st.markdown("No mock exams recorded yet.")
    p = tr["pbqs"]
    st.subheader("PBQ first attempts")
    st.markdown(f"**First attempts:** {p['distinct']} ({p['recent_distinct']} in the last 60 days, "
                f"{p['recent_competencies']} competencies; need {p['needed']['pbqs']} from "
                f"{p['needed']['competencies']}). Shown before their first attempt (not counted): "
                f"{p['not_first_attempts']}.")
    if p["first_attempts"]:
        st.table(p["first_attempts"])

    st.subheader("Blockers and missing evidence")
    learner = tr["blockers"]["learner"]
    if learner:
        st.table([{"gate not met": g["gate"], "evidence": g["detail"]} for g in learner])
    if tr["missing_evidence"]:
        st.table([{"missing": x["text"], "have": x["have"], "need": x["need"]} for x in tr["missing_evidence"]])
    gaps = tr["blockers"]["content_gaps"]
    if gaps["unreachable_concepts"] or gaps["objectives_without_questions"]:
        st.info(f"Content gaps (not your weakness): {len(gaps['unreachable_concepts'])} concept(s) cannot be "
                "demonstrated with the current reviewed bank.")

    st.subheader("Next actions")
    st.table(tr["next_actions"])

    st.subheader("Reassessment dates")
    rs = tr["reassessment"]
    st.table([{"what": "next spaced review", "date": _cell(rs["next_review_at"])},
              {"what": "newest qualifying mock must be repeated by",
               "date": _cell(rs["newest_qualifying_mock_must_be_repeated_by"])},
              {"what": "oldest counted mock leaves the 30-day window", "date": _cell(rs["oldest_counted_mock_leaves_window_on"])},
              {"what": "oldest counted first attempt leaves the 60-day window",
               "date": _cell(rs["oldest_counted_first_attempt_leaves_window_on"])}]
             + [{"what": f"{x['concept_id']} {x['dimension']} turns at risk without new evidence", "date": x["date"]}
                for x in rs["demonstrated_turns_at_risk"][:10]])

    st.subheader("External benchmarks (uncalibrated comparison)")
    b = tr["benchmarks"]
    st.caption(b["note"])
    if b["state"] == "withheld_error":
        st.error(b["error"])
    elif not b["records"]:
        st.markdown(b["no_results_note"])
    for comp in b["comparison"]:
        st.markdown(f"**{comp['provider']}** ({comp['taken_on']}): {comp['score_percent']}% total")
        st.table([{"domain": row["domain"], "your recorded %": _cell(row["benchmark_percent"]),
                   "engine first-attempt %": _cell(row["engine_first_attempt_percent"])
                   if row["engine_first_attempt_percent"] is not None else "insufficient data",
                   "engine first attempts": row["engine_first_attempts"],
                   "difference (points)": _cell(row["difference_points"])} for row in comp["domains"]])
    if b["state"] != "withheld_error":
        _benchmark_form(benchmark_log)

    with st.expander("What the metrics mean"):
        for k, v in tr["help"].items():
            st.markdown(f"- **{k}:** {v}")


def _benchmark_form(benchmark_log):
    import uuid
    st.caption(benchmark_log.CONTENT_NOTE)
    if st.session_state.pop("bm-saved", None):
        for k in ["bm-provider", "bm-score", "bm-notes"] + [f"bm-dom-{d}" for d in benchmark_log.domain_ids()]:
            st.session_state.pop(k, None)  # a fresh, empty form after a saved record
        st.success("Benchmark result recorded.")
    st.session_state.setdefault("bm-id", f"bm-{uuid.uuid4().hex}")
    with st.form("benchmark-form"):
        provider = st.text_input("Provider (e.g. the practice-exam vendor)", key="bm-provider",
                                 max_chars=benchmark_log.MAX_PROVIDER)
        taken = st.date_input("Date taken", value=_now().date(), max_value=_now().date(), key="bm-date")
        score = st.text_input("Total score (percent, or correct/total such as 70/90)", key="bm-score")
        cols = st.columns(5)
        doms = {d: cols[i % 5].text_input(f"Domain {d} (optional)", key=f"bm-dom-{d}")
                for i, d in enumerate(benchmark_log.domain_ids())}
        notes = st.text_area("Notes (optional, scores context only)", key="bm-notes", max_chars=benchmark_log.MAX_NOTES)
        submitted = st.form_submit_button("Record benchmark result", key="bm-submit")
    if submitted:
        try:
            ws.record_benchmark(provider, taken, score, doms, notes, benchmark_id=st.session_state["bm-id"],
                                now=_now())
        except benchmark_log.BenchmarkError as exc:
            st.error(f"Not recorded: {exc}")
            return
        except ws.HistoryError as exc:
            st.error(str(exc))
            return
        st.session_state.pop("bm-id", None)
        st.session_state["bm-saved"] = True
        st.rerun()


def page_planner():
    """QUEUED #2 item 2: the personalised daily planner. Draws planner.plan_for_web only (advisory; writes nothing)."""
    from datetime import date
    from security_plus_engine import planner
    st.header("Study Planner")
    st.caption("Advisory only: a suggestion built from your saved practice. Nothing on this page records an "
               "attempt, changes mastery or edits a file. Start each block from the page named in it.")
    left, right = st.columns(2)
    minutes = left.number_input("Study time available per day (minutes)", min_value=planner.MIN_MINUTES,
                                max_value=planner.MAX_MINUTES, value=planner.DEFAULT_MINUTES, step=5,
                                key="planner-minutes")
    exam = right.date_input("Exam date", value=planner.DEFAULT_EXAM_DATE, min_value=date(2020, 1, 1),
                            key="planner-exam-date")
    try:
        plan = guarded(planner.plan_for_web, minutes=int(minutes), exam_date=exam, now=_now())
    except planner.PlanInputError as exc:
        st.error(str(exc))
        st.stop()
    st.subheader(f"{plan['days_left']} day(s) to the exam on {plan['exam_date']}")
    st.markdown(f"**Phase:** {plan['phase_text']}. **Today:** about {plan['planned_minutes']} of "
                f"{plan['minutes_per_day']} minutes planned ({plan['unallocated_minutes']} free).")
    for w in plan["warnings"]:
        st.warning(w)
    st.info(plan["note"])
    for b in plan["blocks"]:
        st.subheader(f"{b['order']}. {b['title']} (about {b['minutes']} min)")
        st.caption(f"Where: {b['mode']['web']} page (CLI {b['mode']['cli']}). Why: {b['why']}")
        if b["items"]:
            st.table(b["items"])
        else:
            st.markdown("Nothing needed here today.")
    s = plan["status"]
    st.subheader("Where you stand")
    st.markdown(f"**Concepts started (eligible evidence only):** {s['concepts_started']} of {s['concepts_total']}; "
                f"**weak:** {s['weak_concepts']}; **reviews due:** {s['due_reviews']}; **readiness verdict "
                f"(experimental):** {plan['readiness']['verdict'].replace('_', ' ')}; qualifying fresh mocks "
                f"{plan['readiness']['qualifying_fresh_mocks']}.")
    st.table(s["by_domain"])
    p = plan["pacing"]
    if plan["calendar"]:
        st.subheader("Calendar to the exam")
        st.markdown(f"New material target: **{p['content_target_date']}**; projected completion: "
                    f"**{p['projected_completion_date'] or 'not before the exam'}**; "
                    f"**{'on track' if p['on_track'] else 'not on track'}**"
                    + (f"; about {p['required_minutes_per_day']} min/day needed" if p["required_minutes_per_day"]
                       and not p["on_track"] else "") + ". Mock dates: " + (", ".join(p["mock_dates"]) or "none"))
        st.table(planner.weekly_summary(plan["calendar"]))
        with st.expander("Day-by-day calendar"):
            st.table([{k: v for k, v in d.items() if k != "new_concept_ids"} | {"objectives": ", ".join(d["objectives"])}
                      for d in plan["calendar"]])
    with st.expander("Assumptions behind the estimates"):
        for a in plan["assumptions"]:
            st.markdown(f"- {a}")


def page_objective_mastery():
    from security_plus_engine import coverage_matrix, mastery, mastery_v2
    st.header("Objective mastery")
    st.caption("Two different things, side by side: YOUR evidence (from saved, validated answers) and the "
               "CONTENT available (structural coverage, measured by what questions actually ask). Neither is a "
               "pass prediction.")
    pool = list(ws.questions_by_id().values())
    hist, now = load_history(), _now()
    v1 = guarded(ws.concept_mastery, pool, hist, load_pbq_history(), now)  # CX-2: same exposures as the engine
    v2 = mastery_v2.concept_states(pool, hist, now, load_mock_history(),
                                   exposures=load_exposure_map())  # CDX1-07: shared verdict, ledger exposures
    reach = mastery.reachability(pool)  # AC-02: static bank property, never learner data
    cov = coverage_matrix.build()["concepts"]
    rows = {}
    for cid, c in cov.items():
        o = rows.setdefault(c["objective_id"], {"objective": c["objective_id"], "concepts": 0, "practised": 0,
                                                "demonstrated (v1)": 0, "at risk (v1)": 0,
                                                "cannot be demonstrated yet": 0,
                                                "supported/retained (v2 preview)": 0, "content applied+": 0})
        o["concepts"] += 1
        s1, s2 = v1.get(cid) or {}, v2.get(cid) or {}
        o["practised"] += bool(s1 or s2)
        o["demonstrated (v1)"] += bool(s1.get("stage"))
        o["at risk (v1)"] += any((s1.get(d) or {}).get("level") == "at_risk" for d in mastery.CORE)
        o["cannot be demonstrated yet"] += cid in reach and not reach[cid]["reachable"]
        o["supported/retained (v2 preview)"] += s2.get("state") in {"supported", "retained"}
        o["content applied+"] += c["level"] in {"applied", "deep"}
    st.table(sorted(rows.values(), key=lambda r: [int(x) for x in r["objective"].split(".")]))
    summary = mastery.reachability_summary(reach)
    st.info(f"**'cannot be demonstrated yet'** = {UNREACHABLE_TEXT.split(': ', 1)[1]}. "
            f"{len(summary['unreachable_concepts'])} concept(s) have fewer than the required reviewed questions in "
            "every mastery dimension, so even perfect answers cannot demonstrate them until more reviewed items are "
            "added. That is a gap in the question bank, not a sign that you are weak. Per-dimension details are in "
            "the concept table below.")

    objectives = sorted(rows, key=lambda o: [int(x) for x in o.split(".")])
    chosen = st.selectbox("Concept detail for objective", objectives, key="mastery-objective")
    detail = []
    for cid in sorted(c for c, v in cov.items() if v["objective_id"] == chosen):
        s1, r = v1.get(cid) or {}, reach.get(cid)
        row = {"concept": cid, "stage (v1)": s1.get("stage") or ("-" if s1 else "no evidence yet")}
        for d in mastery.CORE:
            row[d] = dimension_text(s1.get(d), r[d] if r else
                                    {"reachable": False, "reviewed_items": 0,
                                     "needed": mastery.load_policy()["demonstrated_min_distinct_questions"][d]})
        # mastery policy v5: whether the bank can demonstrate every level this concept intends (advanced only where
        # reviewed as applicable); a bank property, not a learner judgement
        row["bank covers intended levels"] = ("yes" if r["complete"] else "no: " + ", ".join(r["incomplete_dimensions"])) \
            if r and "complete" in r else "no reviewed items"
        detail.append(row)
    st.table(detail)
    st.caption(f"Each dimension shows your level (mastery policy v{mastery_policy_version()}). '{UNREACHABLE_TEXT} "
               "(n of m)' means only n reviewed questions exist where m distinct ones are needed; it describes the "
               "bank, not you. '(implied)' = foundational implied by a demonstrated higher dimension. "
               f"'{NOT_APPLICABLE_TEXT}' = a reviewer judged advanced analysis not applicable to the concept, so it is "
               "never counted as missing. Intended levels: foundational, understanding and application for every "
               "concept; advanced only where reviewed as applicable.")
    st.caption(f"v1 is the model the app uses (mastery.py, currently with mastery policy v{mastery_policy_version()} "
               "thresholds: 2 distinct spaced "
               "sure-correct reviewed questions per dimension). v2 is a PREVIEW (decision D-1, not active): strong evidence is only "
               "sure-correct answers (misses still count against a concept), it needs a correct first-exposure answer "
               "and mostly-correct confident first answers, decays after 45 days without a sure-correct answer, and "
               "uses measured question demand instead of labels. "
               "'content applied+' = concepts with at least two distinct application-level questions available.")


# --- Seven learning/testing modes (docs/completion/modes/spec.md); logic lives in test_sessions.py -----------------

MOCK_MODE_NOTE = ("Learning mode: **Full Mock Exam**. Defaults: 90 questions in 90 minutes (CompTIA's published "
                  "maximum and time limit), multiple choice plus 3 supported PBQs, domain quotas from the published "
                  "domain weights (approximate). CompTIA's scoring (item weighting, the 100-900 scaled score) and its "
                  "PBQ count and distribution are not published and are NOT reproduced here.")
MODE_PAGES = {"Objective Test": "objective_test", "Domain Test": "domain_test", "Mixed Practice": "mixed_practice",
              "Custom Quiz": "custom_quiz"}
MODE_CAPTIONS = {
    "objective_test": "Choose any of the 28 objectives and a number of questions. Results: accuracy, weak concepts "
                      "and a full answer review.",
    "domain_test": "Choose a domain; questions are spread at random across its objectives. Results include "
                   "objective- and domain-level breakdowns.",
    "mixed_practice": "All five domains. Balanced spreads questions evenly across domains; exam-weighted follows "
                      "the published SY0-701 domain weights.",
    "custom_quiz": "Choose domains and/or objectives, a count, a difficulty, optional PBQs and when to see feedback.",
}
FEEDBACK_TEXT = {"immediate": "Immediate feedback after each answer", "end": "Review everything at the end"}
SAMPLING_TEXT = {"balanced": "Balanced across domains", "exam_weighted": "Exam-weighted (published domain weights)"}
SESSION_RULES = ("Only independently reviewed, non-retired questions are used; unseen questions come first. Every "
                 "answer is saved once, as in the Adaptive Quiz, and counts toward mastery only under the same rules "
                 "(a repeat, a provisional or a retired item is never evidence).")


def show_hold_note(decision):
    """Adaptive Mastery: an honest spacing-hold message (a safeguard, never a judgement about the learner)."""
    if isinstance(decision, dict) and decision.get("reason") == "spacing_hold":
        when = decision.get("release_at")
        st.warning(f"Held for spacing: {decision.get('held_items', 0)} item(s) wait"
                   + (f" until {str(when)[:16].replace('T', ' ')} UTC" if when else "") + ". This is not a sign of "
                   "weakness: mastery needs two different items answered at least 12 hours apart, so the engine "
                   "keeps them for later instead of spending their first answer now.")


def show_missed_row(row):
    """One line of the mock's "Review missed items" list (a gate-produced review row)."""
    if row.get("withheld"):
        st.markdown(f"- **{row['id']}**: {row['note']}")
    else:
        st.markdown(f"- **{row['id']}** answer {row['correct_answer']}: "
                    f"{row['options'][row['correct_answer'] - 1]} — {row['explanation']}")


def show_review_row(row, number=None):
    """One answer-review entry: the question, your answer, the key and the explanation of EVERY option."""
    prefix = f"{number}. " if number else ""
    if row.get("kind") == "pbq":
        # MODES7-01: session rows carry "score", mock rows "points" (the saved mock score); never a KeyError
        got = row.get("score", row.get("points"))
        st.markdown(f"**{prefix}{row['id']} {row.get('title') or ''}** (PBQ): " +
                    (f"{score_cell(got)}/{score_cell(row.get('max'))}" if row.get("answered") else "not answered"))
        if row.get("result"):
            with st.container():
                show_pbq_result(row["result"])
        elif row.get("note"):
            st.warning(row["note"])
        return
    if row.get("withheld"):  # rounds 2-3: revised or removed: the saved verdict only, never a regrade
        verdict = ("not answered" if not row.get("answered") else
                   f"{'[Correct]' if row['correct'] else '[Wrong]'} as scored when you answered")
        st.markdown(f"**{prefix}{row['id']}** (objective {row.get('objective_id')}, concept {row.get('concept_id')}) "
                    f"— **{verdict}**")
        st.warning(row["note"])
        return
    if "options" not in row:
        st.markdown(f"**{prefix}{row['id']}**: {row.get('note', 'not answered')}")
        return
    verdict = "not answered" if not row.get("chosen") else ("[Correct]" if row["correct"] else "[Wrong]")
    st.markdown(f"**{prefix}{row['id']}** (objective {row['objective_id']}, concept {row['concept_id']}) — "
                f"**{verdict}**" + (f", confidence {ws.CONFIDENCE_LABELS.get(row['confidence'], '-')}"
                                    if row.get("chosen") else ""))
    st.markdown(row["prompt"])
    for n, (option, reason) in enumerate(zip(row["options"], row["option_explanations"]), start=1):
        mark = MARK_CORRECT if n == row["correct_answer"] else MARK_WRONG
        mine = " — **(your answer)**" if n == row.get("chosen") else ""
        st.markdown(f"{mark} **{n}. {option}**{mine}  \n{reason}")
    if not row.get("every_option_explained"):
        st.caption("Some options of this item have no explanation recorded (content gap).")
    st.markdown(f"**Why:** {row['explanation']}")
    if row.get("selection_explanation"):
        st.info(f"**Reading the question (BEST / FIRST / MOST):** {row['selection_explanation']}")


def _session_or_stop(mode):
    try:
        return ts.load_session(mode)
    except ts.SessionError as exc:
        st.error(str(exc))
        st.stop()


def _objective_label(blueprint):
    return lambda o: f"{o} {blueprint[o]['title']}"


def _session_setup(mode):
    """The mode's options; returns build_session keyword arguments once Build is clicked, else None."""
    blueprint = curriculum.load_blueprint()
    order = ts.objective_order()
    kwargs = {"mode": mode, "sampling": "balanced", "include_pbqs": False, "difficulty": None}
    if mode == "objective_test":
        objective = st.selectbox("Objective", order, key=f"{mode}-objective", format_func=_objective_label(blueprint))
        kwargs["scope"] = {"objectives": [objective]}
        default = 10
    elif mode == "domain_test":
        domain = st.selectbox("Domain", list(ws.DOMAINS), key=f"{mode}-domain",
                              format_func=lambda d: f"{d} {ws.DOMAINS[d]['name']} (exam weight {ws.DOMAINS[d]['weight']}%)")
        kwargs["scope"] = {"domains": [domain]}
        default = 20
    elif mode == "mixed_practice":
        kwargs["scope"] = "all"
        kwargs["sampling"] = st.radio("Sampling", list(ts.SAMPLINGS), format_func=SAMPLING_TEXT.get,
                                      key=f"{mode}-sampling", horizontal=True)
        default = 30
    else:
        domains = st.multiselect("Domains", list(ws.DOMAINS), key=f"{mode}-domains",
                                 format_func=lambda d: f"{d} {ws.DOMAINS[d]['name']}")
        objectives = st.multiselect("Objectives", order, key=f"{mode}-objectives",
                                    format_func=_objective_label(blueprint))
        kwargs["scope"] = {"domains": domains, "objectives": objectives}
        difficulty = st.selectbox("Difficulty", ["any"] + ts.difficulties(), key=f"{mode}-difficulty")
        kwargs["difficulty"] = None if difficulty == "any" else difficulty
        kwargs["include_pbqs"] = st.checkbox("Include PBQs (about 1 in 10 items)", key=f"{mode}-pbqs")
        default = 10
    kwargs["count"] = int(st.number_input("Number of questions", min_value=1, max_value=ts.MAX_COUNT, value=default,
                                          key=f"{mode}-count"))
    kwargs["feedback"] = st.radio("Feedback", list(ts.FEEDBACKS), format_func=FEEDBACK_TEXT.get,
                                  key=f"{mode}-feedback", horizontal=True)
    st.caption(SESSION_RULES)
    return kwargs if st.button("Build session", key=f"{mode}-build") else None


def _start(mode, plan, accept=False):
    try:
        ts.start_session(plan, accept_shortfall=accept)
    except ts.SessionError as exc:
        st.error(str(exc))
        return False
    st.session_state.pop(f"{mode}-plan", None)
    st.session_state.pop(f"{mode}-setup", None)
    return True


def page_test_mode(page):
    mode = MODE_PAGES[page]
    st.header(page)
    st.caption(MODE_CAPTIONS[mode])
    state = _session_or_stop(mode)
    if state and state["status"] == "in_progress":
        _session_in_progress(state)
        return
    if state and state["status"] == "completed" and not st.session_state.get(f"{mode}-setup"):
        _session_results(state)
        if st.button(f"Start a new {page}", key=f"{mode}-again"):
            st.session_state[f"{mode}-setup"] = True
            st.rerun()
        return
    plan = st.session_state.get(f"{mode}-plan")
    if plan:
        st.warning(plan["shortfall"]["message"])
        if plan["items"]:
            if st.button(f"Start the shorter session ({len(plan['items'])} questions)", key=f"{mode}-accept"):
                if _start(mode, plan, accept=True):
                    st.rerun()
        if st.button("Change the options", key=f"{mode}-cancel"):
            st.session_state.pop(f"{mode}-plan", None)
            st.rerun()
        return
    kwargs = _session_setup(mode)
    if kwargs is None:
        return
    try:
        plan = guarded(ts.build_session, **kwargs)
    except ts.SessionError as exc:
        st.error(str(exc))
        return
    if plan["shortfall"]:
        st.session_state[f"{mode}-plan"] = plan
        st.rerun()
    if _start(mode, plan):
        st.rerun()


def _session_in_progress(state):
    from security_plus_engine import pbq as pbq_engine
    mode, sid = state["mode"], state["session_id"]
    n, done = len(state["items"]), len(state["responses"])
    fb_key = f"{mode}-shown-{sid}"
    shown = st.session_state.get(fb_key)
    st.progress(done / n, text=f"{done} of {n} answered")
    if state.get("repeat_note"):
        st.caption(state["repeat_note"])
    if state["settings"]["feedback"] == "end":
        st.caption("Feedback comes at the end. Each answer is saved (and locked) when you submit it.")
    if shown:  # immediate feedback for the item just answered: a reference; the gate produces it on every render
        item = state["items"][shown["index"]]
        st.caption(f"Item {shown['index'] + 1} of {n}")
        fb = revealed(gate.session_item_feedback, mode, sid, shown["index"])
        if fb and item["kind"] == "mcq":
            st.markdown(fb["prompt"])
            show_feedback(fb)
        elif fb:
            show_pbq_result(fb)
        if st.button("Next question", key=f"{mode}-next"):
            del st.session_state[fb_key]
            if len(state["responses"]) == n:
                _end_session(ts.finish_session, mode, sid)
            st.rerun()
        return
    nxt = guarded(ts.next_item, state)
    if nxt["held"]:
        st.warning(ts.hold_explanation(nxt["held"]))
    if nxt["withdrawn"]:
        st.caption(f"Skipped (no longer an eligible reviewed item): {', '.join(nxt['withdrawn'])}")
    if nxt["index"] is None:
        st.info("No item can be served now: the remaining ones are held for spacing or were withdrawn. Finish the "
                "session to see your results, or come back after the release time.")
    else:
        index = nxt["index"]
        try:  # MODES1-01: an unanswered showing leaves an exposure trail when the session ends
            state = ts.mark_shown(state, index)
        except ts.SessionError as exc:
            st.error(str(exc))
            st.stop()
        item = state["items"][index]
        st.caption(f"Item {index + 1} of {n}")
        answered = False
        if item["kind"] == "mcq":
            q = ws.questions_by_id()[item["id"]]
            question_header(q)
            submitted = answer_form(q, f"{mode}-{item['attempt_id']}")
            if submitted:
                try:
                    state, _, _ = ts.answer_mcq(state, index, submitted[0], submitted[1])
                    answered = True
                except (ts.SessionError, ws.HistoryError) as exc:
                    st.error(str(exc))
                    return
        else:
            p = ts.load_pbqs()[item["id"]]
            view = pbq_engine.public_view(p, seed=item["attempt_id"])
            st.markdown(f"**PBQ {p['pbq_id']}: {p['title']}**")
            _exhibits(view)
            problems = {}
            responses = _pbq_widgets(view, f"{mode}-pbq-{item['attempt_id']}", problems=problems)
            confidence = st.radio("Confidence (required before grading)", list(ws.CONFIDENCE_LABELS), index=None,
                                  horizontal=True, format_func=ws.CONFIDENCE_LABELS.get,
                                  key=f"{mode}-pbqconf-{item['attempt_id']}")
            if st.button("Submit PBQ", key=f"{mode}-pbqsubmit-{item['attempt_id']}"):
                if problems:
                    st.warning("Some rule lines are invalid (see above). Nothing has been graded or saved.")
                    return
                try:
                    state, _, _ = ts.answer_pbq(state, index, responses, confidence)
                    answered = True
                except (ts.SessionError, ws.HistoryError) as exc:
                    st.warning(str(exc))
                    return
        if answered:
            if state["settings"]["feedback"] == "immediate":
                st.session_state[fb_key] = {"index": index}  # a reference only (round 5)
            elif len(state["responses"]) == n:
                _end_session(ts.finish_session, mode, sid)
            st.rerun()
    cols = st.columns(2)
    if cols[0].button("Finish now and see results", key=f"{mode}-finish"):
        _end_session(ts.finish_session, mode, sid)
        st.rerun()
    if cols[1].button("Abandon session", key=f"{mode}-abandon"):
        _end_session(ts.abandon_session, mode, sid)
        st.rerun()


def _end_session(fn, mode, sid):
    try:
        fn(mode, sid)
    except (ts.SessionError, ws.HistoryError, OSError) as exc:  # MODES2-01: the exposure rows stay pending
        st.error(f"{exc} The session was ended, but its exposure record is still pending; it is retried "
                 "automatically and the results stay hidden until it is written.")
        st.stop()


def _session_results(state):
    try:  # MODES2-01: pending exposure rows are written before any answer is revealed
        ts.flush_all_pending()
        r = gate.session_review(state)  # round 5: computed, then every reveal recorded, then returned
    except (ts.SessionError, ws.HistoryError, OSError) as exc:
        st.error(f"Results are withheld: {exc}")
        st.stop()
    o = r["overall"]
    st.subheader(f"Result: {pct(o['accuracy'])} correct ({o['correct']}/{o['answered']} multiple-choice answered, "
                 f"{r['planned']} planned)")
    if r["pbq"]["items"]:
        st.markdown(f"**PBQs:** {r['pbq']['answered']} of {r['pbq']['items']} answered, "
                    f"{score_cell(r['pbq']['points'])}/{score_cell(r['pbq']['max'])} points "
                    f"({percent_cell(r['pbq']['percent'])}).")
    st.caption(r["note"])
    table = lambda rows, label: [{label: k, "answered": v["answered"], "correct": v["correct"],  # noqa: E731
                                  "accuracy": percent_cell(v["accuracy"])} for k, v in rows.items()]
    st.markdown("**By domain**")
    st.table(table(r["by_domain"], "domain"))
    st.markdown("**By objective**")
    st.table(table(r["by_objective"], "objective"))
    with st.expander("By concept"):
        st.table([{"concept": k, "name": v["name"], "answered": v["answered"], "correct": v["correct"],
                   "accuracy": percent_cell(v["accuracy"])} for k, v in r["by_concept"].items()])
    st.markdown("**Weak concepts:** " + (", ".join(
        f"{w['concept_id']} {w['name']} ({w['correct']}/{w['answered']}"
        + (", sure but wrong" if w["sure_but_wrong"] else "") + ")" for w in r["weak_concepts"]) or "none"))
    with st.expander("Answer review (every option explained)", expanded=True):
        for n, row in enumerate(r["review"], 1):
            show_review_row(row, n)


def page_sequential():
    st.header("Sequential Learning")
    st.caption("Objectives in official order, 1.1 to 5.6. For each one: the lesson, then questions from "
               "foundational to understanding, application and advanced (reviewed evidence levels). After a wrong "
               "answer you see why every option is right or wrong, then an easier item on the same concept. Level "
               f"progress needs {ts.LEVEL_TARGET} correct, non-guess answers per level; it is your place in the "
               "path, not mastery evidence (see Objective Mastery).")
    try:
        doc = ts.load_sequential()
    except ts.SessionError as exc:
        st.error(str(exc))
        st.stop()
    try:  # MODES2-01: retry exposure rows a failed ledger write left pending (writes only when some are pending)
        ts.flush_all_pending()
    except (ts.SessionError, ws.HistoryError, OSError) as exc:
        st.warning(f"An exposure record is still pending and will be retried ({exc}).")
    blueprint = curriculum.load_blueprint()
    order = ts.objective_order()
    current = doc["current"]
    with st.expander("Progress through all 28 objectives"):
        st.dataframe(ts.sequential_overview(doc), hide_index=True)
    pick = st.selectbox("Objective (revisit or skip ahead)", order, index=order.index(current), key="seq-objective",
                        format_func=_objective_label(blueprint))
    if pick != current and st.button(f"Go to {pick}", key="seq-goto"):
        ts.sequential_goto(pick)
        st.session_state.pop("seq-feedback", None)
        st.rerun()
    row = ts.objective_state(doc, current)
    st.subheader(f"{current} {blueprint[current]['title']}")
    st.caption("Complete" if row["complete"] else
               f"Level: {row['level']} ({row['correct_at_level']} of {ts.LEVEL_TARGET} correct)")
    fb = st.session_state.get("seq-feedback")
    if fb and fb["objective"] == current:  # a reference; the gate produces the feedback on every render (round 5)
        payload = revealed(gate.question_feedback, fb["question_id"], fb["chosen"], where="sequential",
                           sitting=f"sequential:{current}", ref=fb["attempt_id"], shown_fingerprint=fb["fingerprint"],
                           reveal_kind="immediate")
        if payload:
            st.markdown(payload["prompt"])
            show_feedback(payload)
        st.info(fb["note"])
        if st.button("Continue", key="seq-continue"):
            del st.session_state["seq-feedback"]
            st.rerun()
        return
    if st.session_state.get("seq-dropped"):
        st.warning(st.session_state.pop("seq-dropped"))
    try:
        step = guarded(ts.sequential_next, current)
    except ts.SessionError as exc:  # MODES1-04: damaged saved state: say so, change nothing
        st.error(str(exc))
        st.stop()
    if step["kind"] == "dropped":  # MODES1-03: never show a saved item that is withdrawn, revised or now held
        try:
            ts.sequential_drop(current, step["attempt_id"], step["reason"])
        except (ts.SessionError, ws.HistoryError, OSError) as exc:  # MODES2-01: the row stays pending
            st.error(f"{step['explanation']} ({exc}; its exposure record is pending and retried automatically)")
            st.stop()
        st.session_state["seq-dropped"] = step["explanation"]
        st.rerun()
    if step["kind"] == "lesson":
        try:
            render_lesson(ws.load_lesson(current))
        except (ValueError, OSError) as exc:
            st.error(str(exc))
        if st.button("I have read the lesson: start the questions", key="seq-lesson-done"):
            ts.sequential_mark_lesson(current)
            st.rerun()
        return
    if step["kind"] == "question":
        try:
            served = step if step.get("attempt_id") else ts.sequential_serve(current, step)
        except ts.SessionError as exc:
            st.error(str(exc))
            st.stop()
        q = ws.questions_by_id()[served["question_id"]]
        if served["role"] == "remediation":
            st.warning(f"Remediation: an easier ({served['level']}) item on the same concept "
                       f"({served['concept_id']}) before the level continues.")
        else:
            st.caption(f"{served['level'].capitalize()} level question")
        for note in (step.get("note"), step.get("hold_note")):
            if note:
                st.caption(note)
        question_header(q)
        submitted = answer_form(q, f"seq-{served['attempt_id']}")
        if submitted:
            try:
                _, note, _ = ts.sequential_answer(current, served["attempt_id"], submitted[0], submitted[1])
            except (ts.SessionError, ws.HistoryError) as exc:
                st.error(str(exc))
                return
            st.session_state["seq-feedback"] = {"objective": current, "question_id": q.question_id,  # reference
                                                "chosen": submitted[0], "attempt_id": served["attempt_id"],
                                                "fingerprint": served.get("content_fingerprint"), "note": note}
            st.rerun()
        return
    if step["kind"] in {"hold", "exhausted"}:
        (st.warning if step["kind"] == "hold" else st.info)(step["explanation"])
        if step.get("note"):
            st.caption(step["note"])
        if st.button("Move on to the next level", key="seq-skip-level"):
            ts.sequential_skip_level(current)
            st.rerun()
        return
    st.success(f"Objective {current} complete: all four levels done.")
    later = order[order.index(current) + 1:]
    if later and st.button(f"Continue to {later[0]}", key="seq-next-objective"):
        ts.sequential_goto(later[0])
        st.rerun()
    if st.button("Restart this objective's level progression", key="seq-restart"):
        try:
            ts.sequential_restart(current)
        except (ts.SessionError, ws.HistoryError, OSError) as exc:
            st.error(f"{exc} (the exposure record is pending and retried automatically)")
            st.stop()
        st.rerun()


def run():
    st.set_page_config(page_title="Security+ SY0-701 Study Engine", layout="wide")
    if hasattr(st, "html"):  # a style-only st.html block takes no layout space
        st.html(FOCUS_CSS)
    else:
        st.markdown(FOCUS_CSS, unsafe_allow_html=True)
    st.sidebar.title("Security+ SY0-701")
    release = sr.enabled()  # Study Release: grouping and labels only (docs/completion/study-release.md)
    if release:
        order = sr.sidebar_order(PAGES)
        page = st.sidebar.radio("Go to", order, index=order.index(sr.LANDING_PAGE), key="page", format_func=sr.sidebar_label)
        st.sidebar.caption(sr.SIDEBAR_NOTE)
    else:
        page = st.sidebar.radio("Go to", PAGES, key="page")
    st.sidebar.caption(f"Study history file: {ws.history_path().resolve()}")
    st.sidebar.caption("Learning modes: " + "; ".join(LEARNING_MODES) + ".")
    st.sidebar.caption("Every answer is saved as soon as you submit it. Web and CLI saves share one lock, so "
                       "using both at once does not lose answers.")
    pages = {"Dashboard": page_dashboard, "Study": page_study, "Adaptive Quiz": lambda: page_session("quiz"),
     "Spaced Review": lambda: page_session("review"), "Progress Analytics": page_analytics,
     "Adaptive Session": page_adaptive, "PBQ Practice": page_pbq, "Mock Exam": page_mock, "Readiness": page_readiness,
     "Today": page_today, "Objective Mastery": page_objective_mastery, "Sequential Learning": page_sequential,
     "Readiness Tracker": page_tracker, "Study Planner": page_planner,
     **{name: (lambda name=name: page_test_mode(name)) for name in MODE_PAGES}}
    if release and sr.is_experimental(page):
        st.warning(sr.PAGE_BANNER)
    try:
        pages[page]()
    except history.HistoryFormatError as exc:  # round 12a (spec 11.4): a malformed file is shown, never a crash
        st.error(f"A learner data file cannot be used as it is ({exc}). Nothing was changed; evidence is withheld "
                 "until the file is repaired.")


# `streamlit run` and AppTest execute this file as __main__. Importing it (tests use its helpers) must not draw the
# app: a bare-mode run outside Streamlit leaves the last form attached to Streamlit's global main container, which
# broke later AppTests in the same process once the first page (Study) had forms; it also read the default data dir.
if __name__ == "__main__":
    run()

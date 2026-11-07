"""Streamlit web interface for the Security+ SY0-701 study engine.

Launch from the repository root (study history is data/user/study_history.json there):
    .venv-web/bin/streamlit run src/security_plus_engine/web_app.py

All learning logic comes from the engine through web_service; this file only draws pages.
"""
import streamlit as st

from security_plus_engine import curriculum, web_service as ws

PAGES = ("Dashboard", "Study", "Adaptive Quiz", "Spaced Review", "Progress Analytics")
STATUS_TEXT = {
    "weak": "Weak", "learning": "Learning", "supported": "Supported",
    "not_started": "Not started", "no_questions": "No questions yet",
}
EVIDENCE_NOTE = ("**Demonstrated evidence** comes only from your saved answers (policy v1 heuristic: "
                 "'supported' = sure and correct on two different questions at least a day apart). "
                 "It is not an exam-readiness estimate. **Content coverage** is what the engine can teach and test; "
                 "objectives without questions cannot show any evidence here.")


def load_history():
    try:
        return ws.read_history()
    except ws.HistoryError as exc:
        st.error(str(exc))
        st.stop()


def pct(value):
    return "-" if value is None else f"{value:.0f}%"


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
                          format_func=lambda i: f"{i}. {question.options[i - 1]}", key=f"answer-{key}")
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


def show_feedback(result):
    if result["correct"]:
        st.success("Correct!")
    else:
        best = result["options"][result["correct_answer"] - 1]
        st.error(f"Not quite. The best answer is {result['correct_answer']}. {best}")
    st.markdown(f"**Why:** {result['explanation']}")
    st.markdown("**Every option:**")
    for number, (option, reason) in enumerate(zip(result["options"], result["option_explanations"]), start=1):
        mark = "✅" if number == result["correct_answer"] else "❌"
        mine = " *(your answer)*" if number == result["chosen"] else ""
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
    report = ws.dashboard(load_history())
    objectives = report["objectives"]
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
    st.write(module["overview"])
    for diagram in module["diagrams"]:
        st.markdown(f"**Diagram: {diagram['title']}**")
        st.code(diagram["text"], language=None)
        st.caption(diagram["text_alternative"])
    sources = {s["id"]: s for s in module["sources"]}
    for number, c in enumerate(module["concepts"], start=1):
        with st.expander(f"{number}. {c['name']} ({c['concept_id']})"):
            st.markdown(f"**Definition:** {c['definition']}")
            st.write(c["explanation"])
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
    lesson_tab, checks_tab = st.tabs(["Lesson", "Knowledge checks"])
    with lesson_tab:
        render_lesson(module)
    with checks_tab:
        st.info("Knowledge-check practice here is **not saved** and does not count toward quiz evidence or the "
                "CLI's guided --study progress. Saved, scored practice is in Adaptive Quiz and Spaced Review.")
        for section, questions in ws.knowledge_checks(module):
            with st.expander(f"{section['title']} ({len(questions)} checks)"):
                for question in questions:
                    key = f"kc-{question.question_id}"
                    st.markdown("---")
                    question_header(question)
                    if key in st.session_state:
                        st.markdown(question.prompt)
                        show_feedback(st.session_state[key])
                        if st.button("Try again", key=f"retry-{key}"):
                            del st.session_state[key]
                            st.rerun()
                        continue
                    submitted = answer_form(question, key)
                    if submitted:
                        st.session_state[key] = ws.feedback(question, submitted[0])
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
            queue = (ws.review_queue if review else ws.adaptive_queue)(hist, chosen, int(limit))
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

    question = by_id[queue[index]]
    st.progress(index / len(queue), text=f"Question {index + 1} of {len(queue)}")
    question_header(question)
    if session["result"] is None:
        submitted = answer_form(question, f"{mode}-{session['attempt_id']}")
        if submitted:
            try:
                record, created = ws.record_attempt(question, submitted[0], submitted[1], session["attempt_id"])
            except ws.HistoryError as exc:
                st.error(str(exc))
                return
            result = ws.feedback(question, record["answer"])
            evidence = ws.concept_evidence(question.concept_id, load_history())
            result["evidence"] = None if evidence is None else (evidence["status"], evidence["due"])
            result["duplicate"] = not created
            session["result"] = result
            session["correct"] += result["correct"] and created
            st.rerun()
        if st.button("End session", key=f"{mode}-end"):
            del st.session_state[state_key]
            st.rerun()
        return

    result = session["result"]
    st.markdown(question.prompt)
    show_feedback(result)
    if result["evidence"]:
        status, due = result["evidence"]
        st.caption(f"Saved. Concept evidence: {status}; next review {due:%Y-%m-%d %H:%M} UTC.")
    if st.button("Next question", key=f"{mode}-next"):
        session.update(index=index + 1, attempt_id=ws.new_attempt_id(), result=None)
        st.rerun()


# --- Progress Analytics ----------------------------------------------------------------------

def page_analytics():
    st.header("Progress Analytics")
    hist = load_history()
    report = ws.dashboard(hist)
    st.markdown(EVIDENCE_NOTE)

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
        summary = ws.coverage_summary(hist)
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


def run():
    st.set_page_config(page_title="Security+ SY0-701 Study Engine", layout="wide")
    st.sidebar.title("Security+ SY0-701")
    page = st.sidebar.radio("Go to", PAGES, key="page")
    st.sidebar.caption(f"Study history file: {ws.history_path().resolve()}")
    st.sidebar.caption("Answers in Adaptive Quiz and Spaced Review are saved after each question. "
                       "Avoid running a CLI quiz at the same time.")
    {"Dashboard": page_dashboard, "Study": page_study, "Adaptive Quiz": lambda: page_session("quiz"),
     "Spaced Review": lambda: page_session("review"), "Progress Analytics": page_analytics}[page]()


run()

"""Terminal front-ends for interactive PBQs, mock exams, readiness and acronym coverage.

Input/output functions and history paths are injectable so everything is testable without
touching the learner's real files. Saving appends atomically to separate history files.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from security_plus_engine import mock_exam, pbq, readiness
from security_plus_engine.history import load_history

CONFIDENCE = {"s": "sure", "u": "unsure", "g": "guess"}


def _numbers(text, count=None):
    try:
        values = [int(x) for x in text.replace(",", " ").split()]
    except ValueError:
        return None
    return values if count is None or len(values) == count else None


def render_exhibits(view, out):
    out(f"\n=== {view['pbq_id']}: {view['title']} ({view['difficulty']}, ~{view.get('estimated_minutes', '?')} min) ===")
    out(view["scenario"])
    for c in view.get("constraints", []):
        out(f"  - {c}")
    for exhibit in view.get("exhibits", []):
        out(f"\n[{exhibit['title']}]")
        if exhibit["type"] == "table":
            rows = [exhibit["columns"]] + exhibit["rows"]
            widths = [max(len(str(r[i])) for r in rows) for i in range(len(exhibit["columns"]))]
            for row in rows:
                out("  " + " | ".join(str(v).ljust(w) for v, w in zip(row, widths)))
        elif exhibit["type"] == "log":
            for line in exhibit["lines"]:
                out(f"  {line['id']}  {line['text']}")
        else:
            out(exhibit.get("text", ""))


def collect_task(task, ask, out):
    """Prompt for one task's response using only the public view."""
    out(f"\n-- {task['task_id']} ({task['points']} pts, {task['kind']}): {task['prompt']}")
    kind = task["kind"]
    if kind == "match":
        for n, c in enumerate(task["choices"], 1):
            out(f"   {n}. {c['label']}")
        response = {}
        for item in task["items"]:
            picked = _numbers(ask(f"  {item['label']}\n   choice number: "), 1)
            if picked and 1 <= picked[0] <= len(task["choices"]):
                response[item["id"]] = task["choices"][picked[0] - 1]["id"]
        return response
    if kind == "multi_select":
        for n, c in enumerate(task["choices"], 1):
            out(f"   {n}. {c['label']}")
        hint = f" (select {task['select_count']})" if task.get("select_count") else " (select all that apply)"
        picked = _numbers(ask(f"  numbers separated by spaces{hint}: ")) or []
        return [task["choices"][n - 1]["id"] for n in picked if 1 <= n <= len(task["choices"])]
    if kind == "order":
        if task.get("prerequisite_rule"):  # FL-11a: disclosed before the answer, like a rule table's critical_rule
            out(f"  Note: {task['prerequisite_rule']}")
        for n, c in enumerate(task["items"], 1):
            out(f"   {n}. {c['label']}")
        picked = _numbers(ask("  numbers in the correct order: ")) or []
        return [task["items"][n - 1]["id"] for n in picked if 1 <= n <= len(task["items"])]
    if kind == "numeric":
        return {f["id"]: ask(f"  {f['label']} ({f.get('unit', '')}): ") for f in task["fields"]}
    # rule_table
    fields = ["action"] + task["match_fields"]
    if task.get("critical_rule"):
        out(f"  Note: {task['critical_rule']}")
    for column in fields:
        out(f"   {column}: {', '.join(task['columns'][column])}")
    out(f"  Enter up to {task['max_rules']} rules, one per line as: {' '.join(fields)}. "
        f"Blank line to finish. Unmatched traffic: {task['default_action']}.")
    rules = []
    while len(rules) < task["max_rules"]:
        line = ask(f"  rule {len(rules) + 1}: ").strip()
        if not line:
            break
        parts = line.split()
        if len(parts) != len(fields):
            out(f"   expected {len(fields)} values; rule ignored")
            continue
        rules.append(dict(zip(fields, parts)))
    return rules


def ask_confidence(ask):
    while True:
        answer = ask("Confidence before seeing the result - (s)ure, (u)nsure, (g)uess: ").strip().lower()[:1]
        if answer in CONFIDENCE:
            return CONFIDENCE[answer]


def print_feedback(result, out):
    out(f"\nScore: {result['score']}/{result['max']} ({round(100 * result['fraction'])}%)  "
        f"[{result['scoring_note']}]")
    for tid, task in result["tasks"].items():
        out(f"\n{tid}: {task['status']} ({task['score']}/{task['max']})")
        for row in task["feedback"]:
            if "problem" in row:
                out(f"  ! {row['problem']}")
            elif "flow" in row:
                mark = "ok " if row["correct"] else "XX "
                flow = " -> ".join(row["flow"].values())
                out(f"  {mark}{flow}: got {row['result']} (rule {row['matched_rule'] or 'default'}), "
                    f"expected {row['expected']}. {row['explanation']}")
            elif "solution" in row:
                out("  correct order: " + " -> ".join(row.get("solution_labels") or row["solution"]))
                out("  yours:         " + (" -> ".join(row.get("given_labels") or row["given"]) or "-"))
                out(f"  {row['explanation']}")
            else:
                ok = row.get("correct", row.get("selected") == row.get("should_select"))
                out(f"  {'ok ' if ok else 'XX '}{row['item']}: {row['explanation']}")
    out(f"\nDebrief: {result['debrief']}")


def run_pbq(pbq_id=None, ask=input, out=print, history_path=pbq.PBQ_HISTORY_PATH, save=True, seed=None,
            study_history_path=None):
    items = {p["pbq_id"]: p for p in pbq.load_pbqs()}
    if pbq_id in (None, "LIST"):
        for p in items.values():
            out(f"{p['pbq_id']}  {p['title']}  [objectives {', '.join(p['objective_ids'])}; {p['difficulty']}; "
                f"{', '.join(sorted({t['kind'] for t in p['tasks']}))}]")
        out("Run one with --pbq PBQ-0001.")
        return 0
    if pbq_id not in items:
        out(f"Unknown PBQ {pbq_id}. Use --pbq LIST.")
        return 1
    item = items[pbq_id]
    from security_plus_engine.history import HISTORY_PATH
    from security_plus_engine.main import QUESTIONS
    # Read (and so validate) both histories BEFORE the learner starts: a broken file stops here, not after grading.
    study_history, pbq_history = load_history(study_history_path or HISTORY_PATH), load_history(history_path)
    import uuid as _uuid
    view = pbq.public_view(item, seed=seed if seed is not None else _uuid.uuid4().hex)  # fresh layout per attempt
    render_exhibits(view, out)
    responses = {t["task_id"]: collect_task(t, ask, out) for t in view["tasks"]}
    if pbq.is_blank_response(responses):
        out("Nothing was entered. A blank PBQ is not graded or saved.")
        return 1
    confidence = ask_confidence(ask)
    result = pbq.grade(item, responses)
    from security_plus_engine import adaptive_session, web_service as ws
    if save:  # saved BEFORE feedback: a failed save never reveals the solution without recording the first attempt
        from security_plus_engine import evidence, test_sessions as ts
        fp = evidence.pbq_fingerprint(item)
        # round 12a (K5 / W15): the version shown and the learner's input, as the web PBQ Practice page stores them
        rec, _ = ws.record_pbq_attempt(item, result, confidence, ws.new_attempt_id(), path=history_path,
                                       interface="cli", content_fingerprint=fp, responses=responses)
        # the solutions are printed next: that reveal is an exposure naming the attempt (as reveal_gate.pbq_feedback)
        ts.reveal_exposure("cli_pbq_practice", rec["attempt_id"], [(rec["attempt_id"], item["pbq_id"], "pbq",
                                                                    rec["attempt_id"], fp)], ts.minute_bucket(),
                           ledger_path=evidence.ledger_path_near(history_path), reveal_kind="immediate")
    print_feedback(result, out)
    if save:
        out(f"\nAttempt saved to {history_path} (separate from MCQ history).")
    out("\nNext: " + adaptive_session.after_pbq(item, result, QUESTIONS, study_history, pbq_history).explanation)
    return 0


def run_mock(questions, ask=input, out=print, now=mock_exam.now_utc, study_history_path=None,
             pbq_history_path=pbq.PBQ_HISTORY_PATH, mock_history_path=mock_exam.MOCK_HISTORY_PATH,
             seed=None, total_items=None, pbq_count=None, save=True, progress_path=None):
    """CLI mock exam. With save=True the sitting is persisted after every command to its own in-progress file
    (separate from the web one), so an interrupted mock can be resumed (audit G4 D7)."""
    from security_plus_engine.history import HISTORY_PATH
    from security_plus_engine import web_service as ws
    from security_plus_engine.learning import utc_time
    progress_path = Path(progress_path or Path(mock_history_path).with_name("mock_cli_in_progress.json"))
    profile = mock_exam.load_profile()
    pbqs = pbq.load_pbqs()
    by_id, pbq_by_id = {q.question_id: q for q in questions}, {p["pbq_id"]: p for p in pbqs}
    seed = int(now().timestamp()) if seed is None else seed
    # Only validated questions: a mock result is readiness evidence, so unreviewed items must not be in the form.
    validated = [q for q in questions if (getattr(q, "content_review", None) or {}).get("status")
                 in {"independent_agent_reviewed", "human_verified"}]
    ledger_path = Path(mock_history_path).with_name("exposure_ledger.json")  # CX-7: same data dir
    form = mock_exam.assemble_form(validated, pbqs, load_history(study_history_path or HISTORY_PATH),
                                   load_history(pbq_history_path), profile, seed, total_items, pbq_count,
                                   mock_history=load_history(mock_history_path),
                                   exposure_ledger=load_history(ledger_path))
    session = mock_exam.MockExamSession(form, now())
    if save and progress_path.exists():
        try:
            saved = ws.load_mock_progress(progress_path, set(by_id), set(pbq_by_id))
        except ws.HistoryError as exc:
            out(str(exc))
            saved = None
        if saved:
            out(f"An unfinished mock exam started {saved['started_at']} was found ({len(saved['responses'])} answered).")
            choice = ""
            while choice not in {"y", "n"}:  # a blank or mistyped answer never abandons the saved exam
                choice = ask("Resume it? (y = resume, n = keep it aside and start a new one): ").strip().lower()[:1]
            if choice == "y":
                form = saved["form"]
                seed = form["seed"]
                session = mock_exam.MockExamSession(form, utc_time(saved["started_at"]),
                                                    {int(k): v for k, v in saved["responses"].items()},
                                                    {int(k): v for k, v in saved["confidence"].items()},
                                                    set(saved["flagged"]), saved["position"])
            else:
                kept = progress_path.with_name(f"{progress_path.name}.abandoned-{now().strftime('%Y%m%dT%H%M%S%f')}")
                from security_plus_engine import evidence, history as _history
                # CX-7: the kept-aside exam's shown/answered items stay exposed (no credit), before the archive
                evidence.record_exposures(evidence.mock_state_exposures(saved, now().isoformat(), "mock_exam_archived"),
                                          ledger_path)
                with _history.locked(progress_path):  # same shared lock as every other progress writer (R6)
                    progress_path.rename(kept)  # never deleted: kept aside in case it is wanted later
                out(f"The unfinished exam was kept unchanged as {kept}.")

    def persist():
        if save:  # save_mock_progress also records the shown item in the exposure ledger (CX-7)
            ws.save_mock_progress({"form": session.form, "started_at": session.started_at.isoformat(),
                                   "responses": {str(k): v for k, v in session.responses.items()},
                                   "confidence": {str(k): v for k, v in session.confidence.items()},
                                   "flagged": sorted(session.flagged), "position": session.position},
                                  progress_path)
    persist()
    n = len(form["items"])
    out(f"Mock exam: {n} items, {form['duration_minutes']} minutes. No feedback until you submit.")
    out("Commands: a = answer, n/p = next/previous, g N = go to item N, f = flag, r = review status, s = submit.")
    while session.submitted_at is None:
        if session.expired(now()):
            out("Time is up. Submitting.")
            break
        item = session.current()
        left = session.remaining(now())
        out(f"\n[{session.position + 1}/{n}] {'(flagged) ' if session.position in session.flagged else ''}"
            f"{'(answered) ' if session.position in session.responses else ''}time left {str(left).split('.')[0]}")
        if item["kind"] == "mcq":
            q = by_id[item["id"]]
            out(q.prompt)
            for k, option in enumerate(q.options, 1):
                out(f"  {k}. {option}")
        else:
            render_exhibits(pbq.public_view(pbq_by_id[item["id"]], seed=seed), out)
        command = ask("> ").strip().lower()
        try:
            if command == "a":
                if item["kind"] == "mcq":
                    choice = _numbers(ask("answer 1-4: "), 1)
                    if not choice or not 1 <= choice[0] <= 4:
                        out("Enter a number from 1 to 4.")
                        continue
                    response = choice[0]
                else:
                    view = pbq.public_view(pbq_by_id[item["id"]], seed=seed)
                    response = {t["task_id"]: collect_task(t, ask, out) for t in view["tasks"]}
                    if pbq.is_blank_response(response):
                        out("Nothing entered; your earlier saved answer is kept." if session.position in session.responses
                            else "Nothing entered; the item stays unanswered.")
                        continue
                session.answer(response, now(), ask_confidence(ask))
                session.next()
            elif command == "n":
                session.next()
            elif command == "p":
                session.previous()
            elif command.startswith("g"):
                target = _numbers(command[1:], 1)
                session.go(target[0] - 1) if target else out("Use: g 12")
            elif command == "f":
                session.toggle_flag()
            elif command == "r":
                out(f"Unanswered: {[i + 1 for i in session.unanswered()] or 'none'}; "
                    f"flagged: {sorted(i + 1 for i in session.flagged) or 'none'}")
            elif command == "s":
                missing = len(session.unanswered())
                if missing and ask(f"{missing} unanswered. Submit anyway? (y/n): ").strip().lower() != "y":
                    continue
                break
        except (IndexError, TimeoutError) as exc:
            out(str(exc))
        persist()
    session.submit(now())
    result = mock_exam.score_session(session, by_id, pbq_by_id, profile)
    if save:  # round 12a (K5): the report below prints the missed items' keys; record that review as a reveal first
        from security_plus_engine import test_sessions as ts
        ts.record_mock_reveal(mock_exam.mock_record(result), ledger_path=ledger_path)
    print_mock_report(result, by_id, out)
    if save:  # locked, idempotent appends shared with the web UI
        from security_plus_engine import web_service as ws
        record = mock_exam.mock_record(result)
        ws.append_mock_record(record, mock_history_path)  # the result first: a PBQ-history failure cannot lose it
        for row in result["items"]:
            if row["kind"] == "pbq" and row["answered"] and row.get("confidence") in ws.CONFIDENCE_LABELS \
                    and row.get("result") is not None and not row.get("version_changed_since_shown"):  # MODES7-02
                saved_input = session.responses.get(row.get("index"))
                ws.record_pbq_attempt(pbq_by_id[row["id"]], row["result"], row["confidence"],
                                      f"mock-{record['started_at']}-{row['id']}", mode="mock_exam",
                                      path=pbq_history_path, interface="cli", shown_at=record["started_at"],
                                      content_fingerprint=row.get("content_fingerprint"),
                                      responses=saved_input if isinstance(saved_input, dict) else None)  # round 12a
        from security_plus_engine import history as _history
        with _history.locked(progress_path):  # same shared lock as the web finish_mock
            progress_path.unlink(missing_ok=True)
        out(f"\nResult saved to {mock_history_path}. Mock answers are not added to spaced-review history.")
    return 0


def print_mock_report(result, by_id, out):
    def line(label, part):
        out(f"  {label:<22} {part['points']}/{part['max']} = {part['percent']}% ({part['items']} items)")
    out(f"\n=== Mock exam result ({result['minutes_used']} of {result['duration_minutes']} minutes) ===")
    line("Overall", result["overall"])
    line("Multiple choice", result["mcq"])
    line("PBQ", result["pbq"])
    line("Unseen items", result["unseen"])
    line("Repeated items", result["repeated"])
    for domain, part in result["by_domain"].items():
        line(f"Domain {domain}", part)
    out(f"  Unanswered: {result['unanswered']}. Confidence: " +
        ", ".join(f"{k} {v['accuracy']}% of {v['answered']}" for k, v in result["confidence_calibration"].items()))
    out(f"  {result['scoring_note']}")
    out("\nReview of missed multiple-choice items:")
    for row in result["items"]:
        if row["kind"] == "mcq" and not row["correct"]:
            q = by_id[row["id"]]
            out(f"  {q.question_id} ({q.objective_id}): answer {q.correct_answer}. {q.options[q.correct_answer - 1]} - "
                f"{q.explanation}")
        elif row["kind"] == "pbq" and not row["correct"]:
            out(f"  {row['id']}: {row['points']}/{row['max']} - run --pbq {row['id']} to practise with full feedback.")


def show_readiness(questions, out=print, study_history_path=None, pbq_history_path=pbq.PBQ_HISTORY_PATH,
                   mock_history_path=mock_exam.MOCK_HISTORY_PATH, now=None):
    from security_plus_engine.acronym_coverage import build_report
    from security_plus_engine.history import HISTORY_PATH
    profile = mock_exam.load_profile()
    report = readiness.readiness(questions, load_history(study_history_path or HISTORY_PATH),
                                 load_history(pbq_history_path), load_history(mock_history_path),
                                 profile["published_facts"]["domain_weights"], now or datetime.now(timezone.utc),
                                 build_report()["entries"],
                                 exposure_ledger=load_history(Path(mock_history_path).with_name("exposure_ledger.json")))
    mcq = report["mcq"]
    out(f"Readiness evidence (EXPERIMENTAL): {report['verdict']}")
    out(f"  {report['scope']}")  # RM-07: bank performance only; protocol criteria 5 and 6 are not measured
    out("  Not measured here (do these yourself): " + "; ".join(report["not_measured"]))
    out(f"  Qualifying fresh mocks: {report['counts']['qualifying_fresh_mocks']}; mock domains covered: "
        f"{', '.join(report['counts']['mock_domains_covered']) or 'none'}; guess-heavy mocks flagged: "
        f"{report['counts']['guess_heavy_mocks']}")
    out(f"  ({report['note']})")
    for gate in report["gates"]:
        out(f"  [{'met' if gate['met'] else '   '}] {gate['gate']}: {gate['detail']}")
    for key in ("unseen", "repeated", "retained", "recent", "recognition", "application"):
        if key in mcq:
            out(f"  {key:<12} {mcq[key]['correct']}/{mcq[key]['total']} ({mcq[key]['accuracy']}%)")
    out(f"  Correct but marked guess/unsure (not counted as demonstrated): {mcq['correct_but_not_sure']}")
    for domain, part in mcq["by_domain"].items():
        out(f"  Domain {domain} first attempts: {part['correct']}/{part['total']} ({part['accuracy']}%)")
    def pct(v):
        return "n/a" if v is None else f"{v}%"
    for tier, part in mcq.get("by_difficulty", {}).items():
        out(f"  {tier:<6} first attempts (confident): {part['correct']}/{part['total']} ({part['accuracy']}%)")
    out(f"  PBQs: {report['pbq']['distinct_pbqs']} attempted, first-attempt mean {pct(report['pbq']['first_attempt_mean'])}"
        f" (gate uses only 'sure' first attempts: {pct(report['pbq']['confident_mean'])})")
    out(f"  Mock exams: {report['mock_exams']['count']} on {report['mock_exams']['days']} day(s)")
    out(f"  Weak objectives: {', '.join(report['weak_objectives']) or 'none detected'}; "
        f"untested: {', '.join(report['untested_objectives']) or 'none'}")
    if mcq["misconception_candidates"]:
        out("  Repeated error patterns to review (a specific misconception is not inferred):")
        for c in mcq["misconception_candidates"][:10]:
            out(f"    - {c['type']}: {c.get('question_id', c['concept_id'])} x{c['times']}")
    out(f"  Acronym evidence: {report['acronyms']['by_status']}")
    return 0


def show_acronym(term, out=print):
    from security_plus_engine.acronym_coverage import build_report
    rows = [e for e in build_report()["entries"] if term in (None, "ALL") or e["term"].lower() == term.lower()]
    if not rows:
        out(f"{term} is not in the official SY0-701 acronym list.")
        return 1
    if term in (None, "ALL"):
        counts = {}
        for e in rows:
            counts[e["status"]] = counts.get(e["status"], 0) + 1
        out(f"{len(rows)} official acronyms. Coverage gate: {counts}. See docs/acronym-coverage.md; "
            "use --acronyms TERM for one term.")
        return 0
    for e in rows:
        out(f"{e['entry_id']} {e['term']} = {e['expansion']} (required depth: {e['competency']}; {e['status']})")
        out(f"  Concepts: {', '.join(e['concept_ids']) or 'none'}; taught in: {', '.join(e['taught_in']) or 'none'}")
        out(f"  Applied assessments: {len(e['applied_assessments'])}; recall: {len(e['recall_assessments'])}; "
            f"PBQs: {', '.join(e['pbqs']) or 'none'}")
        if e["needs_verification"]:
            out(f"  Needs verification ({e['disposition']}).")
        notes = json.loads((Path(__file__).resolve().parent / "data" / "acronym_notes.json").read_text(encoding="utf-8"))
        for note in notes["notes"]:
            if e["entry_id"] in note["acronym_ids"]:
                out(f"\n  Study note {note['note_id']}: {note['title']} (agent-written, {note['content_review']['status']})")
                out("  " + note["explanation"])
                out("  When to use: " + note["when_to_use"])
                for d in note["distinctions"]:
                    out(f"   - {d}")
                for m in note["misconceptions"]:
                    out(f"   ! {m}")
                out("  Sources: " + "; ".join(f"{x['citation']} [{x['basis']}]" for x in note["sources"]))
    return 0


def run_adaptive_session(questions, ask=input, out=print, history_path=None, pbq_history_path=pbq.PBQ_HISTORY_PATH,
                         objective=None, limit=20, now=None, session_id=None):
    """Terminal adaptive session: confidence before reveal, full review, explained next step, attempt saved each time."""
    import uuid
    from security_plus_engine import adaptive_session as session
    from security_plus_engine.history import HISTORY_PATH, create_attempt_record  # noqa: F401
    path = Path(history_path or HISTORY_PATH)
    clock = now or (lambda: datetime.now(timezone.utc))
    session_id = session_id or uuid.uuid4().hex[:12]
    by_id = {q.question_id: q for q in questions}
    history = load_history(path)
    pbq_hist = load_history(pbq_history_path)
    from security_plus_engine import evidence
    # CX-4/CX-7: items shown in mocks (finished or not) are never served as unseen material
    exposures = evidence.consumer_context((), mock=load_history(path.with_name("mock_exam_history.json")),
                                          ledger=load_history(path.with_name("exposure_ledger.json")),
                                          now=clock()).exposures  # round 12a (K4)
    step = session.start(questions, history, pbq_hist, clock(), objective, exposures=exposures)
    from security_plus_engine import web_service as ws
    answered = 0
    while answered < limit:
        if step.kind in {"none", "next_concept"} or not step.question_id:
            out(f"Session complete: {step.explanation}")
            return 0
        if step.kind == "teach" and step.lesson and step.lesson.get("available"):
            out(f"\n-- Teach: {step.lesson['name']} ({step.lesson['concept_id']}) --\n{step.lesson['definition']}")
            for cue in step.lesson.get("exam_cues", []):
                out(f"  cue: {cue}")
        q = by_id[step.question_id]
        attempt_id = f"{session_id}-{answered}-{q.question_id}"  # stable per step: a retried save cannot duplicate
        # round 12a (K5): the showing names its owner attempt, session and version (as the web page). The terminal
        # writes it once the learner responds (answer or q), stamped with the display time, so a session closed at
        # the prompt (EOF) creates no learner file without an answer (test_final_learner_scenarios)
        shown_at = clock().isoformat()
        out(f"\n[{q.objective_id} {q.concept_id} | {q.difficulty}] {q.prompt}")
        for k, option in enumerate(q.options, 1):
            out(f"  {k}. {option}")
        raw = ask("answer 1-4 (or q to stop): ").strip().lower()
        ws.record_adaptive_showing(session_id, attempt_id, q.question_id, near=path, timestamp=shown_at)
        if raw == "q":
            out("Stopped. Every answered question has been saved.")
            return 0
        answer = _numbers(raw, 1)
        if not answer or not 1 <= answer[0] <= 4:
            out("Enter a number from 1 to 4, or q to stop.")
            continue  # re-prompt; does not use up the session limit
        confidence = ask_confidence(ask)
        record, nxt = session.after_answer(q, answer[0], confidence, history, pbq_hist, clock(), step.to_dict(),
                                           session_id=session_id, objective=objective, questions=questions,
                                           exposures=exposures, attempt_id=attempt_id)
        extras = {k: record.get(k) for k in ("provisional", "source", "adaptive_decision", "session_id")}
        # Locked, idempotent append (same path as the web UI), persisted before any further output.
        try:
            ws.record_attempt(q, answer[0], confidence, attempt_id, path, extras=extras, timestamp=record["timestamp"],
                              interface="cli")
        except (ValueError, OSError) as exc:  # HistoryError is a ValueError
            out(f"Could not save this answer, so the session stopped: {exc}")
            return 1
        try:
            history = load_history(path)
        except (ValueError, OSError) as exc:
            out(f"Could not reload the history file, so the session stopped: {exc}")
            return 1
        answered += 1
        try:  # round 12a (K5): the key is printed next; that reveal names the attempt and the version answered
            from security_plus_engine import test_sessions as ts
            ts.reveal_exposure("cli_adaptive_session", session_id, [(attempt_id, q.question_id, "mcq", attempt_id,
                                                                     record.get("content_fingerprint"))],
                               ts.minute_bucket(), ledger_path=evidence.ledger_path_near(path), reveal_kind="immediate")
        except (ValueError, OSError) as exc:
            out(f"Your answer was saved, but its feedback is withheld because the reveal could not be recorded: {exc}")
            return 1
        out(("Correct." if record["correct"] else f"Incorrect. Answer: {q.correct_answer}. {q.options[q.correct_answer - 1]}")
            + f"\n{q.explanation}")
        for k, reason in enumerate(q.option_explanations, 1):
            out(f"  {k}. {reason}")
        if q.selection_explanation:
            out(f"  Why best: {q.selection_explanation}")
        if record.get("provisional"):
            out("  (Provisional practice item: not counted toward mastery or readiness.)")
        out(f"Next: {nxt.explanation}")
        step = nxt
    out("Session limit reached; progress saved.")
    return 0

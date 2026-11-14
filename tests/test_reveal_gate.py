"""Structural fix A (repair round 5, docs/completion/modes/root-cause-reveal-and-schema.md): the reveal gate is the
ONLY producer of displayable feedback.

1. AST scan of web_app.py: outside the four renderers, no page reads key/explanation fields, calls a feedback
   producer other than the gate, stores a feedback payload in st.session_state, or passes anything but a gate result
   to a renderer. This covers every page (the seven modes, mock review, Adaptive Session, Adaptive Quiz/Spaced
   Review, PBQ Practice, Study) including paths not yet written, for the forms it enforces (MODES8-03: module
   aliases and from-imports resolved, repr/asdict dumps, computed key-field names, producer output or raw records
   handed to st.*; data flow followed one assignment deep). It is a structural GUARD, not a proof: a path that
   launders a payload through deeper data flow is outside it.
2. Behaviour: every gate entry point records a reveal-time exposure before returning, fails closed, and a cached
   reference re-rendered later records the later reveal (MODES5-01); the PBQ re-answer goes through the gate
   (MODES5-02). Real temporary files; learner data is never touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import ast
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import evidence, reveal_gate as gate, test_sessions as ts, web_service as ws
from tests.test_test_sessions import BY_ID, TempData, items_of

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "security_plus_engine"
WEB_APP = SRC / "web_app.py"
RENDERERS = {"show_feedback", "show_review_row", "show_pbq_result", "show_missed_row"}
KEY_FIELDS = {"correct_answer", "option_explanations", "selection_explanation", "explanation", "expected",
              "solution", "solution_labels", "debrief"}  # task feedback rows are only shown through these fields
KEY_ATTRS = {"correct_answer", "option_explanations", "selection_explanation"}
NON_KEY_EXPLANATIONS = {"step", "nxt", "c", "problem"}  # adaptive decision / status text, lesson concepts: no keys
FORBIDDEN_CALLS = {("ws", "feedback"), ("ts", "score_session"), ("ts", "mock_review"), ("ts", "review_row"),
                   ("ts", "review_entry"), ("ts", "reveal_exposure"), ("ts", "record_review_reveal"),
                   ("ts", "record_mock_reveal")}
PRODUCERS = {("mock_exam", "score_session"), ("pbq_engine", "grade")}  # payloads that may be RECORDED, not shown
SANITIZERS = {("ts", "mock_display_record"), ("ts", "mock_display_record_with_inputs")}  # no feedback fields


def _base(node):
    while isinstance(node, (ast.Subscript, ast.Attribute, ast.Call)):
        node = node.value if not isinstance(node, ast.Call) else node.func
    return node.id if isinstance(node, ast.Name) else None


# MODES7-04: only the RECORDING entry points count as gated (the pure builders are private and never page material)
RECORDING = {"question_feedback", "pbq_feedback", "session_item_feedback", "session_review", "mock_review"}
GATE_NON_PAYLOAD = {"SessionError", "WITHHELD_NOTES"}
DUMPERS = {"write", "json", "dataframe"}  # display calls that render a whole object (st.write(q) shows every field)


def _is_gate_call(node):
    """gate.X(...) or revealed(gate.X, ...) for a RECORDING entry point X."""
    if not isinstance(node, ast.Call):
        return False
    f = node.func
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "gate":
        return f.attr in RECORDING
    return isinstance(f, ast.Name) and f.id == "revealed" and node.args and isinstance(node.args[0], ast.Attribute) \
        and isinstance(node.args[0].value, ast.Name) and node.args[0].value.id == "gate" \
        and node.args[0].attr in RECORDING


def _units(tree):
    """MODES7-04: every function at any depth (methods, nested and async functions included) plus the module-level
    statements (page code outside any function). A renderer is exempt from the key-field rules only when it is a
    top-level `def` (the real renderers); a nested or method renderer name is scanned like any page."""
    units = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            units.append((node, node in tree.body and node.name in RENDERERS))
    body = [n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                                                        ast.Import, ast.ImportFrom))]
    if body:
        units.append((ast.Module(body=body, type_ignores=[]), False))
    return units


def _structural(tree):
    """MODES7-04 blind spots, checked over the WHOLE source (renderers included): a reference to a non-recording gate
    attribute (a pure builder), a renderer used other than by calling it (an alias), vars()/__dict__ dumps, getattr
    with a computed field name, a feedback producer referenced inside a renderer, and a bare object handed to a
    display call (st.write(q))."""
    problems = []
    parents = _parents(tree)
    for node in ast.walk(tree):
        where = f"{getattr(node, 'lineno', '?')}"
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "gate" \
                and node.attr not in RECORDING | GATE_NON_PAYLOAD:
            problems.append(f"{where} references gate.{node.attr} (not a recording entry point)")
        if isinstance(node, ast.Name) and node.id in RENDERERS and isinstance(node.ctx, ast.Load):
            parent = parents.get(node)
            if not (isinstance(parent, ast.Call) and parent.func is node):
                problems.append(f"{where} aliases the renderer {node.id}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "vars":
            problems.append(f"{where} dumps an object with vars()")
        if isinstance(node, ast.Attribute) and node.attr == "__dict__":
            problems.append(f"{where} dumps an object's __dict__")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr" \
                and len(node.args) >= 2 and not isinstance(node.args[1], ast.Constant) \
                and _base(node.args[0]) != "st":  # the module's own Streamlit wrapper (getattr(st, name)) is not a field
            problems.append(f"{where} reads a computed attribute name with getattr")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) \
                and node.func.value.id == "st" and node.func.attr in DUMPERS and node.args \
                and isinstance(node.args[0], (ast.Name, ast.Attribute)) \
                and not (isinstance(node.args[0], ast.Attribute) and node.args[0].attr not in KEY_ATTRS
                         and _base(node.args[0]) in {"st"}):
            problems.append(f"{where} hands a whole object to st.{node.func.attr} (render fields, not objects)")
    return problems


def _parents(tree):
    out = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            out[child] = node
    return out


CANONICAL_MODULES = {"reveal_gate": "gate", "test_sessions": "ts", "web_service": "ws", "pbq": "pbq_engine",
                     "mock_exam": "mock_exam"}
PRODUCER_NAMES = {"feedback", "score_session", "mock_review", "review_row", "review_entry", "reveal_exposure",
                  "record_review_reveal", "record_mock_reveal", "grade", "_prepare_question", "_prepare_pbq",
                  "_content_row", "_review_entry", "_review_rows"}
RAW_SOURCES = {("ts", "load_pbqs"), ("pbq_engine", "load_pbqs"), ("ws", "questions_by_id")}
DUMP_CALLS = {"repr", "asdict", "astuple"}


def _canonicalize(tree):
    """MODES8-03: resolve module aliases. `import ...reveal_gate as rg` / `from security_plus_engine import
    test_sessions as sessions` make rg/sessions the canonical names (gate/ts/...), so every later check sees them; a
    from-import of a producer function itself (e.g. `from ...web_service import feedback as fb`) is reported."""
    problems, alias, dotted = [], {}, {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[-1]
            for a in node.names:
                if a.name in CANONICAL_MODULES:
                    alias[a.asname or a.name] = CANONICAL_MODULES[a.name]
                elif mod in CANONICAL_MODULES and a.name in PRODUCER_NAMES:
                    problems.append(f"{node.lineno} imports the producer {mod}.{a.name} directly")
        elif isinstance(node, ast.Import):
            for a in node.names:
                last = a.name.split(".")[-1]
                if last in CANONICAL_MODULES:
                    if a.asname:
                        alias[a.asname] = CANONICAL_MODULES[last]
                    elif "." in a.name:
                        dotted[a.name] = CANONICAL_MODULES[last]  # MODES9-04: `import pkg.mod` -> pkg.mod.attr
                    else:
                        alias[last] = CANONICAL_MODULES[last]
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in alias and alias[node.id] != node.id:
            node.id = alias[node.id]
    if dotted:
        class Dotted(ast.NodeTransformer):
            def visit_Attribute(self, node):
                path = _dotted(node)
                if path in dotted:
                    return ast.copy_location(ast.Name(id=dotted[path], ctx=ast.Load()), node)
                self.generic_visit(node)
                return node
        Dotted().visit(tree)
    return problems


def _dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        return ".".join([node.id] + parts[::-1])
    return None


def _const_str(node):
    """The value of a string built only from constants ('solu' + 'tion', f'{"x"}'), else None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _const_str(node.left), _const_str(node.right)
        return a + b if a is not None and b is not None else None
    if isinstance(node, ast.JoinedStr) and all(isinstance(v, ast.Constant) for v in node.values):
        return "".join(str(v.value) for v in node.values)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "join" \
            and isinstance(node.func.value, ast.Constant) and isinstance(node.func.value.value, str) \
            and len(node.args) == 1 and isinstance(node.args[0], (ast.List, ast.Tuple)):
        parts = [_const_str(e) for e in node.args[0].elts]  # MODES9-04: ''.join(['solu', 'tion'])
        return node.func.value.value.join(parts) if all(x is not None for x in parts) else None
    return None


def _dumps(tree):
    """MODES8-03: whole-object dumps (repr()/!r, dataclasses.asdict/astuple), key-field names computed from
    constants, and (per function, real renderers exempt) a producer's output or a raw bank/PBQ record handed to any
    st.* call. Data flow is followed one assignment deep; the scan is a guard, not a proof."""
    problems = []
    for node in ast.walk(tree):
        line = getattr(node, "lineno", "?")
        if isinstance(node, ast.FormattedValue) and node.conversion == ord("r"):
            problems.append(f"{line} formats an object with !r")
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
            if name in DUMP_CALLS:
                problems.append(f"{line} dumps an object with {name}()")
        value = _const_str(node) if isinstance(node, (ast.BinOp, ast.JoinedStr, ast.Call)) else None
        if value in KEY_FIELDS:
            problems.append(f"{line} computes the key field name {value!r}")
    modules = set(CANONICAL_MODULES.values())
    for fn, renderer in _units(tree):
        if renderer:
            continue
        produced, raw = set(), set()
        assigns = [n for n in ast.walk(fn) if isinstance(n, (ast.Assign, ast.AnnAssign, ast.NamedExpr))
                   and n.value is not None]
        # MODES10-02: a loop / comprehension variable over a raw source is a raw record too (for q in by_id.values())
        assigns += [ast.Assign(targets=[n.target], value=n.iter) for n in ast.walk(fn)
                    if isinstance(n, (ast.For, ast.comprehension))]

        def targets_of(node):  # bare names only (never the names inside a subscript/attribute target)
            ts = node.targets if isinstance(node, ast.Assign) else [node.target]
            out = set()
            for t in ts:
                for e in (t.elts if isinstance(t, (ast.Tuple, ast.List)) else [t]):
                    if isinstance(e, ast.Name):
                        out.add(e.id)
            return out

        def root(value):
            while isinstance(value, (ast.Subscript, ast.Attribute, ast.Call)):
                if isinstance(value, ast.Call):  # MODES10-02: by_id.get(i), bank.values(), d.items(), d.pop(k)
                    if not (isinstance(value.func, ast.Attribute) and value.func.attr in RAW_ACCESSORS):
                        break
                    value = value.func
                value = value.value
            return value.id if isinstance(value, ast.Name) else None

        def calls(value, pairs=None, names=None):
            for n in ast.walk(value):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name):
                    key = (n.func.value.id, n.func.attr)
                    if pairs is not None and key in pairs:
                        return True
                    if names is not None and n.func.attr in names and n.func.value.id in modules:
                        return True
            return False
        changed = True
        while changed:  # MODES9-04: follow plain re-assignments (out = res; q = by_id[i]) to a fixed point
            changed = False
            for node in assigns:
                tg, v = targets_of(node), node.value
                direct = isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and isinstance(v.func.value, ast.Name)
                key = (v.func.value.id, v.func.attr) if direct else None
                producer = direct and (key in PRODUCERS or (v.func.attr in PRODUCER_NAMES and v.func.value.id in modules))
                # a plain re-assignment of a produced / raw value (out = res; q = by_id[i]); a raw source call,
                # possibly inside a comprehension or a subscript ({p['id']: p for p in load_pbqs()}, by_id()['Q1'])
                if (producer or root(v) in produced) and tg - produced:
                    produced |= tg
                    changed = True
                if (calls(v, RAW_SOURCES) or (root(v) in raw and _whole(_strip_accessors(v), raw))) and tg - raw:
                    raw |= tg
                    changed = True
        for node in ast.walk(fn):  # MODES10-02 X10: a whole raw record stored in session state (rendered later)
            if isinstance(node, ast.Assign) and any("session_state" in ast.dump(t) for t in node.targets) and (
                    calls(node.value, RAW_SOURCES) or _whole(_strip_accessors(node.value), raw)):
                problems.append(f"{node.lineno} stores a whole raw bank/PBQ record in st.session_state")
        for node in ast.walk(fn):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "st"):
                continue
            line = node.lineno
            for arg in list(node.args) + [k.value for k in node.keywords]:
                for n in ast.walk(arg):
                    if isinstance(n, ast.Name) and n.id in produced:
                        problems.append(f"{line} renders producer output {n.id} via st.{node.func.attr}")
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) \
                            and (n.func.value.id, n.func.attr) in RAW_SOURCES:
                        problems.append(f"{line} renders a raw {n.func.value.id}.{n.func.attr}() record via "
                                        f"st.{node.func.attr}")
                for n in _rendered_wholes(arg):
                    if _whole(n, raw):
                        problems.append(f"{line} renders a whole raw bank/PBQ record via st.{node.func.attr}")
    return problems


SECRET_SUBSCRIPTS = KEY_FIELDS | {"tasks", "reference_solution", "test_flows", "explanations"}


def _whole(node, raw):
    """MODES9-04: `node` is a raw record (or part holding keys) rooted in a raw name: the name itself, or a subscript
    chain with no constant field name, or one through a key-holding field ('tasks', 'solution', ...). Field reads
    such as q.prompt or p['title'] are not whole records."""
    keys = []
    while isinstance(node, ast.Subscript):
        sl = node.slice
        keys.append(sl.value if isinstance(sl, ast.Constant) else None)
        node = node.value
    if not (isinstance(node, ast.Name) and node.id in raw):
        return False
    named = [k for k in keys if isinstance(k, str)]
    return not named or any(k in SECRET_SUBSCRIPTS for k in named)


RAW_ACCESSORS = {"get", "values", "items", "pop", "setdefault", "copy"}


def _strip_accessors(node):
    """by_id.get(i) / bank.values() -> the record expression they return a part of (MODES10-02)."""
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in RAW_ACCESSORS:
        node = node.func.value
    return node


def _rendered_wholes(arg):
    """Expressions handed whole to a display: the argument itself, str(x)/format arguments, f-string values, and
    (MODES10-02) '%s' % x operands, '{}'.format(x) / json.dumps(x) arguments and x.__str__() / __repr__() objects."""
    out = [arg]
    for n in ast.walk(arg):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in {"str", "format", "repr"}:
            out.extend(n.args)
        if isinstance(n, ast.FormattedValue):
            out.append(n.value)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod):
            out.extend(n.right.elts if isinstance(n.right, (ast.Tuple, ast.List)) else [n.right])
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            if n.func.attr in {"format", "dumps", "dump", "pformat"}:
                out.extend(n.args)
                out.extend(k.value for k in n.keywords)
            if n.func.attr in {"__str__", "__repr__", "__format__"}:
                out.append(n.func.value)
    return [_strip_accessors(x) for x in out]


def scan(source):
    """Round 6 (MODES6-04): symbol- and attribute-based, not call-name based. Outside the renderers a page may not:
    mention a key field by NAME at all (string constant: covers ["x"], .get("x"), getattr(o, "x")); reference a
    feedback producer (attribute reference, so aliases count); render anything but a value whose EVERY binding is a
    gate result; or put a gate/producer payload into any state via assignment, .update or .setdefault."""
    tree = ast.parse(source)
    problems = _canonicalize(tree) + _dumps(tree)  # MODES8-03 (aliases resolved first; later checks see canonical names)
    problems += _structural(tree)
    for fn, renderer in _units(tree):
        name = getattr(fn, "name", "<module>")
        if renderer:  # a real renderer still may not reference a feedback producer
            for node in ast.walk(fn):
                if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) \
                        and ((node.value.id, node.attr) in FORBIDDEN_CALLS or (node.value.id, node.attr) in PRODUCERS):
                    problems.append(f"{name}:{node.lineno} references {node.value.id}.{node.attr} inside a renderer")
            continue
        if name == "revealed":
            continue
        parents = _parents(fn)
        sources = {}  # name -> [assigned values]
        produced = set()
        for node in ast.walk(fn):
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    for n in ast.walk(t):
                        if isinstance(n, ast.Name):
                            sources.setdefault(n.id, []).append(node.value)
                v = node.value
                if isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and isinstance(v.func.value, ast.Name) \
                        and (v.func.value.id, v.func.attr) in PRODUCERS:
                    produced |= {n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name)}
        gated = {name for name, values in sources.items() if values and all(_is_gate_call(v) for v in values)}
        changed = True
        while changed:  # loop variables over gated values (and only those) are gated too
            changed = False
            for node in ast.walk(fn):
                if isinstance(node, ast.For) and {n.id for n in ast.walk(node.iter) if isinstance(n, ast.Name)} & gated:
                    names = {n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)}
                    new = {n for n in names if n not in sources} - gated
                    if new:
                        gated |= new
                        changed = True
        tainted = gated | produced
        for node in ast.walk(fn):
            where = f"{name}:{getattr(node, 'lineno', '?')}"
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in KEY_FIELDS:
                parent = parents.get(node)
                ok = node.value == "explanation" and isinstance(parent, ast.Subscript) \
                    and _base(parent) in NON_KEY_EXPLANATIONS
                if not ok:
                    problems.append(f"{where} names the key field {node.value!r} outside the renderers")
            if isinstance(node, ast.Attribute) and node.attr in KEY_ATTRS:
                problems.append(f"{where} reads .{node.attr} outside the renderers")
            if isinstance(node, ast.Attribute) and node.attr == "explanation" and _base(node) not in NON_KEY_EXPLANATIONS:
                problems.append(f"{where} reads .explanation outside the renderers")
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) \
                    and (node.value.id, node.attr) in FORBIDDEN_CALLS:
                problems.append(f"{where} references {node.value.id}.{node.attr} (only the gate may produce feedback)")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in RENDERERS:
                arg = node.args[0] if node.args else None
                if not (_is_gate_call(arg) or _base(arg) in gated):
                    problems.append(f"{where} renders a payload that did not come from the gate")
            if isinstance(node, (ast.Assign, ast.AugAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                into_state = any("session_state" in ast.dump(t) or isinstance(t, ast.Subscript) for t in targets)
                sanitized = isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute) \
                    and isinstance(node.value.func.value, ast.Name) \
                    and (node.value.func.value.id, node.value.func.attr) in SANITIZERS
                names = {n.id for n in ast.walk(node.value) if isinstance(n, ast.Name)}
                if into_state and not sanitized and (names & tainted or any(_is_gate_call(n) for n in ast.walk(node.value))):
                    problems.append(f"{where} stores a feedback payload (store a reference)")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr in {"update", "setdefault", "__setitem__", "append", "extend"}:
                values = list(node.args) + [kw.value for kw in node.keywords]
                names = {n.id for v in values for n in ast.walk(v) if isinstance(n, ast.Name)}
                if names & tainted or any(_is_gate_call(n) for v in values for n in ast.walk(v)):
                    problems.append(f"{where} caches a feedback payload via .{node.func.attr}(...)")
    return problems


SERVICE_FORBIDDEN_CONSTANTS = {"option_explanations", "selection_explanation", "correct_answer"}
# (the service may READ "debrief"/"explanation" of a saved PBQ result to validate its structure; it never builds one)
SERVICE_FORBIDDEN_ATTRS = {"option_explanations", "selection_explanation", "explanation"}


def scan_service(source):
    """test_sessions.py (the service layer) must not BUILD displayable feedback: no key/explanation field names as
    produced keys and no reads of explanation attributes. (q.correct_answer stays readable: it is how a saved verdict
    is checked, not displayed.)"""
    problems = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in SERVICE_FORBIDDEN_CONSTANTS:
            problems.append(f"{getattr(node, 'lineno', '?')}: names {node.value!r}")
        if isinstance(node, ast.Attribute) and node.attr in SERVICE_FORBIDDEN_ATTRS:
            problems.append(f"{node.lineno}: reads .{node.attr}")
        if isinstance(node, ast.Attribute) and node.attr == "feedback" and isinstance(node.value, ast.Name) \
                and node.value.id == "ws":
            problems.append(f"{node.lineno}: references ws.feedback")
    return problems


class GateScanTests(TempData):
    def test_web_app_obtains_feedback_only_through_the_gate(self):
        self.assertEqual(scan(WEB_APP.read_text(encoding="utf-8")), [])

    def test_scan_catches_the_bypasses_it_exists_for(self):
        """Mutation check of the scanner itself: each historical bypass, re-introduced, is reported."""
        bypasses = {
            "cached payload (MODES5-01)": 'def p():\n    st.session_state["k"] = gate.question_feedback(1, 1, where="x", sitting="s", ref=1)\n',
            "direct ws.feedback": 'def p(q):\n    fb = ws.feedback(q, 1)\n    show_feedback(fb)\n',
            "render a non-gate payload": 'def p(state):\n    show_feedback(state["result"])\n',
            "missed list from the bank": 'def p(q):\n    st.markdown(q.correct_answer)\n',
            "review without the gate": 'def p(s):\n    r = ts.score_session(s)\n',
            "PBQ grade rendered": 'def p(i, r):\n    g = pbq_engine.grade(i, r)\n    show_pbq_result(g)\n',
            "PBQ grade cached": 'def p(i, r, state):\n    g = pbq_engine.grade(i, r)\n    state.update(result=g)\n',
            "explanation key": 'def p(row):\n    st.markdown(row["explanation"])\n',
            "unsanitized mock result kept": 'def p(s):\n    result = mock_exam.score_session(s)\n'
                                            '    st.session_state["mock_result"] = {**result}\n',
        }
        for name, src in bypasses.items():
            with self.subTest(name):
                self.assertTrue(scan(src), f"the scanner missed: {name}")

    def test_codex_m6_scanner_bypasses_are_caught(self):
        """MODES6-04: the four bypass forms Codex showed the round-5 scanner missed."""
        examples = {
            "dynamic field read": "def p(q):\n    st.markdown(getattr(q, 'correct_answer'))\n",
            "alias feedback producer": "def p(q):\n    f = ws.feedback\n    st.write(f(q, 1))\n",
            "gate value overwritten": "def p(s):\n    r = gate.session_review(s)\n    r = s['result']\n"
                                      "    show_review_row(r, 1)\n",
            "dict update cache": "def p(q):\n    fb = gate.question_feedback(q, 1)\n"
                                 "    st.session_state.update(result=fb)\n",
        }
        for name, src in examples.items():
            with self.subTest(name):
                self.assertTrue(scan(src), f"the scanner missed: {name}")

    def test_modes7_scanner_blind_spots_are_caught(self):
        """MODES7-04: the independent review's bypass forms (pure gate builders, renderer alias + raw object, whole
        object dumped, computed field name, module-level / class / async page code, a producer inside a function
        named like a renderer, a gate payload cached by plain assignment) are all reported."""
        examples = {
            "gate pure builder rendered": "def p(q):\n    show_review_row(gate.content_row(q, None, None))\n",
            "gate.prepare_question rendered": "def p(q):\n    show_feedback(gate.prepare_question(q, 1))\n",
            "renderer alias + raw dataclass": "def p(q):\n    r = show_review_row\n    r(vars(q))\n",
            "whole object dumped": "def p(q):\n    st.write(q)\n",
            "computed field name": "def p(q):\n    st.markdown(getattr(q, 'correct_' + 'answer'))\n",
            "module-level page code": "st.markdown(Q.correct_answer)\n",
            "method in a class": "class P:\n    def p(self, q):\n        st.markdown(q.correct_answer)\n",
            "async page": "async def p(q):\n    st.markdown(q.correct_answer)\n",
            "producer inside a renderer-named function": "def show_feedback(q):\n    st.markdown(ws.feedback(q, 1))\n",
            "gate payload cached by plain assignment": "def p(q, cache):\n    cache['k'] = [gate.question_feedback(q, 1)][0]\n",
        }
        for name, src in examples.items():
            with self.subTest(name):
                self.assertTrue(scan(src), f"the scanner missed: {name}")

    def test_modes8_scanner_forms_are_caught(self):
        """MODES8-03: the re-review's eight forms (module aliases, from-imported producers, repr / asdict dumps, a
        computed key-field name, producer output or a raw PBQ record rendered through st.markdown)."""
        forms = {
            "gate module under another alias": "from security_plus_engine import reveal_gate as rg\ndef page():\n"
                                               "    q = ws.questions_by_id()['Q1']\n    show_feedback(rg._prepare_question(q, 1))\n",
            "forbidden service via module alias": "from security_plus_engine import test_sessions as sessions\n"
                                                  "def page(state):\n    r = sessions.score_session(state)\n"
                                                  "    for row in r['review']:\n        st.markdown(str(row))\n",
            "repr of a question": "def page():\n    q = ws.questions_by_id()['Q1']\n    st.markdown(f'{q!r}')\n",
            "dataclasses.asdict dump": "import dataclasses\ndef page():\n    q = ws.questions_by_id()['Q1']\n"
                                       "    st.markdown(str(dataclasses.asdict(q)))\n",
            "computed subscript key": "def page():\n    item = ts.load_pbqs()['PBQ-0001']\n    k = 'solu' + 'tion'\n"
                                      "    st.markdown(str(item['tasks'][0][k]))\n",
            "producer output via markdown": "def page(item, r):\n    res = pbq_engine.grade(item, r)\n"
                                            "    st.markdown(str(res))\n",
            "raw PBQ record via markdown": "def page():\n    st.markdown(str(ts.load_pbqs()['PBQ-0001']))\n",
            "ws.feedback via from-import": "from security_plus_engine.web_service import feedback as fb\n"
                                           "def page(q):\n    st.markdown(str(fb(q, 1)))\n",
        }
        for name, src in forms.items():
            with self.subTest(name):
                self.assertTrue(scan(src), f"the scanner missed: {name}")

    def test_modes9_scanner_forms_are_caught(self):
        """MODES9-04: f-string / str() of a question, a raw PBQ record (or its tasks) assigned then rendered, a module
        reached through a dotted import, two-hop producer laundering and a ''.join-computed key name."""
        forms = {
            "f-string of a Question": "def page():\n    q = ws.questions_by_id()['Q1']\n    st.markdown(f'{q}')\n",
            "str() of a Question": "def page():\n    q = ws.questions_by_id()['Q1']\n    st.markdown(str(q))\n",
            "raw PBQ record assigned, then rendered": "def page():\n    p = ts.load_pbqs()['PBQ-0001']\n"
                                                      "    st.markdown(str(p))\n",
            "raw PBQ tasks rendered": "def page():\n    items = {p['pbq_id']: p for p in pbq_engine.load_pbqs()}\n"
                                      "    st.markdown(str(items['PBQ-0001']['tasks']))\n",
            "module via a dotted import": "import security_plus_engine.test_sessions\ndef page(s):\n"
                                          "    r = security_plus_engine.test_sessions.score_session(s)\n"
                                          "    st.markdown(str(r))\n",
            "two-hop producer laundering": "def page(item, r):\n    res = pbq_engine.grade(item, r)\n    out = res\n"
                                           "    st.markdown(str(out))\n",
            "''.join key name": "def page():\n    p = ts.load_pbqs()['PBQ-0001']\n    k = ''.join(['solu', 'tion'])\n"
                                "    st.markdown(str(p['tasks'][0][k]))\n",
        }
        for name, src in forms.items():
            with self.subTest(name):
                self.assertTrue(scan(src), f"the scanner missed: {name}")
        ok = "def page():\n    q = ws.questions_by_id()['Q1']\n    st.markdown(q.prompt)\n    st.markdown(f'{q.prompt}')\n"
        self.assertEqual(scan(ok), [], "rendering a non-key field of a bank item is not a dump")

    def test_only_recording_entry_points_are_public(self):
        """MODES7-04: the pure builders return keys and record nothing, so they are private."""
        for name in ("prepare_question", "prepare_pbq", "content_row", "review_entry", "review_rows"):
            self.assertFalse(hasattr(gate, name), f"reveal_gate.{name} is public")
        for name in ("question_feedback", "pbq_feedback", "session_item_feedback", "session_review", "mock_review"):
            self.assertTrue(callable(getattr(gate, name)))

    def test_service_layer_builds_no_displayable_feedback(self):
        self.assertEqual(scan_service((SRC / "test_sessions.py").read_text(encoding="utf-8")), [])
        self.assertTrue(scan_service("def f(q):\n    return {'correct_answer': q.correct_answer}\n"))
        self.assertTrue(scan_service("def f(q):\n    return q.option_explanations\n"))

    def test_only_the_gate_module_produces_feedback_in_src(self):
        for path in sorted(SRC.glob("*.py")):
            if path.name in {"reveal_gate.py", "web_service.py"}:
                continue
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("ws.feedback(", text, f"{path.name} produces feedback outside the gate")


class GateBehaviourTests(TempData):
    def ledger(self, item):
        return [r for r in ws.read_exposure_ledger() if r["item_id"] == item]

    def test_every_gate_entry_records_before_returning_and_fails_closed(self):
        q = items_of("1.1")[0]
        with patch.object(evidence, "record_exposures", side_effect=ws.HistoryError("offline")):
            with self.assertRaises(ws.HistoryError):
                gate.question_feedback(q.question_id, 1, where="adaptive_quiz", sitting="a1", ref="a1",
                                       shown_fingerprint=ts.shown_version(q.question_id))
        self.assertEqual(self.ledger(q.question_id), [])
        fb = gate.question_feedback(q.question_id, 1, where="adaptive_quiz", sitting="a1", ref="a1",
                                    shown_fingerprint=ts.shown_version(q.question_id))
        self.assertEqual(fb["correct_answer"], q.correct_answer)
        self.assertEqual([r["context"] for r in self.ledger(q.question_id)], ["reveal_adaptive_quiz"])

    def test_codex_reproduction_cached_reference_re_rendered_later_records_the_later_reveal(self):
        q = items_of("1.2")[0]
        self.bank([q])
        old = datetime.now(timezone.utc) - timedelta(days=8)

        class Past(datetime):
            @classmethod
            def now(cls, tz=None):
                return old
        real = ws.record_attempt
        with patch.object(ts, "datetime", Past), patch.object(
                ws, "record_attempt", side_effect=lambda *a, **k: real(*a, **k, timestamp=old.isoformat())):
            state = ts.start_session(ts.build_session("all", 1, seed=1))
            state, _, _ = ts.answer_mcq(state, 0, q.correct_answer % 4 + 1, "sure")
        ages = lambda: sorted((datetime.now(timezone.utc) - datetime.fromisoformat(r["timestamp"])).days  # noqa: E731
                              for r in self.ledger(q.question_id))
        self.assertEqual(ages(), [8])
        gate.session_item_feedback(state["mode"], state["session_id"], 0)  # the page re-renders its reference today
        self.assertEqual(ages(), [0, 8])
        again = ts.start_session(ts.build_session("all", 1, seed=2, mode="objective_test"))
        ts.answer_mcq(again, 0, q.correct_answer, "sure")
        rows = self.hist()
        self.assertEqual(ws.evidence_context(rows, datetime.now(timezone.utc)).verdict(rows[-1]).blocker,
                         "revealed_repeat")
        self.assertIsNone(ws.evidence_context(rows, datetime.now(timezone.utc)).verdict(rows[0]).blocker)

    def test_codex_reproduction_pbq_re_answer_goes_through_the_gate(self):
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 10, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz", feedback="end")
        i = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
        from security_plus_engine import pbq as pbq_engine
        from tests.test_test_sessions import ScoringTests
        task = pbq_engine.public_view(ts.load_pbqs()[state["items"][i]["id"]])["tasks"][0]
        response = {task["task_id"]: ScoringTests._some_answer(task)}
        state, result, _ = ts.answer_pbq(state, i, response, "sure")
        self.assertIsNone(result, "end-of-session feedback: nothing returned")
        with self.assertRaisesRegex(ts.SessionError, "comes at the end"):
            ts.answer_pbq(state, i, response, "sure")
        self.assertEqual(ws.read_exposure_ledger(), [])

    def test_each_page_path_re_renders_through_the_gate_with_a_new_reveal(self):
        """The cached references every page keeps: re-rendering in a later minute adds a reveal row each time."""
        q = items_of("2.1")[0]
        a = items_of("2.2")[0]
        self.bank([q, a])
        state = self.started({"objectives": ["2.1"]}, 1, seed=1)
        ts.answer_mcq(state, 0, q.correct_answer, "sure")
        ts.sequential_mark_lesson("2.2")
        cur = ts.sequential_serve("2.2", ts.sequential_next("2.2"))
        ts.sequential_answer("2.2", cur["attempt_id"], a.correct_answer, "sure")
        paths = {
            "fixed-form immediate": lambda: gate.session_item_feedback("objective_test", state["session_id"], 0),
            "adaptive session": lambda: gate.question_feedback(q.question_id, 1, where="adaptive_session",
                                                               sitting="s1", ref="att1",
                                                               shown_fingerprint=ts.shown_version(q.question_id)),
            "adaptive quiz": lambda: gate.question_feedback(q.question_id, 1, where="adaptive_quiz", sitting="att2",
                                                            ref="att2",
                                                            shown_fingerprint=ts.shown_version(q.question_id)),
            "sequential": lambda: gate.question_feedback(a.question_id, a.correct_answer, where="sequential",
                                                         sitting="sequential:2.2", ref=cur["attempt_id"],
                                                         shown_fingerprint=cur["content_fingerprint"]),
        }
        for name, call in paths.items():
            with self.subTest(name):
                before = len(ws.read_exposure_ledger())
                with patch.object(ts, "minute_bucket", return_value="20991231T2359"):
                    self.assertIsNotNone(call())
                self.assertEqual(len(ws.read_exposure_ledger()), before + 1, "a later render is a new reveal")
                with patch.object(ts, "minute_bucket", return_value="20991231T2359"):
                    call()
                self.assertEqual(len(ws.read_exposure_ledger()), before + 1, "same minute: one row")

    def test_end_feedback_session_reveals_nothing_through_the_gate_before_the_end(self):
        q = items_of("3.1")[0]
        self.bank([q, items_of("3.1")[1]])
        state = self.started({"objectives": ["3.1"]}, 2, seed=1, feedback="end")
        first = BY_ID[state["items"][0]["id"]]
        ts.answer_mcq(state, 0, first.correct_answer, "sure")
        with self.assertRaises(ts.SessionError):
            gate.session_item_feedback("objective_test", state["session_id"], 0)
        self.assertEqual(ws.read_exposure_ledger(), [])

    def test_knowledge_checks_record_nothing(self):
        kc = next(q for q in ws.questions_by_id().values() if q.purpose == "knowledge_check")
        gate.question_feedback(kc.question_id, 1, where="knowledge_check", sitting="study", ref=kc.question_id)
        self.assertEqual(ws.read_exposure_ledger(), [])

Snapshot: **snap-adv-20261112**. Advisory review only; no formal audit cycle used. All 1,665 manifest entries matched. No files were modified, no git writes occurred, and `data/user/` was not read.

**ADV-01 — low — OPEN: No-crash tests accept unexpected runtime failures**

`tests/test_overnight_fixes.py:136–138,151–152`

Both exception handlers accept any exception except three named classes. Consequently, an unexpected `RuntimeError` passes the tests intended to establish safe handling. Restrict accepted exceptions to the documented history-format errors.

Reproduction, using in-memory fixture inputs:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 SPE_DATA_DIR=/tmp/spe-adv-20261112 python3 - <<'PY'
from datetime import datetime, timezone
from unittest.mock import patch
from security_plus_engine import readiness, web_service as ws
from tests.test_overnight_fixes import NonStringMockItemIdTests as C

rec = {"items": [{"id": "Q0090"}]}
t = datetime(2026, 11, 12, tzinfo=timezone.utc)
for method in (
    "test_list_valued_mock_item_id_rejects_the_mock_without_crashing",
    "test_tracker_does_not_crash_on_list_valued_mock_item_id",
):
    case = C(method)
    case.sit = lambda: (rec, t)
    with patch.object(ws, "read_mock_history", return_value=[rec]), \
         patch.object(ws, "read_pbq_history", return_value=[]), \
         patch.object(ws, "read_exposure_ledger", return_value=[]), \
         patch.object(readiness, "mock_evidence",
                      side_effect=RuntimeError("unexpected consumer crash")) as mutant:
        getattr(case, method)()
        print(method + ": PASS; uncaught RuntimeError swallowed = "
              + str(mutant.call_count))
PY
```

Exact output:

```text
test_list_valued_mock_item_id_rejects_the_mock_without_crashing: PASS; uncaught RuntimeError swallowed = 1
test_tracker_does_not_crash_on_list_valued_mock_item_id: PASS; uncaught RuntimeError swallowed = 1
```

Reachability: future consumer regression exercised by imported malformed records × missed crash detection. No current production crash demonstrated.

**ADV-02 — low — OPEN: PBQ completeness tests omit rule-table explanations**

`tests/test_explanation_completeness.py:42–55`

The task dispatch never examines `rule_table.test_flows`. Both PBQ completeness tests pass after all 472 flow explanations become whitespace. Add explicit nonempty-string checks for these explanations.

Reproduction; the mutation exists only in memory:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 SPE_DATA_DIR=/tmp/spe-adv-20261112 python3 - <<'PY'
import copy, unittest
from unittest.mock import patch
from security_plus_engine import pbq
from tests.test_explanation_completeness import PbqExplanationCompletenessTests as C

bank = copy.deepcopy(pbq.load_pbqs())
n = 0
for p in bank:
    for t in p["tasks"]:
        if t["kind"] == "rule_table":
            for flow in t["test_flows"]:
                flow["explanation"] = "   "
                n += 1

with patch.object(pbq, "load_pbqs", return_value=bank):
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(C).run(result)
    print("whitespace_rule_table_explanations =", n)
    print("tests_run =", result.testsRun,
          "failures =", len(result.failures), "errors =", len(result.errors))
PY
```

Exact output:

```text
whitespace_rule_table_explanations = 472
tests_run = 2 failures = 0 errors = 0
```

Reachability: future content regression × missing learner explanations escaping the new completeness guard. Current explanations were not found missing.

The scoped source changes behaved correctly in my probes:

- Unanswered MCQs received zero credit; contradictory claims, forged summaries, provisional flags, and invalid fingerprints remained rejected.
- Both PBQ writer orders accepted full, partial, blank, and zero-score sittings. Missing native rows rejected answered zero-score PBQs. Changed PBQs remained rejected.
- List-valued IDs produced rejected mocks. Other tested non-string IDs raised controlled `MalformedExposure` before `malformed_item_id` could be returned; the Readiness page displayed an error and stopped safely.
- Both pages displayed exactly one correctly counted rejection caption for counts 1 and 11, and none for 0.
- The 65 lesson-note correction, 427 `official_term_only` count, and corrected consumer-diff totals matched the snapshot.

Seven explanation/registry checks passed. Three Streamlit tests skipped because Streamlit is absent. Filesystem fixture tests could not run because the sandbox also denies `/tmp` writes; behavioral probes used memory instead.

**Overall verdict: FAIL**
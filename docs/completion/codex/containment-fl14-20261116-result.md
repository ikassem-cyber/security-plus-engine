Snapshot: **`snap-containment-fl14-20261116`**. Independent containment review; not a formal mastery audit cycle.

**Production containment is bypassable. The frozen evidence itself remains intact.** No snapshot files were modified, no git writes occurred, and `data/user/` was not accessed. Mutation probes ran entirely in memory with `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`.

**ADVFL14C-01 — high — OPEN: Symlink followed by `..` bypasses production isolation**

Location: `tools/apply_lesson_depth.py:358–365`, `379–393`; downstream operations at `530`, `569`, `578–635`, and recovery cleanup at `461–470`.

Exact code:

```python
p = Path(os.path.abspath(path))
for candidate in (p, p.resolve()):
```

```python
cur, rec = Path(os.path.abspath(curriculum_dir)), Path(os.path.abspath(record)) if record is not None else None
```

`abspath()` removes `..` before resolving symlinks. Subsequent operations use the original arguments, whose filesystem destinations can differ. The guard therefore checks a different path from the one operated upon.

Reproduction, entirely in an in-memory filesystem containing copies of the snapshot files:

1. Let `R` be the tool’s protected repository root and `W` an external fixture directory.
2. Create `W/link` as a symlink to `R/tools`.
3. Supply a valid staged revision using:

   ```python
   cur = W / "link/../src/security_plus_engine/data/curriculum"
   record = W / "link/../docs/completion/fl14/other.json"
   apply([staged], cur, record, QUESTIONS)
   ```

4. Repeat through `main()` with equivalent `--curriculum` and `--record` arguments.

Both entry points passed preflight and canonical-directory checks, opened the **production lock**, changed the protected lesson, and created a second production ledger. The authoritative `applied.json` became stale: **ADVFL14U-01 remains reachable**.

A guard finally rejected the resolved production target during post-commit `_resolve()`. This occurred **after replacement**, despite the exception claiming “nothing was read or written.”

A second reproduction used ordinary external curriculum/record paths and this journal:

```python
{
    "state": "preparing",
    "entries": [],
    "record": {
        "path": str(W / "applied.json"),
        "tmp": None,
        "backup": str(W / "link/../docs/completion/fl14/applied.json"),
        "sha_before": None,
        "sha_after": "0" * 64
    }
}
```

Supported `recover()` returned `True` and `_cleanup()` deleted the protected ledger. The same pathname flaw applies to other authoritative repository files. An aliased staged input also allowed protected ledger bytes to be read before staged-content rejection.

The path discrepancy was additionally checked using Python’s actual path resolver with only the external symlink metadata simulated.

**Proposed fix:** resolve original paths before lexical normalization can erase symlink semantics; check lexical and physical destinations separately. Use the validated absolute paths throughout application and recovery, including every journal resource. Add these bypass cases to pre-access regression checks. An unconditional production shutdown would provide simpler immediate containment.

**Breaches A and C.** B remains intact in this frozen snapshot. These are supported API/CLI/recovery invocations using a pre-existing symlink; **no concurrent attacker or TOCTOU race is required**.

**ADVFL14C-02 — low — OPEN: Containment preflight consumes generator inputs and silently skips application**

Location: `tools/apply_lesson_depth.py:383`, `548–554`, `568`.

Exact code:

```python
paths = [cur, cur / "index.json", *map(Path, staged)]
```

```python
_refuse_production(curriculum_dir, record, paths)
...
return _apply_locked(paths, Path(curriculum_dir), record, questions)
```

Preflight exhausts a generator supplied as `paths`. Application then sees zero staged files.

Independent reproduction on identical external in-memory fixtures:

```python
apply((p for p in [staged]), fixture_curriculum, fixture_record, QUESTIONS)
```

The current version returned `[]`, left the lesson unchanged, and created `{"applied": []}`. Passing `[staged]` applied one revision.

I reconstructed the pre-containment source in memory and verified its SHA-256 against the r6 manifest. That version applied the same generator successfully, confirming this is a containment regression.

**Proposed fix:** materialize `paths` once at public API entry and reuse that collection for checking and application.

**No direct A/B/C breach** in the external fixture; this is a functional API regression.

| Condition | Confirmed (YES/NO) | Evidence |
|---|---|---|
| A. Production isolation | **NO** | C-01 reaches protected reads, the production lock, lesson replacement, a second ledger, and protected-file deletion through supported entry points. Thirty-eight independent negative probes rejected ordinary protected paths, links, indexed traversal and journal destinations, but missed the symlink-plus-`..` form. |
| B. Evidence integrity | **YES** | All **1,978** snapshot manifest entries matched, including the final recheck. All ten lessons and the ledger match r6. Independent replay reproduced **41/41 before and after hashes**, retaining historical review entries; all six embedded definition records match their standalone records. Row identities, staged hashes and per-objective chains passed. All ten lessons remain `agent_draft`, with verification false and AI-written/not-human-verified caveats. All **541** baseline hashes and its tree digest match. |
| C. Risk containment | **NO** | C-01 exposes approved content and authoritative evidence while the restriction is nominally active, including the U-01 split-ledger outcome. Learner paths load the affected curriculum. Source and AST inspection found no production import or invocation of this tool; its registry entry in `content_versions.py` is only a string. That separation does not prevent the reproduced authoring bypass. |

Against the r6 manifest, **no `src/` file changed**: lessons, questions, PBQs, reveal-gate and web code are unchanged. Existing `docs/completion/codex/` evidence also matches. Existing FL-14 differences are confined to the containment documentation and progress record; containment gate logs were added. Their recorded outcomes agree with the baseline, but passing logs do not establish isolation.

Concurrent path swaps between checks and operations remain a separate TOCTOU limitation, outside the documented supported single-operator use. C-01 does not depend on that limitation.

The re-enabling condition is explicit in `docs/completion/fl14/corrections-r6.md`: both findings resolved and independently verified, plus an owner decision. Code contains an unconditional path guard and no runtime re-enable switch; it does not validate resolution, review or owner evidence. Its intended operational enforcement is defeated by C-01.

Pre-existing findings, excluded from the new counts: **ADVFL14U-01 — medium — still OPEN; ADVFL14U-02 — medium — still OPEN.**

Open new findings: **critical 0 | high 1 | medium 0 | low 1**.

**Containment verdict: NOT CONFIRMED (A, C)**
"""External benchmark log (QUEUED #2 "external benchmarking"; GitHub issue #2; docs/readiness-tracker.md).

The learner records the RESULT of a third-party practice exam (provider name, date taken, total score, optional
per-domain scores, a short note). Nothing else is stored: no question, option, answer or explanation text, so no
commercial question content ever enters this project. The engine never grades, verifies or calibrates these numbers;
the Readiness Tracker only shows them next to its own domain estimates, labelled as an uncalibrated comparison.

Storage: a NEW file `external_benchmarks.json` in the learner data dir (history.data_dir(), SPE_DATA_DIR aware). It
never touches study, PBQ, mock, ledger or session files. Appends follow the engine's writer rules:
  * the shared advisory lock (history.locked) and a re-read of the file immediately before the write, so a
    concurrent append is never lost;
  * idempotent on benchmark_id (a double submit stores one record);
  * atomic replace (unique O_EXCL temp file, fsync, os.replace) that keeps the existing file's permission bits
    (history.atomic_write_text(preserve_mode=True)); a new file is private (0600);
  * a malformed file raises history.HistoryFormatError and is left untouched (nothing is written).
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from security_plus_engine import history

FILE_NAME = "external_benchmarks.json"
RECORD_TYPE = "external_benchmark"
SCHEMA_VERSION = 1
MAX_PROVIDER = 80
MAX_NOTES = 500
FIELDS = ("record_type", "schema_version", "benchmark_id", "provider", "taken_on", "score_percent", "score_raw",
          "domains", "notes", "recorded_at")
UNCALIBRATED_NOTE = ("Uncalibrated comparison: third-party practice exams use different questions, difficulty and "
                     "scoring, and the engine does not verify the numbers you enter. A difference between a recorded "
                     "score and an engine estimate is not a measurement error of either, and neither is a CompTIA "
                     "score or a pass prediction.")
CONTENT_NOTE = ("Record scores only. Do not copy questions, answer options or explanations from the provider into "
                "the notes (copyrighted content never enters this project).")


class BenchmarkError(ValueError):
    """An invalid benchmark entry; nothing was written."""


def benchmark_path(directory=None) -> Path:
    return (Path(directory) if directory is not None else history.data_dir()) / FILE_NAME


def domain_ids() -> list[str]:
    from security_plus_engine import mock_exam
    return sorted(mock_exam.load_profile()["published_facts"]["domain_weights"])


def _number(value, what):
    if isinstance(value, bool):
        raise BenchmarkError(f"{what} must be a number.")
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip().rstrip("%"))
    except ValueError:
        raise BenchmarkError(f"{what} {value!r} is not a number.") from None


SCALED_MAX = 900  # CompTIA scaled scores run 100-900
MAX_RAW_ITEMS = 200  # no practice set is longer; a larger denominator is not a raw question count


def parse_score(value, what="Score"):
    """A percentage (0-100, '78' or '78%') or 'correct/total' ('70/90'). Returns (percent, raw or None). A scaled
    score such as 750 is rejected: record the percentage of questions answered correctly instead."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise BenchmarkError(f"{what} is required.")
    if isinstance(value, str) and "/" in value:
        left, _, right = value.partition("/")
        try:
            correct, total = int(left.strip()), int(right.strip())
        except ValueError:
            raise BenchmarkError(f"{what} {value!r} must look like 70/90 (whole numbers).") from None
        if total <= 0 or not 0 <= correct <= total:
            raise BenchmarkError(f"{what} {value!r}: need 0 <= correct <= total and total > 0.")
        if total == SCALED_MAX or total > MAX_RAW_ITEMS:
            # MODES9-03: x/900 is CompTIA's scaled score (100-900), not questions correct out of questions asked
            raise BenchmarkError(f"{what} {value!r} looks like a scaled score (out of {SCALED_MAX}), not questions "
                                 f"correct out of questions asked (at most {MAX_RAW_ITEMS}): enter the percent correct "
                                 "or correct/total such as 70/90.")
        return round(100 * correct / total, 1), {"correct": correct, "total": total}
    pct = _number(value, what)
    if pct != pct or not 0 <= pct <= 100:  # NaN or outside 0..100
        raise BenchmarkError(f"{what} {value!r} must be a percentage between 0 and 100 (enter the percent correct, "
                             "not a scaled score).")
    return round(pct, 1), None


def _domain_key(raw, known):
    key = str(raw).strip()
    if re.fullmatch(r"[1-9]", key):
        key += ".0"
    if key not in known:
        raise BenchmarkError(f"Unknown domain {raw!r}; use one of {', '.join(known)}.")
    return key


def parse_domain_scores(items, known=None) -> dict:
    """{domain: percent} from a dict or from 'D=SCORE' strings ('1.0=80', '3=12/15')."""
    known = list(known or domain_ids())
    out = {}
    if isinstance(items, dict):
        pairs = list(items.items())
    else:
        pairs = []
        for item in items or ():
            if not isinstance(item, str) or "=" not in item:
                raise BenchmarkError(f"Domain score {item!r} must look like 1.0=80 or 3=12/15.")
            k, _, v = item.partition("=")
            pairs.append((k, v))
    for k, v in pairs:
        if v is None or (isinstance(v, str) and not v.strip()):
            continue  # not recorded
        key = _domain_key(k, known)
        if key in out:
            raise BenchmarkError(f"Domain {key} is given twice.")
        out[key] = parse_score(v, f"Domain {key} score")[0]
    return dict(sorted(out.items()))


def _text(value, what, limit, required):
    text = "" if value is None else str(value).strip()
    if required and not text:
        raise BenchmarkError(f"{what} is required.")
    if len(text) > limit:
        raise BenchmarkError(f"{what} is longer than {limit} characters.")
    if any(ord(c) < 32 and c not in "\n\t" for c in text):
        raise BenchmarkError(f"{what} contains control characters.")
    return text


def make_record(provider, taken_on, score, domains=None, notes=None, *, now=None, benchmark_id=None) -> dict:
    """Validate the inputs and build one record (only the FIELDS above; nothing else is ever stored)."""
    now = now or datetime.now(timezone.utc)
    provider = _text(provider, "Provider", MAX_PROVIDER, True)
    if "\n" in provider:
        raise BenchmarkError("Provider must be one line.")
    if isinstance(taken_on, datetime):
        taken_on = taken_on.date()
    if not isinstance(taken_on, date):
        try:
            taken_on = date.fromisoformat(str(taken_on).strip())
        except ValueError:
            raise BenchmarkError(f"Date {taken_on!r} is not a valid YYYY-MM-DD date.") from None
    if taken_on > now.astimezone(timezone.utc).date():
        raise BenchmarkError(f"Date {taken_on.isoformat()} is in the future.")
    percent, raw = parse_score(score)
    record = {"record_type": RECORD_TYPE, "schema_version": SCHEMA_VERSION,
              "benchmark_id": benchmark_id or f"bm-{uuid.uuid4().hex}", "provider": provider,
              "taken_on": taken_on.isoformat(), "score_percent": percent, "score_raw": raw,
              "domains": parse_domain_scores(domains or {}), "notes": _text(notes, "Notes", MAX_NOTES, False),
              "recorded_at": now.isoformat()}
    problems = validate_record(record)
    if problems:
        raise BenchmarkError("; ".join(problems))
    return record


def validate_record(r, known=None) -> list[str]:
    """Problems with one stored record ([] when usable)."""
    if not isinstance(r, dict):
        return ["not an object"]
    known = set(known or domain_ids())
    problems = []
    if r.get("record_type") != RECORD_TYPE or r.get("schema_version") != SCHEMA_VERSION:
        problems.append("unknown record type or schema version")
    if not isinstance(r.get("benchmark_id"), str) or not r["benchmark_id"]:
        problems.append("missing benchmark_id")
    if not isinstance(r.get("provider"), str) or not r["provider"].strip() or len(r["provider"]) > MAX_PROVIDER:
        problems.append("invalid provider")
    try:
        date.fromisoformat(r.get("taken_on"))
    except (TypeError, ValueError):
        problems.append("invalid taken_on date")

    def pct_ok(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 100
    if not pct_ok(r.get("score_percent")):
        problems.append("invalid score_percent")
    raw = r.get("score_raw")
    if raw is not None and not (isinstance(raw, dict) and all(type(raw.get(k)) is int for k in ("correct", "total"))
                                and 0 <= raw["correct"] <= raw["total"] and raw["total"] > 0):
        problems.append("invalid score_raw")
    elif raw is not None and (raw["total"] == SCALED_MAX or raw["total"] > MAX_RAW_ITEMS):
        # MODES10-03: the MODES9-03 parse_score rule applied to STORED rows too (a pre-MODES9-03 writer stored x/900
        # scaled scores as raw counts); such a row is counted as invalid, never shown as percent correct
        problems.append("score_raw looks like a scaled score")
    doms = r.get("domains")
    if not isinstance(doms, dict) or any(k not in known or not pct_ok(v) for k, v in doms.items()):
        problems.append("invalid domains")
    if not isinstance(r.get("notes", ""), str) or len(r.get("notes", "")) > MAX_NOTES:
        problems.append("invalid notes")
    extra = set(r) - set(FIELDS)
    if extra:
        problems.append("unexpected fields: " + ", ".join(sorted(extra)))
    return problems


def append_benchmark(record, path=None):
    """Append one validated record exactly once (idempotent on benchmark_id). Returns (record, created)."""
    problems = validate_record(record)
    if problems:
        raise BenchmarkError("; ".join(problems))
    path = Path(path) if path is not None else benchmark_path()
    with history.locked(path):
        current = history.load_history(path)  # malformed -> HistoryFormatError, nothing written
        for existing in current:
            if existing.get("benchmark_id") == record["benchmark_id"]:
                return existing, False
        history.atomic_write_text(path, json.dumps(current + [record], indent=2), prefix=".external_benchmarks_",
                                  preserve_mode=True)
    return record, True


def load_benchmarks(path=None) -> dict:
    """{"records": valid records sorted by date, "invalid": count of unusable rows}. A missing file is empty; a
    malformed file raises history.HistoryFormatError (left untouched)."""
    path = Path(path) if path is not None else benchmark_path()
    rows = history.load_history(path)
    known = domain_ids()
    good = [r for r in rows if not validate_record(r, known)]
    good.sort(key=lambda r: (r["taken_on"], r["recorded_at"] if isinstance(r.get("recorded_at"), str) else "",
                             r["benchmark_id"]))
    return {"records": good, "invalid": len(rows) - len(good), "path": str(path)}

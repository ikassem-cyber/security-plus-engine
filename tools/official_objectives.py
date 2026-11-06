"""Rebuild the official SY0-701 v5.0 objective outline from the PDF layout.

Uses tools/pdf_text.py (standard library only). The level comes from the
bullet's indentation within its column (0, ~9, ~18-21, ~29 pt => levels 1-4),
not from the glyph: the PDF sometimes draws 'o' at level-2 indentation. Each
objective block is read column by column (three columns, left to right). Lines
without a marker continue the previous item, including wraps into the next
column; a line ending in '-' or '/' is joined without a space.

Usage:
  python -I tools/official_objectives.py FILE.pdf > docs/sources/sy0-701-v5-objectives.tsv

The PDF's SHA-256 must match the value recorded in sy0_701_coverage.json;
otherwise the script stops, so a different document is never silently audited.
"""
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf_text import extract  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MARKERS = {"•", "-", "o", "°"}
COLUMN_STARTS = (220, 400)
COLUMN_BASES = (54.0, 232.0, 410.0)  # x of level-1 bullets in each column


def level_for(column, marker_x):
    offset = marker_x - COLUMN_BASES[column]
    return 1 if offset < 4 else 2 if offset < 13 else 3 if offset < 25 else 4
TITLE_TOLERANCE = 8  # an objective title's first line sits up to ~2pt above its number
FIRST_PAGE, LAST_PAGE = 4, 16


def rows_by_line(runs):
    """Group runs into (page, column, y) lines: marker, marker x and text."""
    lines = {}
    for page, x, y, text in runs:
        if y < 40 or y > 700:  # page header/footer
            continue
        column = sum(x >= start for start in COLUMN_STARTS)
        key = (page, column, round(y))
        line = lines.setdefault(key, {"marker": None, "marker_x": None, "parts": [], "x": x})
        stripped = text.strip()
        fused = re.match(r"([•o°-])\s+(\S.*)", stripped)  # marker and text in one run
        if stripped in MARKERS and line["marker"] is None and not line["parts"]:
            line["marker"], line["marker_x"] = stripped, x
        elif fused and line["marker"] is None and not line["parts"]:
            line["marker"], line["marker_x"] = fused.group(1), x
            line["parts"].append((x + 0.1, fused.group(2)))
        else:
            line["parts"].append((x, text))
            line["x"] = min(line["x"], x)
    return lines


def parse(runs):
    headings = sorted(((p, y, t.strip()) for p, x, y, t in runs if x < 50 and re.fullmatch(r"[1-5]\.\d", t.strip())),
                      key=lambda h: (h[0], -h[1]))
    lines = rows_by_line(runs)
    # Pages that open a new domain carry a (possibly two-line) domain heading above the first
    # objective; nothing above that objective belongs to an earlier objective.
    domain_pages = {p for p, x, y, t in runs if 40 < x < 100 and re.match(r"[1-5]\.0 ", t.strip())}
    first_heading = {}
    for hp, hy, _ in headings:
        first_heading.setdefault(hp, hy)
    for key in [k for k in lines if k[0] in domain_pages and k[2] > first_heading.get(k[0], 1e9) + TITLE_TOLERANCE]:
        del lines[key]
    # Marker-only rows: level-3 'o' glyphs sit ~2.3pt above their text; attach to the nearest text row.
    for key in [k for k, v in lines.items() if v["marker"] and not v["parts"]]:
        page, column, y = key
        target = next(((page, column, y + d) for d in (-2, -3, -1, 1, 2, 3)
                       if (page, column, y + d) in lines and lines[(page, column, y + d)]["parts"]
                       and lines[(page, column, y + d)]["marker"] is None), None)
        if target:
            lines[target]["marker"], lines[target]["marker_x"] = lines[key]["marker"], lines[key]["marker_x"]
            del lines[key]
    items = []
    titles = {}

    def block_of(page, y):
        owner = None
        for hp, hy, oid in headings:
            if (hp, -hy) <= (page, -y + TITLE_TOLERANCE):
                owner = oid
        return owner

    ordered = sorted(lines.items(), key=lambda kv: (kv[0][0], block_rank(kv[0], headings), kv[0][1], -kv[0][2]))
    for (page, column, y), line in ordered:
        text = re.sub(r"\s+", " ", "".join(t for _, t in sorted(line["parts"]))).strip()
        if not text:
            continue
        oid = block_of(page, y)
        if oid is None or re.fullmatch(r"[1-5]\.0 .*", text) or re.fullmatch(r"[1-5]\.\d", text):
            continue
        if line["marker"] is None:
            if items and items[-1]["objective_id"] == oid and titles.get(oid, {}).get("closed"):
                joiner = "" if items[-1]["text"].endswith(("-", "/")) else " "
                items[-1]["text"] = (items[-1]["text"] + joiner + text).strip()
                items[-1]["wrapped"] = True
            else:
                entry = titles.setdefault(oid, {"text": "", "closed": False})
                entry["text"] = (entry["text"] + " " + text).strip()
            continue
        titles.setdefault(oid, {"text": "", "closed": True})["closed"] = True
        items.append({"objective_id": oid, "level": level_for(column, line["marker_x"]), "text": text,
                      "page": page, "wrapped": False})
    return items, {oid: t["text"] for oid, t in titles.items()}


def block_rank(key, headings):
    """Sort lines so each objective's block is contiguous: by owning heading, then column."""
    page, _, y = key
    rank = -1
    for index, (hp, hy, _) in enumerate(headings):
        if (hp, -hy) <= (page, -y + TITLE_TOLERANCE):
            rank = index
    return rank


def outline(items):
    """Attach the full ancestor path to each item."""
    stack = []
    for item in items:
        level = item["level"]
        stack = stack[:level - 1]
        stack.append(item["text"])
        item["path"] = " / ".join(stack)
    return items


def main(argv):
    path = argv[1]
    expected = json.loads((ROOT / "src/security_plus_engine/data/sy0_701_coverage.json").read_text())["source"]["sha256"]
    actual = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"PDF SHA-256 {actual} does not match recorded {expected}; refusing to audit a different document.")
    items, titles = parse(extract(path, FIRST_PAGE, LAST_PAGE))
    outline(items)
    print("objective_id\titem_no\tlevel\tpage\tpath\ttext")
    counts = {}
    for item in items:
        counts[item["objective_id"]] = counts.get(item["objective_id"], 0) + 1
        print(f"{item['objective_id']}\t{counts[item['objective_id']]}\t{item['level']}\t{item['page']}\t{item['path']}\t{item['text']}")
    print(json.dumps(titles), file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)

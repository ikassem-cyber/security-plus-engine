"""Minimal standard-library PDF text extractor for the official objectives PDF.

Read-only and deliberately small: it parses uncompressed object syntax,
FlateDecode (optionally after ASCII85Decode) streams, ToUnicode CMaps and the basic text operators, then groups
glyph runs into lines by page and vertical position. It supports only what the
PDFs used here need: classic and compressed object streams, no encryption.
The input is treated as untrusted data; nothing in it is executed.

Usage: python -I tools/pdf_text.py FILE.pdf [--pages 4-16] > out.txt
Each output line: page<TAB>x<TAB>y<TAB>text
"""
import base64
import re
import sys
import zlib

OBJ_RE = re.compile(rb"(\d+)\s+(\d+)\s+obj(.*?)endobj", re.S)
REF_RE = re.compile(rb"(\d+)\s+\d+\s+R")


def load_objects(data):
    objects = {}
    for match in OBJ_RE.finditer(data):
        body = match.group(3)
        stream = None
        start = body.find(b"stream")
        if start != -1 and body.rfind(b"endstream") > start:
            head = body[:start]
            raw = body[start + 6:body.rfind(b"endstream")]
            raw = raw[2:] if raw.startswith(b"\r\n") else raw[1:] if raw[:1] in (b"\r", b"\n") else raw
            length = re.search(rb"/Length\s+(\d+)(\s+\d+\s+R)?", head)
            if length and not length.group(2):
                raw = raw[:int(length.group(1))]
            if b"/ASCII85Decode" in head:
                text = raw.strip()
                text = text[2:] if text.startswith(b"<~") else text
                text = text[:text.index(b"~>")] if b"~>" in text else text  # PDF EOD marker
                raw = base64.a85decode(text, ignorechars=b" \t\n\r\x0b")
            if b"/FlateDecode" in head:
                raw = zlib.decompressobj().decompress(raw)
            stream = raw
            body = head
        objects[int(match.group(1))] = (body, stream)
    # Compressed object streams (PDF 1.5+): "num offset" pairs, then objects from /First.
    for body, stream in list(objects.values()):
        if stream is None or not re.search(rb"/Type\s*/ObjStm", body):
            continue
        count = int(re.search(rb"/N\s+(\d+)", body).group(1))
        first = int(re.search(rb"/First\s+(\d+)", body).group(1))
        numbers = [int(v) for v in stream[:first].split()]
        pairs = list(zip(numbers[0::2], numbers[1::2]))[:count]
        for index, (number, offset) in enumerate(pairs):
            end = first + pairs[index + 1][1] if index + 1 < len(pairs) else len(stream)
            objects.setdefault(number, (stream[first + offset:end], None))
    return objects


def resolve(objects, value):
    ref = REF_RE.fullmatch(value.strip())
    return objects[int(ref.group(1))][0] if ref else value


def dict_entry(body, key):
    """Return the raw value text for /key in a dictionary (reference, name or nested dict)."""
    match = re.search(rb"/" + key + rb"\s*(\d+\s+\d+\s+R|<<|/\w+|\[)", body)
    if not match:
        return None
    if match.group(1) == b"<<":
        depth, i = 0, match.start(1)
        while i < len(body):
            if body[i:i + 2] == b"<<":
                depth += 1
                i += 2
                continue
            if body[i:i + 2] == b">>":
                depth -= 1
                i += 2
                if depth == 0:
                    return body[match.start(1):i]
                continue
            i += 1
    if match.group(1) == b"[":
        return body[match.start(1):body.index(b"]", match.start(1)) + 1]
    return match.group(1)


def parse_cmap(data):
    mapping, widths = {}, set()
    for block in re.findall(rb"begincodespacerange(.*?)endcodespacerange", data, re.S):
        for low in re.findall(rb"<([0-9A-Fa-f]+)>\s*<[0-9A-Fa-f]+>", block):
            widths.add(len(low) // 2)

    def text(hexstr):
        raw = bytes.fromhex(hexstr.decode())
        return raw.decode("utf-16-be", "replace")

    for block in re.findall(rb"beginbfchar(.*?)endbfchar", data, re.S):
        for src, dst in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            mapping[bytes.fromhex(src.decode())] = text(dst)
    for block in re.findall(rb"beginbfrange(.*?)endbfrange", data, re.S):
        for low, high, dst in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]+>|\[[^\]]*\])", block):
            lo, hi = int(low, 16), int(high, 16)
            size = len(low) // 2
            if dst.startswith(b"["):
                targets = re.findall(rb"<([0-9A-Fa-f]+)>", dst)
                for offset, target in enumerate(targets):
                    mapping[(lo + offset).to_bytes(size, "big")] = text(target)
            else:
                base = int(dst[1:-1], 16)
                width = len(dst[1:-1]) // 2
                for offset in range(hi - lo + 1):
                    mapping[(lo + offset).to_bytes(size, "big")] = (base + offset).to_bytes(width, "big").decode("utf-16-be", "replace")
    return mapping, (max(widths) if widths else 1)


def fonts_for(objects, resources_body):
    fonts = {}
    font_dict = dict_entry(resources_body, b"Font")
    if font_dict is None:
        return fonts
    font_dict = resolve(objects, font_dict)
    for name, ref in re.findall(rb"/([\w.+-]+)\s+(\d+\s+\d+\s+R)", font_dict):
        body = resolve(objects, ref)
        to_unicode = dict_entry(body, b"ToUnicode")
        if to_unicode is not None and REF_RE.fullmatch(to_unicode):
            mapping, width = parse_cmap(objects[int(REF_RE.fullmatch(to_unicode).group(1))][1])
            # Simple (non-Type0) fonts always use 1-byte codes, whatever the CMap codespace says.
            fonts[name] = (mapping, width if re.search(rb"/Subtype\s*/Type0", body) else 1)
        else:
            fonts[name] = (None, 1)  # simple font: treat bytes as Latin-1
    return fonts


TOKEN_RE = re.compile(rb"\((?:\\.|[^\\)])*\)|<[0-9A-Fa-f\s]*>|\[|\]|/[^\s/\[\]()<>]+|[-+]?\d*\.?\d+|[A-Za-z'\"*]+", re.S)


def literal(token):
    body = token[1:-1]
    out, i = bytearray(), 0
    escapes = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
    while i < len(body):
        c = body[i:i + 1]
        if c == b"\\":
            n = body[i + 1:i + 2]
            if n in escapes:
                out += escapes[n]
                i += 2
            elif n.isdigit():
                octal = re.match(rb"[0-7]{1,3}", body[i + 1:i + 4]).group()
                out.append(int(octal, 8) & 0xFF)
                i += 1 + len(octal)
            else:
                out += n
                i += 2
        else:
            out += c
            i += 1
    return bytes(out)


def decode(raw, font):
    mapping, width = font
    if mapping is None:
        return raw.decode("latin-1")
    out = []
    for i in range(0, len(raw), width):
        code = raw[i:i + width]
        out.append(mapping.get(code, code.decode("latin-1") if width == 1 else ""))
    return "".join(out)


def run_content(objects, content, resources_body, runs, page):
    fonts = fonts_for(objects, resources_body)
    font = (None, 1)
    tm = [1, 0, 0, 1, 0, 0]
    line = [1, 0, 0, 1, 0, 0]
    leading = 0
    stack = []
    for token in TOKEN_RE.findall(content):
        if token[:1] in b"(<[/" or re.fullmatch(rb"[-+]?\d*\.?\d+", token) or token == b"]":
            stack.append(token)
            continue
        op = token
        if op == b"BT":
            tm, line = [1, 0, 0, 1, 0, 0], [1, 0, 0, 1, 0, 0]
        elif op == b"Tf" and len(stack) >= 2:
            font = fonts.get(stack[-2][1:], (None, 1))
        elif op == b"TL" and stack:
            leading = float(stack[-1])
        elif op in (b"Td", b"TD") and len(stack) >= 2:
            tx, ty = float(stack[-2]), float(stack[-1])
            if op == b"TD":
                leading = -ty
            line = [line[0], line[1], line[2], line[3], line[4] + tx * line[0] + ty * line[2], line[5] + tx * line[1] + ty * line[3]]
            tm = list(line)
        elif op == b"Tm" and len(stack) >= 6:
            line = [float(v) for v in stack[-6:]]
            tm = list(line)
        elif op in (b"T*", b"'", b'"'):
            line = [line[0], line[1], line[2], line[3], line[4] - leading * line[2], line[5] - leading * line[3]]
            tm = list(line)
        if op in (b"Tj", b"'", b'"', b"TJ"):
            pieces = []
            if op == b"TJ":
                items = stack[stack.index(b"[") + 1:] if b"[" in stack else stack
                for item in items:
                    if item.startswith(b"("):
                        pieces.append(decode(literal(item), font))
                    elif item.startswith(b"<"):
                        pieces.append(decode(bytes.fromhex(re.sub(rb"\s", b"", item[1:-1]).decode()), font))
                    elif item != b"]" and float(item) < -250:
                        pieces.append(" ")
            elif stack:
                item = stack[-1]
                raw = literal(item) if item.startswith(b"(") else bytes.fromhex(re.sub(rb"\s", b"", item[1:-1]).decode())
                pieces.append(decode(raw, font))
            text = "".join(pieces)
            if text.strip():
                runs.append((page, round(tm[4], 1), round(tm[5], 1), text))
        elif op == b"Do" and stack:
            xobjects = dict_entry(resources_body, b"XObject")
            if xobjects is not None:
                ref = re.search(rb"/" + re.escape(stack[-1][1:]) + rb"\s+(\d+)\s+\d+\s+R", resolve(objects, xobjects))
                if ref:
                    body, stream = objects[int(ref.group(1))]
                    if b"/Form" in body and stream:
                        inner = dict_entry(body, b"Resources")
                        run_content(objects, stream, resolve(objects, inner) if inner else b"", runs, page)
        stack = []


def page_order(objects):
    catalog = next(body for body, _ in objects.values() if re.search(rb"/Type\s*/Catalog", body))
    root = int(REF_RE.search(dict_entry(catalog, b"Pages")).group(1))
    order = []

    def walk(number):
        body = objects[number][0]
        if re.search(rb"/Type\s*/Pages\b", body):
            kids = dict_entry(body, b"Kids")
            for ref in REF_RE.findall(kids):
                walk(int(ref))
        else:
            order.append(number)
    walk(root)
    return order


def extract(path, first=1, last=None):
    with open(path, "rb") as handle:
        objects = load_objects(handle.read())
    runs = []
    for page, number in enumerate(page_order(objects), start=1):
        if page < first or (last and page > last):
            continue
        body = objects[number][0]
        resources = dict_entry(body, b"Resources")
        resources = resolve(objects, resources) if resources else b""
        contents = dict_entry(body, b"Contents")
        refs = REF_RE.findall(contents) if contents else []
        content = b"\n".join(objects[int(r)][1] or b"" for r in refs)
        run_content(objects, content, resources, runs, page)
    return runs


def main(argv):
    path = argv[1]
    first, last = 1, None
    if "--pages" in argv:
        span = argv[argv.index("--pages") + 1].split("-")
        first, last = int(span[0]), int(span[-1])
    for page, x, y, text in extract(path, first, last):
        print(f"{page}\t{x}\t{y}\t{text}")


if __name__ == "__main__":
    main(sys.argv)

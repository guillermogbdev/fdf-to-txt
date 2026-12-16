#!/usr/bin/env python3
"""Convert a plain .txt comment dump into an Acrobat-grade .fdf file.

Usage:
    txt2fdf input.txt [output.fdf] [--pdf target.pdf]
"""

import argparse
import re
import sys
import uuid
from pathlib import Path

PAGE_RE = re.compile(r"^={3,}\s*(?:Page\s+(\d+)|Unknown\s+Page)\b.*={3,}\s*$", re.IGNORECASE)

# Match "[Author - DD/MM/YYYY HH:MM] (Subj) {meta}" with optional timestamp, subject, and metadata block.
HEADER_RE = re.compile(
    r"^\[(?P<inner>[^\]]*)\](?:\s*\((?P<subj>[^)]*)\))?(?:\s*\{(?P<meta>[^}]*)\})?\s*$"
)
DATE_SPLIT_RE = re.compile(
    r"^(?P<author>.*?)\s*-\s*(?P<date>\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}|D:\d+.*)$"
)
DMY_RE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})\s+(\d{2}):(\d{2})$")

MOJIBAKE_RE = re.compile(r"^(?:\xfe\xff|þÿ)\s*")


def repair_utf16_mojibake(text: str) -> str:
    """Recover clean text if /Contents came from a UTF-16BE FDF decoded as Latin-1."""
    if not MOJIBAKE_RE.match(text):
        return text

    stripped = MOJIBAKE_RE.sub("", text)
    if "\x00" in stripped:
        raw = stripped.encode("latin-1", errors="ignore")
        if len(raw) % 2 == 1:
            raw += b"\x00"
        return raw.decode("utf-16-be", errors="replace").replace("\x00", "")

    fixed_lines = []
    for line in stripped.splitlines():
        line = line.strip()
        words = re.split(r" {2,}", line)
        rebuilt_words = [re.sub(r"(?<! ) (?! )", "", w) for w in words]
        joined = " ".join(rebuilt_words).replace('"H', "≈")
        fixed_lines.append(joined)
    return "\n".join(fixed_lines)

_TYPOGRAPHIC_TO_CP1252_BYTE: dict[int, str] = {}


def encode_pdf_string(text: str) -> bytes:
    """Encode a Python str as a PDF literal string '(...)' preserving Unicode."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").translate(_TYPOGRAPHIC_TO_CP1252_BYTE)
    pdf_text = normalized.replace("\n", "\r")

    try:
        raw = pdf_text.encode("ascii")
        out = bytearray(b"(")
        for b in raw:
            if b in (0x5C, 0x28, 0x29):
                out.append(0x5C)
                out.append(b)
            elif b == 0x0D:
                out.extend(b"\\r")
            elif b == 0x09:
                out.extend(b"\\t")
            elif b == 0x08:
                out.extend(b"\\b")
            elif b == 0x0C:
                out.extend(b"\\f")
            elif b < 0x20:
                out.extend(f"\\{b:03o}".encode("ascii"))
            else:
                out.append(b)
        out.append(0x29)
        return bytes(out)
    except UnicodeEncodeError:
        utf16_body = pdf_text.encode("utf-16-be")
        out = bytearray(b"(\xfe\xff")
        for i in range(0, len(utf16_body), 2):
            hi = utf16_body[i]
            lo = utf16_body[i + 1]
            if hi == 0x00 and lo in (0x5C, 0x28, 0x29):
                out.extend(bytes((0x00, 0x5C, 0x00, lo)))
            else:
                out.extend(bytes((hi, lo)))
        out.append(0x29)
        return bytes(out)



def encode_pdf_string(text: str) -> bytes:
    """Encode a Python str as a PDF literal string '(...)' in raw bytes."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").translate(_TYPOGRAPHIC_TO_CP1252_BYTE)

    try:
        raw = normalized.replace("\n", "\r").encode("latin-1")
        out = bytearray(b"(")
        for b in raw:
            if b == 0x5C:
                out.extend(b"\\\\")
            elif b == 0x28:
                out.extend(b"\\(")
            elif b == 0x29:
                out.extend(b"\\)")
            elif b == 0x0D:
                out.extend(b"\\r")
            elif b == 0x0A:
                out.extend(b"\\n")
            elif b == 0x09:
                out.extend(b"\\t")
            elif b == 0x08:
                out.extend(b"\\b")
            elif b == 0x0C:
                out.extend(b"\\f")
            elif b < 0x20 or b >= 0x7F:
                out.extend(f"\\{b:03o}".encode("ascii"))
            else:
                out.append(b)
        out.append(0x29)
        return bytes(out)
    except UnicodeEncodeError:
        utf16_body = normalized.replace("\n", "\r").encode("utf-16-be")
        out = bytearray(b"(\xfe\xff")
        for i in range(0, len(utf16_body), 2):
            hi = utf16_body[i]
            lo = utf16_body[i + 1]
            if hi == 0x00 and lo == 0x5C:
                out.extend(b"\x00\x5c\x00\x5c")
            else:
                out.extend(bytes((hi, lo)))
        out.append(0x29)
        return bytes(out)


def to_pdf_date(raw_date: str) -> str:
    """Convert 'DD/MM/YYYY HH:MM' back into PDF date syntax 'D:YYYYMMDDHHMMSS'."""
    raw_date = raw_date.strip()
    if not raw_date or raw_date.startswith("D:"):
        return raw_date
    m = DMY_RE.match(raw_date)
    if not m:
        return raw_date
    d, mo, y, h, mi = m.groups()
    return f"D:{y}{mo}{d}{h}{mi}00"


def parse_meta_tag(meta_str: str) -> dict[str, str]:
    """Parse '{key=val; key2=val2}' metadata dictionary from header line."""
    meta: dict[str, str] = {}
    if not meta_str:
        return meta
    for chunk in meta_str.split(";"):
        chunk = chunk.strip()
        if "=" in chunk:
            k, v = chunk.split("=", 1)
            meta[k.strip().lower()] = v.strip()
    return meta


def parse_header_line(line: str, after_break: bool) -> tuple[str, str, str, dict[str, str]] | None:
    """Parse an annotation header line; returns (author, created, subj, meta) or None."""
    m = HEADER_RE.match(line)
    if not m:
        return None

    inner = m.group("inner").strip()
    subj = (m.group("subj") or "").strip()
    meta = parse_meta_tag(m.group("meta") or "")

    dm = DATE_SPLIT_RE.match(inner)
    if dm:
        return dm.group("author").strip(), to_pdf_date(dm.group("date")), subj, meta

    if after_break:
        return inner, "", subj, meta
    return None


def parse_txt(text: str) -> list[dict]:
    """Parse plain-text annotation dump into a list of annotation dicts."""
    raw_lines = text.splitlines()
    page_numbers = [
        int(m.group(1))
        for line in raw_lines
        if (m := PAGE_RE.match(line.strip())) is not None and m.group(1) is not None
    ]
    zero_based = 0 in page_numbers

    annotations = []
    current_page = 0
    current = None
    body_lines = []
    after_break = True

    def flush() -> None:
        nonlocal current, body_lines
        if current is not None:
            raw_body = "\n".join(body_lines).strip()
            current["text"] = repair_utf16_mojibake(raw_body)
            annotations.append(current)
            current = None
            body_lines = []

    for line in raw_lines:
        pm = PAGE_RE.match(line.strip())
        if pm:
            flush()
            if pm.group(1) is not None:
                page_num = int(pm.group(1))
                current_page = page_num if zero_based else max(0, page_num - 1)
            else:
                current_page = 0
            after_break = True
            continue

        parsed = parse_header_line(line.strip(), after_break)
        if parsed is not None:
            flush()
            author, created, subj, meta = parsed
            current = {
                "page": current_page,
                "author": author,
                "created": created,
                "subj": subj,
                "meta": meta,
                "text": "",
            }
            body_lines = []
            after_break = False
            continue

        if current is not None:
            body_lines.append(line)
        after_break = (line.strip() == "")

    flush()
    return annotations


def build_fdf(annotations: list[dict], pdf_name: str | None = None) -> bytes:
    """Serialize annotations into an Acrobat-compatible ISO 32000-1 FDF 1.2 stream."""
    chunks: list[bytes] = [b"%FDF-1.2\n%\xe2\xe3\xcf\xd3\n"]

    annot_refs = " ".join(f"{i} 0 R" for i in range(2, 2 + 2 * len(annotations)))
    catalog = bytearray(b"1 0 obj\n<<\n/FDF<<\n")
    catalog.extend(f"/Annots[{annot_refs}]\n".encode("ascii"))
    if pdf_name:
        catalog.extend(b"/F" + encode_pdf_string(pdf_name) + b"\n")
        catalog.extend(b"/UF" + encode_pdf_string(pdf_name) + b"\n")
    catalog.extend(b">>/Type/Catalog>>\nendobj\n")
    chunks.append(bytes(catalog))

    page_counts: dict[int, int] = {}
    icon_size = 24.0
    step_y = 28.0
    start_x = 20.0
    start_y = 220.0

    for idx, annot in enumerate(annotations):
        text_obj_num = 2 + 2 * idx
        popup_obj_num = text_obj_num + 1

        page = annot["page"]
        meta = annot.get("meta", {})
        subtype = meta.get("subtype", "Text")

        if "rect" in meta:
            rect_str = meta["rect"]
            coords = [float(v) for v in rect_str.split()]
            x1, y1, x2, y2 = coords[0], coords[1], coords[2], coords[3]
        else:
            slot = page_counts.get(page, 0)
            page_counts[page] = slot + 1
            col = slot // 7
            row = slot % 7
            x1 = start_x + col * (icon_size + 6.0)
            y1 = max(10.0, start_y - row * step_y)
            x2 = x1 + icon_size
            y2 = y1 + icon_size
            rect_str = f"{x1:.2f} {y1:.2f} {x2:.2f} {y2:.2f}"

        color_str = meta.get("color", "0.588242 0.262741 0.988235")
        flags_str = meta.get("flags", "28")

        obj = bytearray(f"{text_obj_num} 0 obj\n<<\n".encode("ascii"))
        obj.extend(b"/Type /Annot\n")
        obj.extend(f"/Subtype /{subtype}\n".encode("ascii"))
        obj.extend(f"/Page {page}\n".encode("ascii"))
        obj.extend(f"/Rect[{rect_str}]\n".encode("ascii"))
        if "quads" in meta:
            obj.extend(f"/QuadPoints[{meta['quads']}]\n".encode("ascii"))
        obj.extend(f"/Popup {popup_obj_num} 0 R\n".encode("ascii"))
        obj.extend(f"/F {flags_str}\n".encode("ascii"))
        obj.extend(f"/C[{color_str}]\n".encode("ascii"))
        if "ca" in meta:
            obj.extend(f"/CA {meta['ca']}\n".encode("ascii"))
        if "it" in meta:
            obj.extend(f"/IT /{meta['it']}\n".encode("ascii"))
        if subtype == "Text":
            obj.extend(b"/Name /Comment\n/Open false\n")

        obj.extend(b"/NM" + encode_pdf_string(str(uuid.uuid4())) + b"\n")
        if annot["text"] or subtype == "Text":
            obj.extend(b"/Contents" + encode_pdf_string(annot["text"]) + b"\n")

        if annot["author"]:
            obj.extend(b"/T" + encode_pdf_string(annot["author"]) + b"\n")
        subj_label = annot["subj"] if annot["subj"] else "Sticky Note"
        obj.extend(b"/Subj" + encode_pdf_string(subj_label) + b"\n")
        if annot["created"]:
            date_bytes = encode_pdf_string(annot["created"])
            obj.extend(b"/CreationDate" + date_bytes + b"\n")
            obj.extend(b"/M" + date_bytes + b"\n")

        obj.extend(b">>\nendobj\n")
        chunks.append(bytes(obj))

        px1 = x2 + 12.0
        py1 = max(10.0, y1 - 80.0)
        px2 = px1 + 184.0
        py2 = py1 + 92.0
        popup = bytearray(f"{popup_obj_num} 0 obj\n<<\n".encode("ascii"))
        popup.extend(b"/Type /Annot\n/Subtype /Popup\n")
        popup.extend(f"/Page {page}\n/Parent {text_obj_num} 0 R\n".encode("ascii"))
        popup.extend(f"/Rect[{px1:.2f} {py1:.2f} {px2:.2f} {py2:.2f}]\n".encode("ascii"))
        popup.extend(b"/F 28\n/Open false\n>>\nendobj\n")
        chunks.append(bytes(popup))

    chunks.append(b"trailer\n<<\n/Root 1 0 R\n>>\n%%EOF\n")
    return b"".join(chunks)


def infer_pdf_name(in_path: Path) -> str | None:
    """If a matching .pdf exists beside the .txt (or without '_notas'/'notas_'), link it."""
    direct = in_path.with_suffix(".pdf")
    if direct.exists():
        return direct.name
    stem = re.sub(r"^(?:notas?_)|(?:_notas?)$", "", in_path.stem, flags=re.IGNORECASE)
    candidate = in_path.with_name(stem + ".pdf")
    if candidate.exists():
        return candidate.name
    return None


def validate_args_extensions(args: argparse.Namespace) -> None:
    if args.input.suffix.lower() != ".txt":
        print(f"Error: Expected a .txt input file, got '{args.input}'.", file=sys.stderr)
        sys.exit(1)

    if args.output is not None and args.output.suffix.lower() != ".fdf":
        print(f"Error: Expected a .fdf output file, got '{args.output}'.", file=sys.stderr)
        sys.exit(1)

    if args.pdf is not None and Path(args.pdf).suffix.lower() != ".pdf":
        print(f"Error: Expected a .pdf target filename, got '{args.pdf}'.", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="txt2fdf",
        description="Convert a plain-text comment dump into an Adobe Acrobat .fdf file.",
    )
    parser.add_argument("input", type=Path, help="Path to the input .txt file")
    parser.add_argument(
        "output",
        nargs="?",
        type=Path,
        help="Optional path to the output .fdf file (defaults to <input_name>.fdf in current directory)",
    )
    parser.add_argument(
        "--pdf",
        type=str,
        default=None,
        help="Optional target PDF filename to embed in the FDF /F and /UF keys",
    )
    args = parser.parse_args()

    validate_args_extensions(args)

    if not args.input.is_file():
        print(f"Error: File not found -> '{args.input}'", file=sys.stderr)
        sys.exit(1)

    out_path = args.output if args.output else Path.cwd() / f"{args.input.stem}.fdf"

    raw_text = args.input.read_text(encoding="utf-8-sig")
    annotations = parse_txt(raw_text)

    if not annotations:
        print("No annotations parsed from input text file.", file=sys.stderr)
        sys.exit(1)

    target_pdf = args.pdf if args.pdf else infer_pdf_name(args.input)
    fdf_bytes = build_fdf(annotations, pdf_name=target_pdf)
    out_path.write_bytes(fdf_bytes)
    print(f"Packed {len(annotations)} annotation(s) -> {out_path}")


if __name__ == "__main__":
    main()

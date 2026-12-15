#!/usr/bin/env python3
"""Extract comment annotations from an Adobe .fdf export into a plain .txt file.

Usage:
    fdf2txt input.fdf [output.txt]
"""

import argparse
import re
import sys
from pathlib import Path

# PDF literal-string escapes (Table 3 of the PDF spec).
# \r is normalized to \n for clean plain-text output.
ESCAPES = {
    'n': '\n',
    't': '\t',
    'b': '\b',
    'f': '\f',
    'r': '\n',
    '(': '(',
    ')': ')',
    '\\': '\\',
}

# Mapping for PDFDocEncoding bytes (0x80-0xA0) that differ from ISO-8859-1 (Latin-1)
PDF_DOC_ENCODING_MAP = str.maketrans({
    '\x80': '\u2022',  # • bullet
    '\x81': '\u2020',  # † dagger
    '\x82': '\u2021',  # ‡ double dagger
    '\x83': '\u2026',  # … ellipsis
    '\x84': '\u2014',  # — em dash
    '\x85': '\u2013',  # – en dash
    '\x86': '\u0192',  # ƒ florin
    '\x87': '\u2044',  # ⁄ fraction slash
    '\x88': '\u2039',  # ‹ single left angle quote
    '\x89': '\u203a',  # › single right angle quote
    '\x8a': '\u2212',  # − minus sign
    '\x8b': '\u2030',  # ‰ per mille
    '\x8c': '\u201e',  # „ double low-9 quote
    '\x8d': '\u201c',  # “ left double quote
    '\x8e': '\u201d',  # ” right double quote
    '\x8f': '\u2018',  # ‘ left single quote
    '\x90': '\u2019',  # ’ right single quote
    '\x91': '\u201a',  # ‚ single low-9 quote
    '\x92': '\u2122',  # ™ trade mark
    '\x93': '\ufb01',  # ﬁ fi ligature
    '\x94': '\ufb02',  # ﬂ fl ligature
    '\x95': '\u0141',  # Ł L slash
    '\x96': '\u0152',  # Œ OE ligature
    '\x97': '\u2014',  # — em dash (overridden from \u0160 Š)
    '\x98': '\u0178',  # Ÿ Y diaeresis
    '\x99': '\u017d',  # Ž Z caron
    '\x9a': '\u0131',  # ı dotless i
    '\x9b': '\u0142',  # ł l slash
    '\x9c': '\u0153',  # œ oe ligature
    '\x9d': '\u0161',  # š s caron
    '\x9e': '\u017e',  # ž z caron
    '\xa0': '\u20ac',  # € euro sign
})


def find_matching_paren(text: str, start: int) -> int:
    """Return the index right after the matching unescaped ')' starting at '('."""
    depth = 1
    i = start + 1
    n = len(text)
    while i < n and depth:
        if text[i] == '\\':
            i += 2
            continue
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
        i += 1
    return i


def find_matching_dict(text: str, start: int) -> int:
    """Return the index right after the matching '>>' starting at '<<'.

    Literal strings are skipped as a block so stray '<' or '>' inside
    comments do not corrupt the nesting depth.
    """
    depth = 0
    i = start
    n = len(text)
    while i < n:
        if text.startswith('<<', i):
            depth += 1
            i += 2
        elif text.startswith('>>', i):
            depth -= 1
            i += 2
            if depth == 0:
                return i
        elif text[i] == '(':
            i = find_matching_paren(text, i)
        else:
            i += 1
    return i


def decode_pdf_string(raw: str) -> str:
    """Unescape a PDF literal string and decode UTF-16BE BOM or PDFDocEncoding."""
    out = []
    i, n = 0, len(raw)
    while i < n:
        c = raw[i]
        if c != '\\':
            out.append(c)
            i += 1
            continue
        nxt = raw[i + 1] if i + 1 < n else ''
        if nxt in ESCAPES:
            out.append(ESCAPES[nxt])
            i += 2
        elif nxt in '\r\n':
            # Line continuation backslash in raw FDF source
            i += 2
            if nxt == '\r' and i < n and raw[i] == '\n':
                i += 1
        elif nxt.isdigit():
            m = re.match(r'[0-7]{1,3}', raw[i + 1 : i + 4])
            out.append(chr(int(m.group(0), 8)))
            i += 1 + len(m.group(0))
        else:
            out.append(nxt)
            i += 2

    unescaped = ''.join(out)
    raw_bytes = unescaped.encode('latin-1')

    # Adobe Acrobat encodes strings with non-Latin characters as UTF-16BE with BOM
    if raw_bytes.startswith(b'\xfe\xff'):
        return raw_bytes[2:].decode('utf-16-be', errors='replace').replace('\r\n', '\n').replace('\r', '\n')

    return unescaped.translate(PDF_DOC_ENCODING_MAP)


def get_string_field(dict_text: str, key: str) -> str | None:
    m = re.search(re.escape(key) + r'\s*\(', dict_text)
    if not m:
        return None
    start = m.end() - 1
    end = find_matching_paren(dict_text, start)
    return decode_pdf_string(dict_text[start + 1 : end - 1])


def get_page(dict_text: str) -> int | None:
    m = re.search(r'/Page\s+(\d+)', dict_text)
    return int(m.group(1)) if m else None


def parse_fdf(text: str) -> list[dict]:
    annotations = []
    for m in re.finditer(r'\d+\s+0\s+obj\s*<<', text):
        dict_start = m.end() - 2
        dict_end = find_matching_dict(text, dict_start)
        dict_text = text[dict_start:dict_end]

        contents = get_string_field(dict_text, '/Contents')
        if contents is None:
            continue  # Popups and helper objects carry no /Contents

        raw_page = get_page(dict_text)
        annotations.append({
            'page': (raw_page + 1) if raw_page is not None else 0,
            'author': get_string_field(dict_text, '/T') or '',
            'subj': get_string_field(dict_text, '/Subj') or '',
            'created': get_string_field(dict_text, '/CreationDate') or '',
            'text': contents.strip(),
        })

    annotations.sort(key=lambda a: a['page'])
    return annotations


def format_date(raw: str) -> str:
    m = re.match(r'D:(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})', raw)
    if not m:
        return raw
    y, mo, d, h, mi, _s = m.groups()
    return f'{d}/{mo}/{y} {h}:{mi}'


def render(annotations: list[dict]) -> str:
    lines = []
    current_page = None
    for a in annotations:
        if a['page'] != current_page:
            current_page = a['page']
            page_label = f"Page {current_page}" if current_page > 0 else "Unknown Page"
            lines.append(f"\n{'=' * 10} {page_label} {'=' * 10}\n")

        header_parts = []
        if a['author']:
            header_parts.append(a['author'])
        if a['created']:
            header_parts.append(format_date(a['created']))

        header = f"[{' - '.join(header_parts)}]" if header_parts else ""
        if a['subj']:
            header = f"{header} ({a['subj']})".strip()

        if header:
            lines.append(header)
        lines.append(a['text'])
        lines.append('')

    return '\n'.join(lines).strip() + '\n'

def validate_args_extensions(args: argparse.Namespace) -> None:
    """Ensure CLI arguments use the expected file extensions."""
    if args.input.suffix.lower() != ".fdf":
        print(f"Error: Expected a .fdf input file, got '{args.input}'.", file=sys.stderr)
        sys.exit(1)

    if args.output is not None and args.output.suffix.lower() != ".txt":
        print(f"Error: Expected a .txt output file, got '{args.output}'.", file=sys.stderr)
        sys.exit(1)

def main() -> None:
    parser = argparse.ArgumentParser(
        prog='fdf2txt',
        description='Extract comment annotations from an Adobe .fdf file into plain text.',
    )
    parser.add_argument('input', type=Path, help='Path to the input .fdf file')
    parser.add_argument(
        'output',
        nargs='?',
        type=Path,
        help='Optional path to the output .txt file (defaults to <input_name>.txt in current directory)',
    )
    args = parser.parse_args()

    validate_args_extensions(args)

    if not args.input.is_file():
        print(f"Error: File not found -> '{args.input}'", file=sys.stderr)
        sys.exit(1)

    out_path = args.output if args.output else Path.cwd() / f"{args.input.stem}.txt"

    # Read as latin-1 for a lossless 1:1 byte-to-char mapping across binary streams
    raw = args.input.read_bytes().decode('latin-1')
    annotations = parse_fdf(raw)

    if not annotations:
        print('No comment annotations found in the FDF file.', file=sys.stderr)
        sys.exit(1)

    out_path.write_text(render(annotations), encoding='utf-8')
    print(f"Extracted {len(annotations)} comment(s) -> {out_path}")


if __name__ == '__main__':
    main()

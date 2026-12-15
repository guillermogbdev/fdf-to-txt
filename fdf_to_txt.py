#!/usr/bin/env python3
"""Extract comment and markup annotations from an Adobe .fdf export into a plain .txt file.

Usage:
    fdf2txt input.fdf [output.txt]
"""

import argparse
import re
import sys
from pathlib import Path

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

PDF_DOC_ENCODING_MAP = str.maketrans({
    '\x80': '\u2022',
    '\x81': '\u2020',
    '\x82': '\u2021',
    '\x83': '\u2026',
    '\x84': '\u2014',
    '\x85': '\u2013',
    '\x86': '\u0192',
    '\x87': '\u2044',
    '\x88': '\u2039',
    '\x89': '\u203a',
    '\x8a': '\u2212',
    '\x8b': '\u2030',
    '\x8c': '\u201e',
    '\x8d': '\u201c',
    '\x8e': '\u201d',
    '\x8f': '\u2018',
    '\x90': '\u2019',
    '\x91': '\u201a',
    '\x92': '\u2122',
    '\x93': '\ufb01',
    '\x94': '\ufb02',
    '\x95': '\u0141',
    '\x96': '\u0152',
    '\x97': '\u2014',
    '\x98': '\u0178',
    '\x99': '\u017d',
    '\x9a': '\u0131',
    '\x9b': '\u0142',
    '\x9c': '\u0153',
    '\x9d': '\u0161',
    '\x9e': '\u017e',
    '\xa0': '\u20ac',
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
    """Return the index right after the matching '>>' starting at '<<'."""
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


def get_name_field(dict_text: str, key: str) -> str | None:
    m = re.search(re.escape(key) + r'\s*/([^\s/<>\[\]()]+)', dict_text)
    return m.group(1) if m else None


def get_array_field(dict_text: str, key: str) -> str | None:
    m = re.search(re.escape(key) + r'\s*\[([^\]]*)\]', dict_text)
    if not m:
        return None
    return ' '.join(m.group(1).split())


def get_number_field(dict_text: str, key: str) -> str | None:
    m = re.search(re.escape(key) + r'\s*([+-]?\d+(?:\.\d+)?)', dict_text)
    return m.group(1) if m else None


def get_page(dict_text: str) -> int | None:
    m = re.search(r'/Page\s+(\d+)', dict_text)
    return int(m.group(1)) if m else None


def parse_fdf(text: str) -> list[dict]:
    annotations = []
    for m in re.finditer(r'\d+\s+0\s+obj\s*<<', text):
        dict_start = m.end() - 2
        dict_end = find_matching_dict(text, dict_start)
        dict_text = text[dict_start:dict_end]

        subtype = get_name_field(dict_text, '/Subtype')
        # Descarta popups y objetos de catalogo que no sean anotaciones reales
        if not subtype or subtype == 'Popup':
            continue

        raw_page = get_page(dict_text)
        contents = get_string_field(dict_text, '/Contents')

        annotations.append({
            'page': (raw_page + 1) if raw_page is not None else 0,
            'subtype': subtype,
            'author': get_string_field(dict_text, '/T') or '',
            'subj': get_string_field(dict_text, '/Subj') or '',
            'created': get_string_field(dict_text, '/CreationDate') or '',
            'rect': get_array_field(dict_text, '/Rect') or '',
            'quads': get_array_field(dict_text, '/QuadPoints') or '',
            'color': get_array_field(dict_text, '/C') or '',
            'ca': get_number_field(dict_text, '/CA') or '',
            'it': get_name_field(dict_text, '/IT') or '',
            'flags': get_number_field(dict_text, '/F') or '',
            'text': contents.strip() if contents is not None else '',
        })

    annotations.sort(key=lambda a: a['page'])
    return annotations


def format_date(raw: str) -> str:
    m = re.match(r'D:(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})', raw)
    if not m:
        return raw
    y, mo, d, h, mi, _s = m.groups()
    return f'{d}/{mo}/{y} {h}:{mi}'


def build_meta_tag(a: dict) -> str:
    """Serialize non-default geometry and markup attributes so txt2fdf restores them losslessly."""
    parts = []
    if a['subtype'] != 'Text':
        parts.append(f"subtype={a['subtype']}")
    if a['rect']:
        parts.append(f"rect={a['rect']}")
    if a['quads']:
        parts.append(f"quads={a['quads']}")
    if a['color']:
        parts.append(f"color={a['color']}")
    if a['ca']:
        parts.append(f"ca={a['ca']}")
    if a['it']:
        parts.append(f"it={a['it']}")
    if a['flags'] and a['flags'] != '28':
        parts.append(f"flags={a['flags']}")
    return f" {{{'; '.join(parts)}}}" if parts else ""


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

        meta = build_meta_tag(a)
        if header or meta:
            lines.append(f"{header}{meta}".strip())

        if a['text']:
            lines.append(a['text'])
        lines.append('')

    return '\n'.join(lines).strip() + '\n'


def validate_args_extensions(args: argparse.Namespace) -> None:
    if args.input.suffix.lower() != ".fdf":
        print(f"Error: Expected a .fdf input file, got '{args.input}'.", file=sys.stderr)
        sys.exit(1)

    if args.output is not None and args.output.suffix.lower() != ".txt":
        print(f"Error: Expected a .txt output file, got '{args.output}'.", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog='fdf2txt',
        description='Extract comment and markup annotations from an Adobe .fdf file into plain text.',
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

    raw = args.input.read_bytes().decode('latin-1')
    annotations = parse_fdf(raw)

    if not annotations:
        print('No annotations found in the FDF file.', file=sys.stderr)
        sys.exit(1)

    out_path.write_text(render(annotations), encoding='utf-8')
    print(f"Extracted {len(annotations)} annotation(s) -> {out_path}")


if __name__ == '__main__':
    main()

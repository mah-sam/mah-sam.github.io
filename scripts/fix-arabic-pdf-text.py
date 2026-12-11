"""Make the Arabic text in a XeLaTeX-built PDF readable by text extractors and ATS.

XeLaTeX maps each shaped Arabic glyph to its "presentation form" code point
(for example U+FEE4 instead of U+0645 for a medial meem). Parsers then read
text that no Arabic keyword search matches: before this fix, pdftotext
recovered under 2% of the words in the Arabic CVs. This script rewrites each
font's /ToUnicode map so those glyphs map to ordinary Arabic letters (Unicode
NFKC). Nothing drawn on the page changes: the pages render pixel-identical.

Run it on every Arabic CV PDF after each rebuild, before copying it into CV/:

    python scripts/fix-arabic-pdf-text.py CV/Mahmoud_Sameh_CV_EE_AR.pdf ...

Files are fixed in place. A file with nothing left to fix is not rewritten, so
running it twice is harmless. Needs pypdf (pip install pypdf).
"""
import os
import re
import sys
import tempfile
import unicodedata

from pypdf import PdfReader, PdfWriter


def is_presentation_form(c):
    o = ord(c)
    return 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF


def to_letters(s):
    out = []
    for c in s:
        if is_presentation_form(c):
            n = unicodedata.normalize('NFKC', c)
            # Isolated and medial harakat forms decompose with a space or a tatweel.
            out.append(n.replace(' ', '').replace('ـ', '') or c)
        else:
            out.append(c)
    return ''.join(out)


def decode(hex_str):
    return bytes.fromhex(hex_str).decode('utf-16-be', 'replace')


def parse_cmap(cmap):
    """Return {source code (hex): Unicode string} from bfchar and bfrange blocks."""
    m = {}
    for block in re.findall(r'beginbfchar(.*?)endbfchar', cmap, re.S):
        for src, dst in re.findall(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>', block):
            m[src.upper()] = decode(dst)
    for block in re.findall(r'beginbfrange(.*?)endbfrange', cmap, re.S):
        ranges = re.findall(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(\[[^\]]*\]|<[0-9A-Fa-f]*>)', block)
        for lo, hi, dst in ranges:
            width, start, end = len(lo), int(lo, 16), int(hi, 16)
            if dst.startswith('['):
                for i, d in enumerate(re.findall(r'<([0-9A-Fa-f]*)>', dst)):
                    m[format(start + i, f'0{width}X')] = decode(d)
            else:
                base = bytearray(bytes.fromhex(dst[1:-1]))
                for i in range(end - start + 1):
                    v = bytearray(base)
                    v[-1] = (v[-1] + i) & 0xFF
                    m[format(start + i, f'0{width}X')] = bytes(v).decode('utf-16-be', 'replace')
    return m


def build_cmap(original, m):
    """Keep the original header (through codespacerange) and write every mapping as bfchar."""
    head = original[:original.find('endcodespacerange') + len('endcodespacerange')]
    items = sorted(m.items())
    lines = []
    for i in range(0, len(items), 100):
        chunk = items[i:i + 100]
        lines.append(f'{len(chunk)} beginbfchar')
        lines += [f'<{k}> <{v.encode("utf-16-be").hex().upper()}>' for k, v in chunk]
        lines.append('endbfchar')
    tail = '\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n'
    return head + '\n' + '\n'.join(lines) + tail


def fix(path):
    writer = PdfWriter(clone_from=PdfReader(path))
    seen, rewritten = set(), 0
    for page in writer.pages:
        fonts = page.get('/Resources', {}).get('/Font', {})
        for ref in fonts.values():
            font = ref.get_object()
            if '/ToUnicode' not in font:
                continue
            tounicode = font['/ToUnicode'].get_object()
            if id(tounicode) in seen:
                continue
            seen.add(id(tounicode))
            cmap = tounicode.get_data().decode('latin1')
            if 'endcodespacerange' not in cmap:
                continue
            m = parse_cmap(cmap)
            fixed = {k: to_letters(v) for k, v in m.items()}
            changed = sum(1 for k in m if m[k] != fixed[k])
            if changed:
                tounicode.set_data(build_cmap(cmap, fixed).encode('latin1'))
                rewritten += changed
    if rewritten:
        fd, tmp = tempfile.mkstemp(suffix='.pdf', dir=os.path.dirname(os.path.abspath(path)))
        with os.fdopen(fd, 'wb') as out:
            writer.write(out)
        os.replace(tmp, path)
    return rewritten


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for pdf in sys.argv[1:]:
        n = fix(pdf)
        print(f'{pdf}: {n} glyph mappings fixed' if n else f'{pdf}: nothing to fix')

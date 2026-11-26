"""Looks for the old system and experiment codes (B0, B1-Q, B1-F, E1-E5, (a)/(b), "default agent", "output contract")
in what the report and the slides show: report.tex (comments skipped), report/tables/*.tex, the text of the PDF figures
in report/figures/, and every slide and speaker note of report/slides.pptx. report/names.md maps the codes to the names
that replace them; configs/, run ids, results/ and steps/ keep the codes. PNG figures carry no searchable text: their
labels come from analysis/plot_figures.py (NAME, E1_ORDER, GROUP_NAMES) and are checked by looking at them.
Usage: python3 report/check_names.py   (exit 1 if an old code is found)
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

REPORT = Path(__file__).resolve().parent
OLD = re.compile(r'\bB0\b|\bB1\b|\bB1-[QF]\b|\bE[1-5]\b|\(a\)|\(b\)|default agent|output contract', re.I)


def tex_text(path):
    lines = []
    for line in path.read_text(encoding='utf-8').splitlines():
        lines.append(re.sub(r'(?<!\\)%.*', '', line))  # drop LaTeX comments
    return '\n'.join(lines)


def pptx_text(path):
    z = zipfile.ZipFile(path)
    out = []
    for name in sorted(z.namelist()):
        if re.match(r'ppt/(slides|notesSlides)/\w+\.xml$', name):
            runs = re.findall(r'<a:t>([^<]*)</a:t>', z.read(name).decode('utf-8'))
            out.append(f'[{name}] ' + ' '.join(runs))
    return '\n'.join(out)


def main():
    sources = [('report.tex', tex_text(REPORT / 'report.tex'))]
    sources += [(f'tables/{p.name}', tex_text(p)) for p in sorted((REPORT / 'tables').glob('*.tex'))]
    for p in sorted((REPORT / 'figures').glob('*.pdf')):
        text = subprocess.run(['pdftotext', '-q', str(p), '-'], capture_output=True, text=True).stdout
        sources.append((f'figures/{p.name}', text))
    sources.append(('slides.pptx', pptx_text(REPORT / 'slides.pptx')))
    found = 0
    for name, text in sources:
        for m in OLD.finditer(text):
            found += 1
            a, b = max(0, m.start() - 50), min(len(text), m.end() + 50)
            print(f'{name}: {m.group(0)!r} in ...{" ".join(text[a:b].split())}...')
    print(f'{found} old codes in {len(sources)} sources' + ('' if found else ' (none)'))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())

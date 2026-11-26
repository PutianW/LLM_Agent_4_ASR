"""Checks the course's length rule on a compiled report: at most 4 pages of content before the REFERENCES heading, and at
most 1 page of references (report/requirements/11751_Course_Project_Template.pdf, Sec. 7). Positions come from
pdftotext -bbox and are measured in text columns of the two-column layout (2 columns = 1 page).
Usage: python3 report/check_length.py [report/report.pdf]   (exit 1 if a limit is exceeded)
"""
import re
import subprocess
import sys

MAX_CONTENT_PAGES, MAX_REF_PAGES = 4.0, 1.0
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>')


def main():
    pdf = sys.argv[1] if len(sys.argv) > 1 else 'report/report.pdf'
    html = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True, check=True).stdout
    pages = []
    for chunk in html.split('<page ')[1:]:
        width = float(re.search(r'width="([\d.]+)"', chunk).group(1))
        words = [(float(a), float(b), float(c), float(d), t) for a, b, c, d, t in WORD.findall(chunk)]
        pages.append((width, words))
    top = min(w[1] for _, ws in pages for w in ws)
    bottom = max(w[3] for _, ws in pages for w in ws)
    height = bottom - top

    def position(page, x, y):  # in columns from the start of the document
        return 2 * page + (0 if x < pages[page][0] / 2 else 1) + (y - top) / height

    heads = [(i, w) for i, (_, ws) in enumerate(pages) for w in ws if w[4] == 'REFERENCES']
    if not heads:
        print('no REFERENCES heading found')
        return 1
    i, w = heads[-1]
    start = position(i, w[0], w[1])
    last_page = len(pages) - 1
    end = max(position(last_page, x0, y1) for x0, _, _, y1, _ in pages[last_page][1])
    content, refs = start / 2, (end - start) / 2
    ok_content = i + 1 <= MAX_CONTENT_PAGES
    ok_refs = refs <= MAX_REF_PAGES
    print(f'{pdf}: {len(pages)} pages; content {content:.2f} pages (REFERENCES on page {i + 1}, limit '
          f'{MAX_CONTENT_PAGES:.0f}) {"OK" if ok_content else "TOO LONG"}; references {refs:.2f} pages '
          f'(limit {MAX_REF_PAGES:.0f}) {"OK" if ok_refs else "TOO LONG"}')
    return 0 if ok_content and ok_refs else 1


if __name__ == '__main__':
    sys.exit(main())

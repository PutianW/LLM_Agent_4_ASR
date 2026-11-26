"""Packs what report/report.tex needs for Overleaf into report/overleaf.zip, which .gitignore leaves out (never commit it).

The zip holds report.tex at its root (Overleaf's main document), the local .sty files it loads (spconf.sty), every
\\input file and every \\includegraphics file, at the same relative paths. It leaves out everything else in report/:
checkpoint/, the slides and their figures, requirements/, names.md, report.pdf and the scripts. Overleaf compiles
with pdfLaTeX, which skips the \\ifXeTeX font block of report.tex; spconf.sty then selects Times, Helvetica and Courier.
Every packed file must be tracked by git and unchanged, so the zip matches a commit; the file dates in the zip are
fixed, so the same commit gives the same zip.
Usage: python3 report/make_overleaf_zip.py   (exit 1 if a file is missing, untracked or modified)
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

REPORT = Path(__file__).resolve().parent
OUT = REPORT / 'overleaf.zip'
MAIN = 'report.tex'
DATE = (2026, 1, 1, 0, 0, 0)


def tex_body(path):
    return '\n'.join(re.sub(r'(?<!\\)%.*', '', line) for line in path.read_text(encoding='utf-8').splitlines())


def needed():
    files, todo = [MAIN], [MAIN]
    while todo:
        body = tex_body(REPORT / todo.pop())
        for names in re.findall(r'\\(?:usepackage|RequirePackage)(?:\[[^]]*\])?\{([^}]*)\}', body):
            for name in names.split(','):
                if (REPORT / f'{name.strip()}.sty').exists():
                    files.append(f'{name.strip()}.sty')
        for name in re.findall(r'\\(?:input|include)\{([^}]*)\}', body):
            name = name if name.endswith('.tex') else f'{name}.tex'
            files.append(name)
            todo.append(name)
        files += re.findall(r'\\includegraphics(?:\[[^]]*\])?\{([^}]*)\}', body)
        for name in re.findall(r'\\bibliography\{([^}]*)\}', body):
            files += [f'{n.strip()}.bib' for n in name.split(',')]
        files += [f'{n}.bst' for n in re.findall(r'\\bibliographystyle\{([^}]*)\}', body) if (REPORT / f'{n}.bst').exists()]
    return list(dict.fromkeys(files))


def main():
    files = needed()
    problems = []
    for name in files:
        path = REPORT / name
        if not path.is_file():
            problems.append(f'missing: {name}')
            continue
        rel = path.relative_to(REPORT.parent).as_posix()
        if subprocess.run(['git', 'ls-files', '--error-unmatch', rel], cwd=REPORT.parent,
                          capture_output=True).returncode:
            problems.append(f'not tracked by git: {name}')
        elif subprocess.run(['git', 'status', '--porcelain', '--', rel], cwd=REPORT.parent, capture_output=True,
                            text=True).stdout.strip():
            problems.append(f'changed since the last commit: {name}')
    if problems:
        print('\n'.join(problems))
        return 1
    commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=REPORT.parent, capture_output=True,
                            text=True).stdout.strip()
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in files:
            info = zipfile.ZipInfo(name, DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, (REPORT / name).read_bytes())
    print(f'wrote {OUT.relative_to(REPORT.parent)} from commit {commit}: {len(files)} files, '
          f'{OUT.stat().st_size / 1024:.0f} KB; main document {MAIN}')
    for name in files:
        print(f'  {name}  ({(REPORT / name).stat().st_size / 1024:.1f} KB)')
    return 0


if __name__ == '__main__':
    sys.exit(main())

"""Scans every blob and commit message in the repo's git history before the repository is made public: secrets (the
values in .env and common key patterns), ConEC content (participant names, runs of word-list entries, 8-word runs of
the PDF passages that the Earnings-21 references do not contain), reference text, forbidden files (data, audio,
weights, .env, outputs.jsonl) and e-mail addresses or IP-like strings. It prints counts and file paths only, never the
matched text or a secret. It reads ConEC files under data/ and the RAG passages under cache/rag/ on the instance.
Usage, from the repo root: python3 -I analysis/scan_history.py
"""
import collections
import glob
import io
import json
import re
import subprocess
import tempfile
import zipfile



def git(*args, inp=None):
    return subprocess.run(['git', *args], input=inp, capture_output=True, check=True).stdout


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def ngrams(ws, n=8):
    return {hash(tuple(ws[i:i + n])) for i in range(len(ws) - n + 1)}


# ---------- what to look for ----------
secret_values = []  # (key name, value); values are compared, never printed
for line in open('.env', encoding='utf-8'):
    if '=' in line and not line.lstrip().startswith('#'):
        k, v = line.split('=', 1)
        v = v.strip().strip('"').strip("'")
        if len(v) >= 12:
            secret_values.append((k.strip(), v))
SECRET_RES = {
    'huggingface token': r'hf_[A-Za-z0-9]{30,}',
    'google api key': r'AIza[0-9A-Za-z_\-]{35}',
    'aws access key': r'(?:AKIA|ASIA)[0-9A-Z]{16}',
    'private key block': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
    'github token': r'gh[pousr]_[A-Za-z0-9]{36,}',
    'anthropic key': r'sk-ant-[A-Za-z0-9_\-]{20,}',
    'openai-style key': r'\bsk-[A-Za-z0-9]{32,}',
    'slack token': r'xox[baprs]-[A-Za-z0-9-]{10,}',
    'key assignment': r'(?i)\b(?:api[_-]?key|secret|token|passw(?:or)?d)\b\s*[:=]\s*["\']?[A-Za-z0-9_\-]{20,}',
}
person_names = set()
for f in glob.glob('data/earnings21/raw/conec_e21/names/*.names.txt'):
    for line in open(f, encoding='utf-8', errors='replace').read().splitlines():
        name = line.split(' - ')[0].strip()
        if len(name.split()) >= 2:
            person_names.add(name)
lists = {}
for f in glob.glob('data/earnings21/raw/conec_e21/contexts/*.txt'):
    lists[f] = {x.strip().lower() for x in open(f, encoding='utf-8', errors='replace').read().splitlines() if x.strip()}
all_list_entries = set().union(*lists.values())
ref_words, ref_text_all = [], []
for split in ('dev', 'eval10', 'testB'):
    for line in open(f'data/earnings21/{split}.jsonl', encoding='utf-8'):
        r = json.loads(line)
        ref_text_all.append(r['ref'])
ref_grams = set()
for t in ref_text_all:
    ref_grams |= ngrams(words(t))
ref_blob = '\n'.join(ref_text_all)
names_in_refs = {n for n in person_names if re.search(r'\b' + re.escape(n) + r'\b', ref_blob)}
pdf_grams = set()
for f in glob.glob('cache/rag/*.json'):
    data = json.load(open(f, encoding='utf-8'))
    items = data if isinstance(data, list) else data.get('passages', [])
    for p in items:
        pdf_grams |= ngrams(words(p['text'] if isinstance(p, dict) else str(p)))
pdf_only_grams = pdf_grams - ref_grams
print(f'loaded: {len(secret_values)} .env values, {len(person_names)} ConEC person names '
      f'({len(names_in_refs)} also in the references), {len(lists)} word lists ({len(all_list_entries)} entries), '
      f'{len(ref_grams)} reference 8-grams, {len(pdf_grams)} PDF/passage 8-grams ({len(pdf_only_grams)} not in references)')

# ---------- blobs in history ----------
objs = git('rev-list', '--objects', '--all').decode().splitlines()
path_of = {}
for line in objs:
    parts = line.split(' ', 1)
    if len(parts) == 2 and parts[1]:
        path_of.setdefault(parts[0], parts[1])
types = git('cat-file', '--batch-check', inp=('\n'.join(path_of) + '\n').encode()).decode().splitlines()
blobs = [l.split()[0] for l in types if l.split()[1] == 'blob']
print(f'history: {len(git("rev-list", "--all").splitlines())} commits, {len(blobs)} distinct blobs')

FORBIDDEN = [
    ('data/cache/models/exp folder', r'^(?:data|cache|models|exp)/'),
    ('.env file', r'(?:^|/)\.env$'),
    ('audio', r'\.(?:wav|mp3|flac|m4a|ogg|sph)$'),
    ('model weights', r'\.(?:pt|pth|bin|safetensors|ckpt|onnx|npy|npz)$'),
    ('ConEC-type file', r'(?i)(?:\.nlp$|wer_tag|names\.txt$|conec|contexts?/)'),
    ('per-segment outputs', r'outputs\.jsonl$'),
]
counts = collections.Counter()
paths = collections.defaultdict(set)


def text_of(blob, path, data):
    low = path.lower()
    if low.endswith('.pptx') or low.endswith('.docx'):
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
            xml = ' '.join(z.read(n).decode('utf-8', 'replace') for n in z.namelist() if n.endswith('.xml'))
            return re.sub(r'<[^>]+>', ' ', xml)
        except zipfile.BadZipFile:
            return ''
    if low.endswith('.pdf'):
        with tempfile.NamedTemporaryFile(suffix='.pdf') as tf:
            tf.write(data)
            tf.flush()
            return subprocess.run(['pdftotext', '-q', tf.name, '-'], capture_output=True).stdout.decode('utf-8', 'replace')
    if re.search(r'\.(?:png|jpe?g|gif|ico)$', low):
        counts['images skipped (not text)'] += 1
        return None
    return data.decode('utf-8', 'replace')


def scan(label, path, text):
    for k, v in secret_values:
        if v in text or v[:12] in text:
            counts[f'.env value of {k}'] += 1
            paths[f'.env value of {k}'].add(path)
    for name, rx in SECRET_RES.items():
        if re.search(rx, text):
            counts[f'secret pattern: {name}'] += 1
            paths[f'secret pattern: {name}'].add(path)
    found = {n for n in person_names if n in text and re.search(r'\b' + re.escape(n) + r'\b', text)}
    if found:
        k = 'ConEC person names (also in Earnings-21 refs)' if found <= names_in_refs else 'ConEC person names (some NOT in refs)'
        counts[k] += 1
        paths[k].add(f'{path} [{len(found)} names, {len(found - names_in_refs)} not in refs]')
    items = [x.strip().lower() for x in re.split(r'[,;\n]+', text)]
    run = best = 0
    for x in items:
        run = run + 1 if x and x in all_list_entries else 0
        best = max(best, run)
    if best >= 6:
        counts['word-list dump (>=6 list entries in a row)'] += 1
        paths['word-list dump (>=6 list entries in a row)'].add(f'{path} [run {best}]')
    ws = words(text)
    g = ngrams(ws)
    hits_pdf = len(g & pdf_only_grams)
    if hits_pdf:
        counts['PDF/passage 8-grams not in refs'] += 1
        paths['PDF/passage 8-grams not in refs'].add(f'{path} [{hits_pdf}]')
    hits_ref = len(g & ref_grams)
    if hits_ref:
        counts['reference-text 8-grams'] += 1
        paths['reference-text 8-grams'].add(f'{path} [{hits_ref}]')
    for m in set(re.findall(r'[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})', text)):
        counts[f'email domain: {m.lower()}'] += 1
    if re.search(r'\bip-\d+-\d+-\d+-\d+\b', text):
        counts['AWS internal hostname (ip-...)'] += 1
        paths['AWS internal hostname (ip-...)'].add(path)
    ips = {ip for ip in re.findall(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', text) if ip not in ('127.0.0.1', '0.0.0.0')}
    ips = {ip for ip in ips if all(int(p) <= 255 for p in ip.split('.'))}
    if ips:
        counts['IPv4-like strings (not 127.0.0.1/0.0.0.0)'] += 1
        paths['IPv4-like strings (not 127.0.0.1/0.0.0.0)'].add(f'{path} [{len(ips)}]')


batch = git('cat-file', '--batch', inp=('\n'.join(blobs) + '\n').encode())
pos = 0
sizes = []
while pos < len(batch):
    nl = batch.index(b'\n', pos)
    oid, typ, size = batch[pos:nl].decode().split()
    size = int(size)
    data = batch[nl + 1:nl + 1 + size]
    pos = nl + 1 + size + 1
    path = path_of.get(oid, '?')
    sizes.append((size, path))
    for label, rx in FORBIDDEN:
        if re.search(rx, path):
            counts[f'forbidden path: {label}'] += 1
            paths[f'forbidden path: {label}'].add(path)
    t = text_of(oid, path, data)
    if t:
        scan('blob', path, t)
msgs = git('log', '--all', '--format=%B%x00').decode('utf-8', 'replace')
for m in msgs.split('\x00'):
    if m.strip():
        scan('commit message', '<commit message>', m)
authors = git('log', '--all', '--format=%ae%n%ce').decode().split()
kinds = collections.Counter('noreply' if 'noreply' in a else a.split('@')[-1] for a in authors)
print('commit author/committer email domains (entries over all commits):', dict(kinds))
print(f'blobs over 1 MB: {sum(1 for s, _ in sizes if s > 1_000_000)}; largest: '
      + ', '.join(f'{p} ({s / 1e6:.1f} MB)' for s, p in sorted(sizes, reverse=True)[:5]))
print('--- counts (blobs or messages) ---')
for k in sorted(counts):
    print(f'{counts[k]:6d}  {k}')
print('--- paths per finding ---')
for k in sorted(paths):
    ps = sorted(paths[k])
    print(f'{k}: {len(ps)} paths')
    for p in ps[:40]:
        print('    ', p)

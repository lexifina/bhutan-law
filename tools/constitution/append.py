"""Adds two Acts the Constitution names, in the repository's act layout (act/<year>/<slug>/):

- the Public Election Fund Act of the Kingdom of Bhutan, 2008 (Article 16(4): contributions to a political party
  are "subject to the provisions of the Election Fund Act"; Article 16(1) and (2): the Public Election Fund),
  in force 2008-08-12;
- the Audit Act of Bhutan 2018 (Article 25(7): "The Royal Audit Authority shall function in accordance with the
  Audit Act"; the 2018 Act repeals the Audit Act of Bhutan 2006), in force 2018-07-18.

Run from the repository root with standard-library Python 3.9 or later and pdftotext on PATH:

    python tools/constitution/append.py --src DIR            # write both folders
    python tools/constitution/append.py --src DIR --check    # compare the folders in HEAD with the rebuilt text
    python tools/constitution/append.py --src DIR --commit   # write, then one commit per Act on HEAD

What it does:

1. Source. Each Act's official bilingual print (Dzongkha and English), from the Election Commission of Bhutan and
   the Royal Audit Authority (ACTS), downloaded into DIR if absent and checked against its sha256. The text layer is
   read with `pdftotext -layout -enc UTF-8`; only the English pages are used (pages whose letters are mostly Latin).
   Each Act states that the Dzongkha text prevails over the English one in a difference of meaning.
2. Text. From "PREAMBLE" to the end. Page numbers and running footers are dropped. A line opening with a section
   number ("12.") or a paragraph mark ("(a)", "(12)") starts a new line of the output; other lines are joined to
   the line before (a word broken by a hyphen at a line end is joined without a space). One or two short lines
   at the left margin followed by a section are that section's heading; "CHAPTER N" and the line after it are the chapter title.
3. Files, as in the repository's other Acts: front.md (title and preamble), sec-NNN.md (one per section: the
   chapter title where a chapter starts, the heading, then the section's lines) and README.md (the provision table).
4. --commit makes one commit per Act, oldest first: author the Act, with an address that cannot exist, dated noon
   Bhutan time (+06:00) on its commencement day as the Act states it; committer Lexifina, dated now (never before
   HEAD's committer date); trailers In-force, Source, Act, Provisions and Kind: law.
"""
import argparse
import hashlib
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ACTS = [
    dict(title='Public Election Fund Act of the Kingdom of Bhutan, 2008',
         folder='act/2008/public-election-fund-act-of-the-kingdom-of-bhutan',
         url='https://www.ecb.bt/wp-content/uploads/2026/04/Public-Election-Fund-Act-of-the-Kingdom-of-Bhutan-2008.pdf',
         sha256='7260b192d76ebc4199d8bfa993941477edd9be357b3b2ce2b6faa9ab2c49ca1c',
         in_force='2008-08-12', footer=None,
         author=('Public Election Fund Act of the Kingdom of Bhutan 2008',
                 'act-public-election-fund-act-of-the-kingdom-of-bhutan-2008@ecb.bt.invalid'),
         publisher='the Election Commission of Bhutan'),
    dict(title='Audit Act of Bhutan 2018',
         folder='act/2018/audit-act-of-bhutan-2018',
         url='https://www.bhutanaudit.gov.bt/wp-content/uploads/2020/07/Audit-Act-of-Bhutan-2018.pdf',
         sha256='1bdf7919c1de9498fcd84f79f761ba5f6384287fa2447a349ec56674b607830f',
         in_force='2018-07-18', footer=r'Audit Act of Bhutan 2018\s+\d+',
         author=('Audit Act of Bhutan 2018', 'act-audit-act-of-bhutan-2018@bhutanaudit.gov.bt.invalid'),
         publisher='the Royal Audit Authority'),
]
NEW_LINE = re.compile(r'^(\d+\.\s|\(\w{1,4}\)\s)')


def english_text(act, src):
    pdf = Path(src) / Path(act['url']).name
    if not pdf.exists():
        ctx = ssl.create_default_context()
        req = urllib.request.Request(act['url'], headers={'User-Agent': 'Mozilla/5.0'})
        pdf.write_bytes(urllib.request.urlopen(req, timeout=120, context=ctx).read())
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest != act['sha256']:
        sys.exit('unexpected source file %s: sha256 %s' % (pdf.name, digest))
    text = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', str(pdf), '-'], capture_output=True,
                          check=True).stdout.decode('utf-8').replace('\r\n', '\n')
    pages = []
    for page in text.split('\f'):
        tibetan = len(re.findall(r'[ༀ-࿿]', page))
        latin = len(re.findall(r'[A-Za-z]', page))
        if latin > 3 * tibetan and latin > 50:
            pages.append(page)
    return '\n'.join(pages).split('\n')


def parse(act, lines):
    start = max(i for i, l in enumerate(lines) if l.strip() == 'PREAMBLE')
    rows = []  # (indent, text)
    for l in lines[start + 1:]:
        t = l.strip()
        if not t or re.fullmatch(r'\d+|\*\*\*', t) or (act['footer'] and re.fullmatch(act['footer'], t)):
            continue
        rows.append((len(l) - len(l.lstrip()), re.sub(r'\s+', ' ', t)))
    front = ['# Title and preamble', act['title'], '']
    sections, cur, chapter, heading = {}, None, None, None
    i = 0
    preamble = []
    while i < len(rows):
        indent, t = rows[i]
        nxt = rows[i + 1][1] if i + 1 < len(rows) else ''
        if re.fullmatch(r'(?i)chapter \d+', t):
            chapter = '%s: %s' % (t.upper(), nxt)
            i += 2
            continue
        span = heading_span(rows, i)
        if span:
            heading = ' '.join(r[1] for r in rows[i:i + span])
            i += span
            continue
        m = re.match(r'^(\d+)\.\s', t)
        if m and (cur is None or int(m.group(1)) == cur + 1):
            cur = int(m.group(1))
            body = []
            if chapter:
                body.append('# ' + chapter)
                chapter = None
            if heading:
                body.append('# ' + heading)
                heading = None
            sections[cur] = body + [t]
        elif cur is None:
            if preamble and not re.search(r'[.;:]$', preamble[-1]) and not re.match(r'(WHEREAS|Whereas|Parliament) ', t):
                preamble[-1] = join(preamble[-1], t)
            else:
                preamble.append(t)
        elif NEW_LINE.match(t):
            sections[cur].append(t)
        else:
            if heading or chapter:
                sys.exit('text after a heading in section %s: %s' % (cur, t))
            sections[cur][-1] = join(sections[cur][-1], t)
        i += 1
    front += [p for p in preamble]
    return front, sections


def heading_span(rows, i):
    """Number of rows from i that form a heading (one or two short lines at the margin before a section)."""
    for span in (1, 2):
        if i + span >= len(rows) or not re.match(r'\d+\.\s', rows[i + span][1]):
            continue
        if all(ind < 4 and not NEW_LINE.match(t) and len(t) < 90 and not re.search(r'[.;:,]$', t)
               for ind, t in rows[i:i + span]):
            return span
    return 0


def join(a, b):
    return a + b if re.search(r'[A-Za-z]-$', a) else a + ' ' + b


def build(act, src):
    front, sections = parse(act, english_text(act, src))
    files = {'front.md': '\n'.join(front) + '\n'}
    for n, body in sections.items():
        files['sec-%03d.md' % n] = '\n'.join(body) + '\n'
    table = ['| Provision | File | Changes | Last changed |', '| --- | --- | ---: | --- |',
             '| Title and preamble | [front.md](front.md) | 0 |  |']
    table += ['| Section %d | [sec-%03d.md](sec-%03d.md) | 0 |  |' % (n, n, n) for n in sections]
    files['README.md'] = '# %s\n\n%s · 1 versions, from %s (latest in force: %s) · <%s>\n\n%s\n' % (
        act['title'], act['title'], act['in_force'], act['in_force'], act['url'], '\n'.join(table))
    return files, sections


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--commit', action='store_true')
    args = ap.parse_args()
    for act in ACTS:
        files, sections = build(act, args.src)
        out = Path(act['folder'])
        if args.check:
            ok = 0
            for name, text in files.items():
                held = subprocess.run(['git', 'show', 'HEAD:%s/%s' % (out.as_posix(), name)],
                                      capture_output=True).stdout.decode('utf-8')
                ok += held == text
            print('%s: %d/%d files match HEAD' % (act['title'], ok, len(files)))
            continue
        out.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (out / name).write_bytes(text.encode('utf-8'))
        print('%s: %d sections' % (act['title'], len(sections)))
        if args.commit:
            head = int(subprocess.run(['git', 'log', '-1', '--format=%ct'], capture_output=True, text=True).stdout)
            env = dict(os.environ, GIT_AUTHOR_NAME=act['author'][0], GIT_AUTHOR_EMAIL=act['author'][1],
                       GIT_AUTHOR_DATE='%sT12:00:00+06:00' % act['in_force'],
                       GIT_COMMITTER_DATE='@%d +0000' % max(int(time.time()), head + 1))
            subprocess.run(['git', 'add', '--sparse', '--', out.as_posix(), 'tools/constitution/append.py'], check=True)
            msg = ('%s as enacted (%s)\n\n%s: the text as enacted, in force from %s.\n\n'
                   'English text of the official bilingual print published by %s (the Dzongkha text prevails in '
                   'a difference of meaning).\n\nIn-force: %s\nSource: %s\nAct: %s\nProvisions: %d\nKind: law\n') % (
                act['title'], act['title'], act['title'], act['in_force'], act['publisher'], act['in_force'],
                act['url'], act['title'], len(sections) + 1)
            subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=bhutan-law@lexifina.com',
                            'commit', '-q', '-m', msg], check=True, env=env)


if __name__ == '__main__':
    main()

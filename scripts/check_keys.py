"""Compare our answers with published official keys of the papers the questions come from.
Finds the question on the PDF page by its text, reads the number printed next to it, then compares
the official letter with ours.
Needs materials/ (local only). Run:
  uv run --with pymupdf python scripts/check_keys.py [--write]
--write records the key source in each matching question (`verified`)."""
import json, re, sys, pathlib, collections, pymupdf as fitz
R = pathlib.Path(__file__).resolve().parent.parent; M = R/'materials'; K = M/'text/keys'; P = M/'raw/пробники'
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower().replace('ﬁ', 'fi').replace('ﬂ', 'fl'))
PAPERS = {f'TSA {y}': (P/f'tsa-oxford-{y}-section-1.pdf', f'tsa-{y}') for y in range(2009, 2021)}
PAPERS |= {'BMAT 2009': (P/'20364-past-paper-2009-section-1.pdf', 'bmat-2009'), 'BMAT 2010': (P/'20356-past-paper-2010-section-1.pdf', 'bmat-2010'),
 'BMAT 2016': (P/'378596-specimen-bmat-2016-past-paper-section-1.pdf', 'bmat-2016'), 'BMAT 2017': (P/'493509-past-paper-november-2017-section-1.pdf', 'bmat-2017'),
 'BMAT 2019': (P/'580255-past-paper-october-2019-section-1 (2).pdf', 'bmat-2019'), 'BMAT specimen': (P/'20338-specimen-section-1.pdf', 'bmat-spec'),
 'PBSAA 2018': (P/'pbsaa-2018.pdf', 'pbsaa-2018'), 'PBSAA 2016': (P/'pbsaa_s1_question_paper_2016.pdf', 'pbs-2016'), 'PBSAA 2017': (P/'pbs_s1_qp_2017.pdf', 'pbs-2017')}
PAPERS |= {f'IMAT {y}': (M/f'keys/imat-{y}.pdf', f'imatkey-{y}') for y in range(2011, 2020)}
def load_key(name):
    if name == 'pbsaa-2018': t = (M/'text/mocks/pbsaa-2018.txt').read_text(); t = t[t.rindex('--- page 67'):]
    else:
        f = K/f'{name}.txt'
        if not f.exists(): return {}
        t = f.read_text()
    t = re.split(r'(?i)score conversion|Total Mark', re.sub(r'\s+', ' ', t).replace(' Score conversion Total', ' Total'))[0] if 'nswer' in re.split(r'(?i)score conversion', t)[0] and re.search(r'\d+ ?[A-H]\b', re.split(r'(?i)score conversion', t)[0]) else re.sub(r'\s+', ' ', t)
    out = {}
    for a, b in re.findall(r'\bQ?(\d{1,2}) ?([A-H])\b', t): out.setdefault(int(a), b)
    return out
def lines(page):
    """Visual lines: words grouped by y, as (y, [(x, word)...])."""
    rows = []
    for x0, y0, x1, y1, w, *_ in sorted(page.get_text('words'), key=lambda w: (round(w[3]), w[0])):
        if rows and abs(rows[-1][0] - y1) < 4: rows[-1][1].append((x0, w))
        else: rows.append([y1, [(x0, w)]])
    for r in rows: r[1].sort()
    return rows
class Paper:
    def __init__(s, path):
        s.rows = []
        for pn, pg in enumerate(fitz.open(path)):
            s.rows += [(pn, y, ws) for y, ws in lines(pg)]
        s.body = []  # text without margin number/letter
        s.head = []
        for pn, y, ws in s.rows:
            h = None
            if len(ws) >= 1 and re.fullmatch(r'\d{1,2}|[A-H]', ws[0][1]) and (len(ws) == 1 or ws[1][0] - ws[0][0] > 12): h = ws[0][1]; ws = ws[1:]
            s.head.append(h); s.body.append(norm(''.join(w for _, w in ws)))
        s.off = []; n = 0
        for b in s.body: s.off.append(n); n += len(b)
        s.text = ''.join(s.body)
    def row(s, pos):
        import bisect; return bisect.bisect_right(s.off, pos) - 1
    def find(s, txt, start=0):
        n = norm(txt)
        for L in (60, 40, 25):
            k = n[:L]
            if len(k) >= min(L, 25):
                i = s.text.find(k, start)
                if i >= 0: return s.row(i)
        return None
    def number(s, r):
        for d in (0, -1, 1):  # number printed beside the first line
            if 0 <= r+d < len(s.head) and s.head[r+d] and s.head[r+d].isdigit(): return int(s.head[r+d])
        return None
BLOCK = {'dc-16': ('BMAT 2017', 34)}  # questions printed on another page than their shared passage
def check(it, papers, keys):
    out = []
    if it['id'] in BLOCK: n, q = BLOCK[it['id']]; return [(n, q, keys[n].get(q), keys[n].get(q))]
    for name, p in papers.items():
        r = p.find(it['passage'] or it['question'])
        if r is None: continue
        q = p.number(r); k = keys[name].get(q) if q else None
        if not k: out.append((name, q, None, None)); continue
        out.append((name, q, k, k))
    return out
if __name__ == '__main__':
    papers = {n: Paper(f) for n, (f, k) in PAPERS.items() if f.exists()}; keys = {n: load_key(k) for n, (f, k) in PAPERS.items()}
    print({n: len(k) for n, k in keys.items()})
    items = [i for f in sorted((R/'content/items').glob('*.json')) for i in json.loads(f.read_text()) if not i['type'].startswith('m_')]
    items += [i for y in (2019, 2020) for i in json.loads((R/f'content/mocks/tsa-{y}.json').read_text())['items']]
    stat = collections.Counter(); ver = {}
    for it in items:
        m = re.match(r'tsa-(\d{4})-(\d\d)', it['id'])
        if m:
            k = keys[f'TSA {m[1]}'].get(int(m[2])); res = [(f'TSA {m[1]}', int(m[2]), k, k)]
        else: res = check(it, papers, keys)
        good = [r for r in res if r[3]]
        if any(r[3] == it['answer'] for r in good): stat['agree'] += 1; ver[it['id']] = '{} Q{}'.format(*next(r for r in good if r[3] == it['answer'])[:2])
        elif good: stat['differ'] += 1; print('DIFF', it['id'], it['answer'], it['confidence'], good)
        else: stat['nokey'] += 1; print('NOKEY', it['id'], it['answer'], it['confidence'], res)
    print(dict(stat))
    if '--write' in sys.argv:  # record the matching key in each question
        for f in [*(R/'content/items').glob('*.json'), *(R/'content/mocks').glob('tsa-*.json')]:
            d = json.loads(f.read_text())
            for i in (d if isinstance(d, list) else d['items']):
                if i['id'] in ver: i['verified'] = ver[i['id']]; i['confidence'] = 'high'
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')

"""Check the question bank: run `python3 scripts/validate.py` from nuet-prep/."""
import json, pathlib, sys, collections
root = pathlib.Path(__file__).resolve().parent.parent
TYPES = {'main_conclusion','drawing_conclusion','assumption','flaw','strengthen','weaken','matching','principle','problem_solving',
  'm_number','m_ratio','m_algebra','m_equations','m_graphs','m_angles','m_mensuration','m_trig'}
errors, ids, conf = [], collections.Counter(), collections.Counter()
def check(item, where):
    i = item.get('id', '?'); ids[i] += 1
    keys = [o['key'] for o in item.get('options', [])]
    if item.get('type') not in TYPES: errors.append(f"{where}:{i} bad type {item.get('type')}")
    if item.get('answer') not in keys: errors.append(f"{where}:{i} answer {item.get('answer')} not in {keys}")
    if len(keys) != len(set(keys)) or len(keys) < 2: errors.append(f"{where}:{i} bad options {keys}")
    missing = [k for k in keys if k != item.get('answer') and k not in item.get('whyWrong', {})]
    if missing: errors.append(f"{where}:{i} whyWrong missing {missing}")
    if not item.get('explanation'): errors.append(f"{where}:{i} no explanation")
    img = item.get('image')
    if img and not (root / 'app/public' / img).exists(): errors.append(f"{where}:{i} image missing {img}")
    conf[item.get('confidence')] += 1
counts = {}
for f in sorted((root/'content/items').glob('*.json')):
    data = json.loads(f.read_text()); counts[f.stem] = len(data)
    for it in data: check(it, f.name)
for f in sorted([*(root/'content/mocks').glob('*.json'), *(root/'content/private/mocks').glob('*.json')]):
    m = json.loads(f.read_text()); counts['mock:'+m['id']] = len(m['items'])
    for it in m['items']: check(it, f.name)
for f in sorted((root/'content/theory').glob('*.json')):
    t = json.loads(f.read_text())
    if not t.get('cards'): errors.append(f"{f.name}: no cards")
errors += [f"duplicate id {i}" for i, n in ids.items() if n > 1]
print(json.dumps(counts, ensure_ascii=False), '| total', sum(counts.values()), '| confidence', dict(conf))
print('\n'.join(errors) or 'OK')
sys.exit(1 if errors else 0)

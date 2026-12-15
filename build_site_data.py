import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def read(name):
    raw = (Path('results') / name).read_bytes()
    return json.loads(gzip.decompress(raw) if name.endswith('.gz') else raw)


graphs = read('graphs.json'); conditions = read('conditions.json.gz')
matches = read('matches.json.gz'); controls = read('covariance-controls.json.gz')
summary = read('summary.json'); by_graph = defaultdict(list); rows_by_graph = defaultdict(list)
control_by_graph = defaultdict(list)
for c in conditions: by_graph[c['graph']].append(c)
for row in matches: rows_by_graph[row['graph']].append({k: v for k, v in row.items() if k != 'score'})
for row in controls: control_by_graph[row['graph']].append(row)
target = Path('site/graphs'); target.mkdir(parents=True, exist_ok=True)
index = []
for g in graphs:
    payload = {'graph': g, 'conditions': by_graph[g['id']], 'matches': rows_by_graph[g['id']], 'controls': control_by_graph[g['id']]}
    body = (json.dumps(payload, separators=(',', ':'), allow_nan=False) + '\n').encode()
    filename = g['id'] + '.json'; (target / filename).write_bytes(body)
    index.append({'id': g['id'], 'n': g['n'], 'edges': sum(map(sum, g['adjacency'])) // 2,
                  'asymmetric': len(g['asymmetric']), 'orbit_sizes': [len(o) for o in g['orbits']],
                  'degenerate': g['reference_degenerate'], 'file': 'graphs/' + filename,
                  'sha256': hashlib.sha256(body).hexdigest()})
primary = summary['primary']['per_graph']; graph_map = {g['id']: g for g in graphs}
first_loss = next(r['graph'] for r in summary['primary']['per_seed_pairs'] if r['seed']==20261215 and r['signed075_correct']<r['iid_correct'] and not graph_map[r['graph']]['reference_degenerate'])
ambiguous = next(g['id'] for g in graphs if not g['asymmetric'] and g['single_swap_asymmetric'])
degenerate = next(g['id'] for g in graphs if g['reference_degenerate'] and g['asymmetric'])
examples = [{'title': 'A structured correlation loss', 'graph': first_loss, 'arm': 'signed075'},
            {'title': 'A commuting control', 'graph': first_loss, 'arm': 'constant075'},
            {'title': 'Graph-only ambiguity', 'graph': ambiguous, 'arm': 'iid'},
            {'title': 'A repeated eigenspace', 'graph': degenerate, 'arm': 'iid'}]
payload = {'graphs': index, 'summary': summary, 'sensitivity': json.loads(Path('SENSITIVITY.json').read_text()),
           'examples': examples, 'source': 'Frozen first outcome; anonymous mathematical graphs and synthetic signals only',
           'protocol_commit': 'cb2dd01', 'first_outcome_commit': '5d99e22'}
Path('site/index.json').write_text(json.dumps(payload, separators=(',', ':'), allow_nan=False) + '\n')
print(json.dumps({'graph_files': len(index), 'examples': examples, 'source_matching_rows': len(matches)}))

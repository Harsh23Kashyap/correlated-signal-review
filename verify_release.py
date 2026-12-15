import gzip
import hashlib
import json
from fractions import Fraction
from pathlib import Path

root = Path(__file__).resolve().parent


def read(name):
    raw = (root / name).read_bytes()
    return json.loads(gzip.decompress(raw) if name.endswith('.gz') else raw)


for manifest in ['SCIENTIFIC_SEAL.json', 'WEBSITE_RELEASE.json']:
    for filename, digest in read(manifest).items():
        assert hashlib.sha256((root / filename).read_bytes()).hexdigest() == digest, filename
index = read('site/index.json'); summary = read('results/summary.json')
assert index['summary'] == summary and index['sensitivity'] == read('SENSITIVITY.json')
graphs = read('results/graphs.json'); conditions = read('results/conditions.json.gz')
matches = read('results/matches.json.gz'); controls = read('results/covariance-controls.json.gz')
assert [g['id'] for g in index['graphs']] == [g['id'] for g in graphs]
for entry, graph in zip(index['graphs'], graphs):
    body = (root / 'site' / entry['file']).read_bytes()
    assert hashlib.sha256(body).hexdigest() == entry['sha256']
    projection = json.loads(body); key = graph['id']
    assert projection['graph'] == graph
    assert projection['conditions'] == [c for c in conditions if c['graph'] == key]
    assert projection['matches'] == [{k: v for k, v in row.items() if k != 'score'} for row in matches if row['graph'] == key]
    assert projection['controls'] == [row for row in controls if row['graph'] == key]
assert len(list((root / 'site/graphs').glob('*.json'))) == 139
cohort = read('COHORT.json')
expected = {f'{phase}/{size}/{arm["id"]}/{choice}' for phase, size in [('population', 0), ('sample', 64), ('sample', 512), ('sample', 4096)] for arm in cohort['arms'] for choice in ['primary', 'full']}
assert set(summary['table']) == expected and len(expected) == 40
assert set(summary['privileged_covariance_control']) == {'/'.join(k.split('/')[:-1]) for k in expected}
graph_map = {g['id']: g for g in graphs}
pairs = [p for p in summary['primary']['per_seed_pairs'] if not graph_map[p['graph']]['reference_degenerate']]
eligible = {p['graph'] for p in pairs}; sensitivity = read('SENSITIVITY.json')
assert sensitivity['graphs'] == len(eligible) == 54 and sensitivity['graph_seed_pairs'] == len(pairs) == 162
for arm in ['iid', 'signed075']:
    mean = sum((Fraction(p[arm + '_correct'], p['total']) for p in pairs), Fraction(0)) / len(pairs)
    assert abs(sensitivity[arm + '_mean_accuracy'] - float(mean)) < 1e-12
assert abs(sensitivity['mean_difference'] - sensitivity['signed075_mean_accuracy'] + sensitivity['iid_mean_accuracy']) < 1e-12
runtime = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (root / 'site').rglob('*') if p.is_file()}
assert runtime == read('WEBSITE_RELEASE.json')
print(json.dumps({'status': 'passed', 'scientific_seals': len(read('SCIENTIFIC_SEAL.json')), 'runtime_files': len(runtime),
                  'graph_projections': len(graphs), 'matching_rows': len(matches), 'aggregate_groups': len(expected),
                  'projection': 'all saved conditions, matches and controls exactly projected; sensitivity independently aggregated'}))

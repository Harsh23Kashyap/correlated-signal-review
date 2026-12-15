import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path

import numpy as np


def read(folder, name):
    raw = (folder / name).read_bytes()
    return json.loads(gzip.decompress(raw) if name.endswith('.gz') else raw)


def compare(first, fresh):
    a = read(first, 'graphs.json'); b = read(fresh, 'graphs.json')
    graph_map = {g['id']: g for g in a}; errors = []
    def numeric(x, y):
        gap = float(np.max(np.abs(np.array(x) - np.array(y))))
        assert np.isfinite(gap) and gap <= 1e-8, gap
        errors.append(gap)
    assert [g['id'] for g in a] == [g['id'] for g in b]
    for x, y in zip(a, b):
        for key in ['adjacency', 'orbits', 'asymmetric', 'single_swap_symmetric', 'reference_degenerate']:
            assert x[key] == y[key], (x['id'], key)
        for key in ['laplacian', 'filter', 'reference_covariance', 'reference_eigenvalues']:
            numeric(x[key], y[key])
    sa = read(first, 'sufficient.json.gz'); sb = read(fresh, 'sufficient.json.gz')
    assert len(sa) == len(sb) == 1251
    for x, y in zip(sa, sb):
        for key in ['graph', 'seed', 'm', 'order', 'signs', 'streams']:
            assert x[key] == y[key]
        for key in ['zz', 'zc', 'cc', 'ww', 'zw', 'cw']:
            numeric(x[key], y[key])
    ca = read(first, 'conditions.json.gz'); cb = read(fresh, 'conditions.json.gz')
    assert len(ca) == len(cb) == 8340
    conditions = {c['id']: c for c in ca}
    degenerate = set()
    for x, y in zip(ca, cb):
        assert x['id'] == y['id'] and x['order'] == y['order'] and x['v'] == y['v']
        assert x['observed_degenerate'] == y['observed_degenerate']
        numeric(x['covariance'], y['covariance']); numeric(x['eigenvalues'], y['eigenvalues'])
        if x['observed_degenerate'] or graph_map[x['graph']]['reference_degenerate']:
            degenerate.add(x['id'])
    ma = read(first, 'matches.json.gz'); mb = read(fresh, 'matches.json.gz')
    assert len(ma) == len(mb) == 48060
    stable_checked = 0; degenerate_rows = 0; degenerate_assignment_changes = 0; tied_rows = 0
    for x, y in zip(ma, mb):
        assert (x['condition'], x['k']) == (y['condition'], y['k'])
        if x['condition'] in degenerate:
            degenerate_rows += 1
            degenerate_assignment_changes += x['assignment'] != y['assignment']
            continue
        numeric(x['score'], y['score']); numeric(x['objective'], y['objective'])
        numeric(x['assignment_gap'], y['assignment_gap'])
        if x['assignment_gap'] > 1e-8:
            assert x['assignment'] == y['assignment']
            stable_checked += 1
        else:
            tied_rows += 1
    controls_a = read(first, 'covariance-controls.json.gz'); controls_b = read(fresh, 'covariance-controls.json.gz')
    for x, y in zip(controls_a, controls_b):
        assert x['condition'] == y['condition']
        numeric(x['squared_frobenius_residual'], y['squared_frobenius_residual'])
        numeric(x['objective_gap'], y['objective_gap'])
        if x['objective_gap'] > 1e-8:
            assert x['assignment'] == y['assignment']
    return {'status': 'passed_registered_portability_rules', 'maximum_checked_numeric_difference': max(errors),
            'all_covariances_and_sufficient_moments_checked': True, 'total_matching_rows': len(ma),
            'nondegenerate_unique_assignments_equal': stable_checked, 'nondegenerate_near_tied_rows': tied_rows,
            'degenerate_rows_retained_not_required_to_have_same_basis': degenerate_rows,
            'degenerate_assignment_changes': degenerate_assignment_changes,
            'first_primary_mean_difference': read(first, 'summary.json')['primary']['mean_difference'],
            'fresh_primary_mean_difference': read(fresh, 'summary.json')['primary']['mean_difference'],
            'scope': 'Raw degenerate eigenvector assignments are platform dependent; not a full-byte/all-assignment reproducibility claim.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); assert not args.out.exists(), 'Use a new outcome directory.'
    subprocess.run([sys.executable, 'study.py', '--out', str(args.out)], check=True)
    subprocess.run([sys.executable, 'check_results.py', str(args.out), '--receipt', str(args.out / 'validation.json')], check=True)
    receipt = compare(Path('results'), args.out)
    (args.out / 'reproduction.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))

"""Reconstruct the cohort, signal moments and permutation optima independently."""
import argparse
import gzip
import hashlib
import itertools
import json
import math
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np

TOL = 1e-10
MAX_ERROR = 0.


def close(a, b):
    global MAX_ERROR
    x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    assert x.shape == y.shape
    error = float(np.max(np.abs(x - y))) if x.size else 0.
    assert math.isfinite(error) and error <= TOL, (error, x.shape)
    MAX_ERROR = max(MAX_ERROR, error)


def read(folder, name):
    body = (folder / name).read_bytes()
    return json.loads(gzip.decompress(body) if name.endswith('.gz') else body)


def truth(a):
    n = len(a); permutations = list(itertools.permutations(range(n)))
    automorphisms = [p for p in permutations if all(a[i][j] == a[p[i]][p[j]] for i in range(n) for j in range(n))]
    images = [sorted({p[i] for p in automorphisms}) for i in range(n)]
    orbits = sorted({tuple(group) for group in images})
    fixed = [i for i in range(n) if images[i] == [i]]
    swapped = set()
    for p in automorphisms:
        moved = [i for i in range(n) if p[i] != i]
        if len(moved) == 2:
            swapped.update(moved)
    return [list(o) for o in orbits], fixed, sorted(swapped), permutations


def check_accuracy(row, condition, graph):
    n = graph['n']; assignment = row['assignment']; order = condition['order']
    assert sorted(assignment) == list(range(n))
    correct = sum(assignment[i] == order[i] for i in range(n) if order[i] in graph['asymmetric'])
    eligible = len(graph['asymmetric'])
    orbits = {i: group for group in graph['orbits'] for i in group}
    expected = {'asymmetric_correct': correct, 'asymmetric_total': eligible,
                'asymmetric_accuracy': correct / eligible if eligible else None,
                'exact_correct': sum(assignment[i] == order[i] for i in range(n)),
                'orbit_compatible': sum(assignment[i] in orbits[order[i]] for i in range(n))}
    for key, value in expected.items():
        assert row[key] == value, (condition['id'], key)


def rng(index, seed, name):
    digest = hashlib.sha256(('order-signal-v1|%d|%d|%s' % (index, seed, name)).encode()).digest()
    integer = int.from_bytes(digest[:8], byteorder='little')
    return integer, np.random.Generator(np.random.PCG64(integer))


def check(folder):
    for name, digest in read(folder, 'manifest.json').items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
    cohort = json.loads(Path('COHORT.json').read_text())
    graphs = read(folder, 'graphs.json'); conditions = read(folder, 'conditions.json.gz')
    matches = read(folder, 'matches.json.gz'); controls = read(folder, 'covariance-controls.json.gz')
    sufficient = read(folder, 'sufficient.json.gz'); summary = read(folder, 'summary.json')
    assert [g['id'] for g in graphs] == [g['id'] for g in cohort['graphs']]
    graph_map = {g['id']: g for g in graphs}; condition_map = {c['id']: c for c in conditions}
    permutations = {}; covariance_candidates = {}
    for original, g in zip(cohort['graphs'], graphs):
        assert g['adjacency'] == original['adjacency'] and g['atlas_index'] == original['atlas_index']
        a = g['adjacency']; n = len(a)
        orbits, fixed, swaps, perms = truth(a)
        assert (g['orbits'], g['asymmetric'], g['single_swap_symmetric']) == (orbits, fixed, swaps)
        assert g['single_swap_asymmetric'] == sorted(set(range(n)) - set(swaps))
        laplacian = [[sum(a[i]) if i == j else -a[i][j] for j in range(n)] for i in range(n)]
        close(g['laplacian'], laplacian)
        h = np.linalg.solve(np.eye(n) + .1 * np.array(laplacian), np.eye(n)); close(h, g['filter'])
        c0 = np.linalg.matrix_power(h, 2) + .01 * np.eye(n); close(c0, g['reference_covariance'])
        v = np.array(g['reference_eigenvectors']); eigenvalues = np.array(g['reference_eigenvalues'])
        close(np.array(laplacian) @ v, v * eigenvalues); close(v.T @ v, np.eye(n))
        assert bool(np.any(np.diff(eigenvalues) <= TOL)) == g['reference_degenerate']
        permutations[g['id']] = np.array(perms)
        covariance_candidates[g['id']] = c0[permutations[g['id']][:, :, None], permutations[g['id']][:, None, :]]
    stats_map = {(s['graph'], s['seed'], s['m']): s for s in sufficient}
    assert len(stats_map) == 1251
    for g in graphs:
        for seed in cohort['seeds']:
            streams = {name: rng(g['atlas_index'], seed, name) for name in ['base', 'factor', 'noise', 'permutation', 'signs']}
            z = streams['base'][1].normal(size=(4096, g['n']))
            c = streams['factor'][1].normal(size=4096)
            w = streams['noise'][1].normal(size=(4096, g['n']))
            order = streams['permutation'][1].permutation(g['n']).tolist()
            signs = [-1.] * (g['n'] // 2) + [1.] * (g['n'] - g['n'] // 2)
            signs = np.array(signs); streams['signs'][1].shuffle(signs)
            for m in cohort['sample_sizes']:
                s = stats_map[g['id'], seed, m]
                assert s['streams'] == {name: pair[0] for name, pair in streams.items()}
                assert s['order'] == order and s['signs'] == signs.tolist()
                close(s['zz'], np.einsum('mi,mj->ij', z[:m], z[:m]) / m)
                close(s['ww'], np.einsum('mi,mj->ij', w[:m], w[:m]) / m)
                close(s['zw'], np.einsum('mi,mj->ij', z[:m], w[:m]) / m)
                close(s['zc'], np.einsum('mi,m->i', z[:m], c[:m]) / m)
                close(s['cw'], np.einsum('m,mi->i', c[:m], w[:m]) / m)
                close(s['cc'], math.fsum(float(v * v) for v in c[:m]) / m)
    expected_conditions = {(g['id'], seed, arm['id'], phase, m)
                           for g in graphs for seed in cohort['seeds'] for arm in cohort['arms']
                           for phase, m in [('population', 0)] + [('sample', m) for m in cohort['sample_sizes']]}
    seen = set(); arm_map = {a['id']: a for a in cohort['arms']}
    for c in conditions:
        token = (c['graph'], c['seed'], c['arm'], c['phase'], c['m']); assert token in expected_conditions and token not in seen; seen.add(token)
        assert c['id'] == '|'.join(map(str, token))
        g = graph_map[c['graph']]; n = g['n']; h = np.array(g['filter']); l = np.array(g['laplacian']); arm = arm_map[c['arm']]
        s = stats_map[g['id'], c['seed'], 64]
        assert c['order'] == s['order'] and c['inverse_order'] == np.argsort(s['order']).tolist()
        v = np.ones(n) if arm['vector'] == 'ones' else np.array(s['signs'])
        assert c['v'] == v.tolist() and c['r'] == arm['r']; r = arm['r']
        sigma = (1 - r) * np.eye(n) + r * np.outer(v, v)
        close(c['commutator_frobenius'], math.sqrt(sum(float(t * t) for t in (sigma @ l - l @ sigma).ravel())))
        if c['phase'] == 'population':
            full = h @ sigma @ h + .01 * np.eye(n)
        else:
            s = stats_map[g['id'], c['seed'], c['m']]
            zz, ww, zw = (np.array(s[key]) for key in ['zz', 'ww', 'zw'])
            zc, cw = (np.array(s[key]) for key in ['zc', 'cw'])
            input_moment = (1 - r) * zz + r * s['cc'] * np.outer(v, v) + math.sqrt(r * (1 - r)) * (np.outer(zc, v) + np.outer(v, zc))
            cross = math.sqrt(1 - r) * h @ zw + math.sqrt(r) * np.outer(h @ v, cw)
            full = h @ input_moment @ h + .01 * ww + .1 * (cross + cross.T)
        close(c['covariance'], full[np.ix_(c['order'], c['order'])])
        observed = np.array(c['covariance']); u = np.array(c['eigenvectors']); values = np.array(c['eigenvalues'])
        assert np.all(values >= -TOL) and np.all(np.diff(values) <= TOL)
        close(observed @ u, u * values); close(u.T @ u, np.eye(n))
        assert bool(np.any(-np.diff(values) <= TOL)) == c['observed_degenerate']
    assert seen == expected_conditions and len(seen) == 8340
    match_keys = set(); by_condition = defaultdict(list)
    for row in matches:
        c = condition_map[row['condition']]; g = graph_map[c['graph']]; n = g['n']; k = row['k']
        key = (c['id'], k); assert key not in match_keys and 1 <= k <= n; match_keys.add(key)
        u, v = c['eigenvectors'], g['reference_eigenvectors']
        score = [[math.fsum(abs(u[i][t]) * abs(v[j][t]) for t in range(k)) for j in range(n)] for i in range(n)]
        close(row['score'], score)
        perms = permutations[g['id']]
        values = np.array(score)[np.arange(n)[None, :], perms].sum(axis=1)
        ranked = np.sort(values)
        close(row['objective'], math.fsum(score[i][row['assignment'][i]] for i in range(n)))
        close(row['objective'], ranked[-1]); close(row['assignment_gap'], ranked[-1] - ranked[-2])
        eligible = [i for i in range(n) if c['order'][i] in g['asymmetric']]
        if eligible:
            margin = min(score[i][c['order'][i]] - max(score[i][j] for j in range(n) if j != c['order'][i]) for i in eligible)
            close(row['oracle_row_margin'], margin)
        else:
            assert row['oracle_row_margin'] is None
        check_accuracy(row, c, g); by_condition[c['id']].append(row)
    assert match_keys == {(c['id'], k) for c in conditions for k in range(1, graph_map[c['graph']]['n'] + 1)}
    assert len(match_keys) == 48060
    control_keys = set()
    for row in controls:
        c = condition_map[row['condition']]; g = graph_map[c['graph']]
        assert c['id'] not in control_keys; control_keys.add(c['id'])
        residuals = np.square(covariance_candidates[g['id']] - np.array(c['covariance'])).sum(axis=(1, 2)); ranked = np.sort(residuals)
        close(row['squared_frobenius_residual'], ranked[0]); close(row['objective_gap'], ranked[1] - ranked[0])
        c0 = np.array(g['reference_covariance']); p = row['assignment']
        close(row['squared_frobenius_residual'], math.fsum((float(c0[p[i], p[j]]) - c['covariance'][i][j]) ** 2 for i in range(g['n']) for j in range(g['n'])))
        check_accuracy(row, c, g)
    assert control_keys == set(condition_map)
    for group, actual in summary['table'].items():
        phase, size, arm, choice = group.split('/')
        rows = [r for r in matches if (condition_map[r['condition']]['phase'], str(condition_map[r['condition']]['m']), condition_map[r['condition']]['arm']) == (phase, size, arm)
                and r['k'] == graph_map[r['graph']]['n'] - (1 if choice == 'primary' else 0)]
        eligible = [r for r in rows if r['asymmetric_total']]
        assert actual['rows'] == len(rows) and actual['eligible_rows'] == len(eligible)
        close(actual['mean_asymmetric_accuracy'], float(sum((Fraction(r['asymmetric_correct'], r['asymmetric_total']) for r in eligible), Fraction(0)) / len(eligible)))
        assert actual['asymmetric_correct'] == sum(r['asymmetric_correct'] for r in rows)
        assert actual['asymmetric_total'] == sum(r['asymmetric_total'] for r in rows)
        assert actual['nonpositive_oracle_margin'] == sum(r['oracle_row_margin'] is not None and r['oracle_row_margin'] <= TOL for r in rows)
        assert actual['near_tied_assignment'] == sum(r['assignment_gap'] <= TOL for r in rows)
    assert summary['graphs'] == 139 and summary['conditions'] == 8340 and summary['matching_rows'] == 48060
    assert summary['graphs_with_exact_asymmetric_vertices'] == sum(bool(g['asymmetric']) for g in graphs)
    assert summary['graphs_where_single_swap_overestimates_asymmetry'] == sum(g['asymmetric'] != g['single_swap_asymmetric'] for g in graphs)
    assert summary['reference_degenerate_graphs'] == sum(g['reference_degenerate'] for g in graphs)
    assert summary['observed_degenerate_conditions'] == sum(c['observed_degenerate'] for c in conditions)
    primary = summary['primary']; graph_diffs = []; seed_diffs = []
    pair_lookup = {(g['id'], seed, arm): next(r for r in by_condition[f'{g["id"]}|{seed}|{arm}|sample|512'] if r['k'] == g['n'] - 1)
                   for g in graphs for seed in cohort['seeds'] for arm in ['iid', 'signed075']}
    expected_pairs = []; expected_differences = []
    for g in graphs:
        if not g['asymmetric']: continue
        delta = 0
        for seed in cohort['seeds']:
            a = pair_lookup[g['id'], seed, 'iid']['asymmetric_correct']; b = pair_lookup[g['id'], seed, 'signed075']['asymmetric_correct']
            seed_diffs.append(b - a); delta += b - a
            expected_pairs.append({'graph': g['id'], 'seed': seed, 'iid_correct': a, 'signed075_correct': b, 'total': len(g['asymmetric'])})
        graph_diffs.append(Fraction(delta, 3 * len(g['asymmetric'])))
        expected_differences.append({'graph': g['id'], 'n': g['n'], 'difference': delta / (3 * len(g['asymmetric'])), 'correct_count_difference_sum': delta, 'asymmetric_vertices': len(g['asymmetric'])})
    assert primary['per_seed_pairs'] == expected_pairs and primary['per_graph'] == expected_differences
    close(primary['mean_difference'], float(sum(graph_diffs) / len(graph_diffs)))
    assert primary['eligible_graphs'] == len(graph_diffs)
    assert primary['graph_win_tie_loss'] == [sum(v > 0 for v in graph_diffs), sum(v == 0 for v in graph_diffs), sum(v < 0 for v in graph_diffs)]
    assert primary['graph_seed_win_tie_loss'] == [sum(v > 0 for v in seed_diffs), sum(v == 0 for v in seed_diffs), sum(v < 0 for v in seed_diffs)]
    for group, actual in summary['privileged_covariance_control'].items():
        phase, size, arm = group.split('/')
        rows = [r for r in controls if (condition_map[r['condition']]['phase'], str(condition_map[r['condition']]['m']), condition_map[r['condition']]['arm']) == (phase, size, arm)]
        eligible = [Fraction(r['asymmetric_correct'], r['asymmetric_total']) for r in rows if r['asymmetric_total']]
        assert actual['rows'] == len(rows)
        close(actual['mean_asymmetric_accuracy'], float(sum(eligible) / len(eligible)))
        assert actual['near_tied_objective'] == sum(r['objective_gap'] <= TOL for r in rows)
    return {'status': 'passed', 'graphs': len(graphs), 'conditions': len(conditions), 'matching_rows': len(matches),
            'sufficient_moment_records': len(sufficient), 'maximum_absolute_residual': MAX_ERROR,
            'independent_checks': ['exhaustive automorphisms', 'regenerated PCG64 streams', 'expanded signal covariance',
                                   'eigen residuals and orthogonality', 'scalar-loop scores', 'all permutation objectives',
                                   'identity/orbit counts', 'full covariance minima', 'exact rational primary summary']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('folder', type=Path); parser.add_argument('--receipt', type=Path)
    args = parser.parse_args(); result = check(args.folder)
    if args.receipt: args.receipt.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))

"""Finite correlated-excitation study; all signals and identities are synthetic."""
import argparse
import gzip
import hashlib
import itertools
import json
from collections import defaultdict
from pathlib import Path

import networkx as nx
import numpy as np
from scipy.optimize import linear_sum_assignment

TOL = 1e-10


def seed_value(index, seed, stream):
    raw = f'order-signal-v1|{index}|{seed}|{stream}'.encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], 'little')


def topology(record):
    a = np.array(record['adjacency'], dtype=int)
    n = len(a)
    g = nx.from_numpy_array(a)
    images = [set([i]) for i in range(n)]
    for mapping in nx.isomorphism.GraphMatcher(g, g).isomorphisms_iter():
        for i in range(n):
            images[i].add(mapping[i])
    orbits = sorted({tuple(sorted(s)) for s in images})
    asymmetric = [i for i in range(n) if len(images[i]) == 1]
    swaps = set()
    for i, j in itertools.combinations(range(n), 2):
        p = list(range(n)); p[i], p[j] = p[j], p[i]
        if np.array_equal(a, a[np.ix_(p, p)]):
            swaps.update([i, j])
    laplacian = np.diag(a.sum(axis=1)) - a
    eigenvalues, eigenvectors = np.linalg.eigh(laplacian)
    h = np.linalg.inv(np.eye(n) + .1 * laplacian)
    reference_covariance = h @ h + .01 * np.eye(n)
    return {**record, 'orbits': [list(o) for o in orbits], 'asymmetric': asymmetric,
            'single_swap_symmetric': sorted(swaps),
            'single_swap_asymmetric': sorted(set(range(n)) - swaps),
            'laplacian': laplacian.tolist(), 'reference_eigenvalues': eigenvalues.tolist(),
            'reference_eigenvectors': eigenvectors.tolist(), 'filter': h.tolist(),
            'reference_covariance': reference_covariance.tolist(),
            'reference_degenerate': bool(np.any(np.diff(eigenvalues) <= TOL))}


def signal_streams(record, seed):
    n = record['n']; index = record['atlas_index']
    seeds = {s: seed_value(index, seed, s) for s in ['base', 'factor', 'noise', 'permutation', 'signs']}
    rng = lambda s: np.random.Generator(np.random.PCG64(seeds[s]))
    z = rng('base').standard_normal((4096, n))
    factor = rng('factor').standard_normal(4096)
    noise = rng('noise').standard_normal((4096, n))
    order = rng('permutation').permutation(n)
    signs = np.array([-1.] * (n // 2) + [1.] * (n - n // 2))
    rng('signs').shuffle(signs)
    return z, factor, noise, order, signs, seeds


def stats(z, c, w, m):
    z, c, w = z[:m], c[:m], w[:m]
    return {'zz': (z.T @ z / m).tolist(), 'zc': (z.T @ c / m).tolist(),
            'cc': float(c @ c / m), 'ww': (w.T @ w / m).tolist(),
            'zw': (z.T @ w / m).tolist(), 'cw': (c @ w / m).tolist()}


def accuracy(assignment, order, graph):
    fixed = set(graph['asymmetric'])
    eligible = [i for i, ref in enumerate(order) if ref in fixed]
    correct = sum(int(assignment[i] == order[i]) for i in eligible)
    orbits = {v: set(group) for group in graph['orbits'] for v in group}
    return {'asymmetric_correct': correct, 'asymmetric_total': len(eligible),
            'asymmetric_accuracy': correct / len(eligible) if eligible else None,
            'exact_correct': sum(int(assignment[i] == order[i]) for i in range(len(order))),
            'orbit_compatible': sum(int(assignment[i] in orbits[order[i]]) for i in range(len(order)))}


def solve(condition, graph, permutations):
    covariance = np.array(condition['covariance'])
    values, vectors = np.linalg.eigh(covariance)
    values = values[::-1]; vectors = vectors[:, ::-1]
    condition['eigenvalues'] = values.tolist(); condition['eigenvectors'] = vectors.tolist()
    condition['observed_degenerate'] = bool(np.any(-np.diff(values) <= TOL))
    reference = np.array(graph['reference_eigenvectors'])
    n = graph['n']; order = condition['order']; rows = np.arange(n)[None, :]
    matches = []
    for k in range(1, n + 1):
        score = np.abs(vectors[:, :k]) @ np.abs(reference[:, :k]).T
        anonymous, ref = linear_sum_assignment(score, maximize=True)
        assignment = ref[np.argsort(anonymous)].tolist()
        objectives = score[rows, permutations].sum(axis=1)
        ranked = np.sort(objectives)
        actual = accuracy(assignment, order, graph)
        margins = [score[i, order[i]] - max(score[i, j] for j in range(n) if j != order[i])
                   for i in range(n) if order[i] in graph['asymmetric']]
        matches.append({'condition': condition['id'], 'graph': graph['id'], 'k': k,
                        'score': score.tolist(), 'assignment': assignment,
                        'objective': float(sum(score[i, assignment[i]] for i in range(n))),
                        'assignment_gap': float(ranked[-1] - ranked[-2]),
                        'oracle_row_margin': float(min(margins)) if margins else None, **actual})
    c0 = np.array(graph['reference_covariance'])
    candidate_covariances = c0[permutations[:, :, None], permutations[:, None, :]]
    residuals = ((candidate_covariances - covariance) ** 2).sum(axis=(1, 2))
    best = int(np.argmin(residuals)); sorted_residuals = np.sort(residuals)
    assignment = permutations[best].tolist()
    control = {'condition': condition['id'], 'graph': graph['id'], 'assignment': assignment,
               'squared_frobenius_residual': float(residuals[best]),
               'objective_gap': float(sorted_residuals[1] - sorted_residuals[0]),
               'information': 'privileged known-filter iid-scale reference; misspecified under correlation',
               **accuracy(assignment, order, graph)}
    return matches, control


def summary(graphs, conditions, matches, controls):
    graph_map = {g['id']: g for g in graphs}; condition_map = {c['id']: c for c in conditions}
    by_condition = defaultdict(list)
    for row in matches:
        by_condition[row['condition']].append(row)
    groups = defaultdict(list)
    for row in matches:
        c = condition_map[row['condition']]; n = graph_map[row['graph']]['n']
        for choice in ['primary' if row['k'] == n - 1 else None, 'full' if row['k'] == n else None]:
            if choice:
                groups[f'{c["phase"]}/{c["m"]}/{c["arm"]}/{choice}'].append(row)
    table = {}
    for name, rows in sorted(groups.items()):
        eligible = [r for r in rows if r['asymmetric_accuracy'] is not None]
        table[name] = {'rows': len(rows), 'eligible_rows': len(eligible),
                       'mean_asymmetric_accuracy': float(np.mean([r['asymmetric_accuracy'] for r in eligible])) if eligible else None,
                       'asymmetric_correct': sum(r['asymmetric_correct'] for r in rows),
                       'asymmetric_total': sum(r['asymmetric_total'] for r in rows),
                       'nonpositive_oracle_margin': sum(r['oracle_row_margin'] is not None and r['oracle_row_margin'] <= TOL for r in rows),
                       'near_tied_assignment': sum(r['assignment_gap'] <= TOL for r in rows)}
    lookup = {(r['graph'], condition_map[r['condition']]['seed'], condition_map[r['condition']]['arm']): r
              for r in matches if condition_map[r['condition']]['phase'] == 'sample'
              and condition_map[r['condition']]['m'] == 512 and r['k'] == graph_map[r['graph']]['n'] - 1}
    differences = []; seed_differences = []; pairs = []
    for g in graphs:
        if not g['asymmetric']:
            continue
        changes = []
        for seed in [20261215, 20261216, 20261217]:
            a = lookup[g['id'], seed, 'iid']; b = lookup[g['id'], seed, 'signed075']
            delta = b['asymmetric_correct'] - a['asymmetric_correct']
            changes.append(delta); seed_differences.append(delta)
            pairs.append({'graph': g['id'], 'seed': seed, 'iid_correct': a['asymmetric_correct'],
                          'signed075_correct': b['asymmetric_correct'], 'total': len(g['asymmetric'])})
        differences.append({'graph': g['id'], 'n': g['n'], 'difference': sum(changes) / (3 * len(g['asymmetric'])),
                            'correct_count_difference_sum': sum(changes), 'asymmetric_vertices': len(g['asymmetric'])})
    control_groups = defaultdict(list)
    for row in controls:
        c = condition_map[row['condition']]
        control_groups[f'{c["phase"]}/{c["m"]}/{c["arm"]}'].append(row)
    control_summary = {}
    for key, rows in sorted(control_groups.items()):
        eligible = [r['asymmetric_accuracy'] for r in rows if r['asymmetric_accuracy'] is not None]
        control_summary[key] = {'rows': len(rows), 'mean_asymmetric_accuracy': float(np.mean(eligible)) if eligible else None,
                                'near_tied_objective': sum(r['objective_gap'] <= TOL for r in rows)}
    return {'scope': 'Constructed small graphs and synthetic signals; no real-person identities or population claim',
            'graphs': len(graphs), 'conditions': len(conditions), 'matching_rows': len(matches),
            'graph_counts': {str(n): sum(g['n'] == n for g in graphs) for n in [4, 5, 6]},
            'graphs_with_exact_asymmetric_vertices': sum(bool(g['asymmetric']) for g in graphs),
            'graphs_where_single_swap_overestimates_asymmetry': sum(g['asymmetric'] != g['single_swap_asymmetric'] for g in graphs),
            'reference_degenerate_graphs': sum(g['reference_degenerate'] for g in graphs),
            'observed_degenerate_conditions': sum(c['observed_degenerate'] for c in conditions),
            'table': table, 'privileged_covariance_control': control_summary,
            'primary': {'definition': 'signed075 minus iid, M512, K=n-1, equal graph weight after seed averaging',
                        'eligible_graphs': len(differences), 'per_graph': differences, 'per_seed_pairs': pairs,
                        'mean_difference': float(np.mean([r['difference'] for r in differences])),
                        'graph_win_tie_loss': [sum(d['correct_count_difference_sum'] > 0 for d in differences),
                                              sum(d['correct_count_difference_sum'] == 0 for d in differences),
                                              sum(d['correct_count_difference_sum'] < 0 for d in differences)],
                        'graph_seed_win_tie_loss': [sum(d > 0 for d in seed_differences), sum(d == 0 for d in seed_differences), sum(d < 0 for d in seed_differences)]}}


def save(path, value):
    body = (json.dumps(value, separators=(',', ':'), allow_nan=False) + '\n').encode()
    path.write_bytes(gzip.compress(body, mtime=0) if path.suffix == '.gz' else body)


def run(out):
    out.mkdir(exist_ok=False, parents=True)
    cohort = json.loads(Path('COHORT.json').read_text())
    graphs = [topology(r) for r in cohort['graphs']]
    conditions = []; matches = []; controls = []; sufficient = []
    for g in graphs:
        n = g['n']; h = np.array(g['filter']); laplacian = np.array(g['laplacian'])
        permutations = np.array(list(itertools.permutations(range(n))))
        for seed in cohort['seeds']:
            z, factor, noise, order, signs, streams = signal_streams(g, seed)
            for m in cohort['sample_sizes']:
                sufficient.append({'graph': g['id'], 'seed': seed, 'm': m, 'streams': streams,
                                   'order': order.tolist(), 'signs': signs.tolist(), **stats(z, factor, noise, m)})
            for arm in cohort['arms']:
                r = arm['r']; v = np.ones(n) if arm['vector'] == 'ones' else signs
                sigma = (1 - r) * np.eye(n) + r * np.outer(v, v)
                samples = (np.sqrt(1 - r) * z + np.sqrt(r) * factor[:, None] * v) @ h + .1 * noise
                for phase, m in [('population', 0)] + [('sample', m) for m in cohort['sample_sizes']]:
                    c = h @ sigma @ h + .01 * np.eye(n) if phase == 'population' else samples[:m].T @ samples[:m] / m
                    anonymous = c[np.ix_(order, order)]
                    key = f'{g["id"]}|{seed}|{arm["id"]}|{phase}|{m}'
                    condition = {'id': key, 'graph': g['id'], 'seed': seed, 'arm': arm['id'], 'phase': phase, 'm': m,
                                 'r': r, 'v': v.tolist(), 'order': order.tolist(), 'inverse_order': np.argsort(order).tolist(),
                                 'covariance': anonymous.tolist(),
                                 'commutator_frobenius': float(np.linalg.norm(sigma @ laplacian - laplacian @ sigma))}
                    rows, control = solve(condition, g, permutations)
                    conditions.append(condition); matches.extend(rows); controls.append(control)
    assert len(graphs) == 139 and len(conditions) == 8340 and len(matches) == 48060 and len(sufficient) == 1251
    for name, value in [('graphs.json', graphs), ('conditions.json.gz', conditions), ('matches.json.gz', matches),
                        ('covariance-controls.json.gz', controls), ('sufficient.json.gz', sufficient),
                        ('summary.json', summary(graphs, conditions, matches, controls))]:
        save(out / name, value)
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())}
    save(out / 'manifest.json', manifest)
    print(json.dumps({'status': 'terminal', 'graphs': len(graphs), 'conditions': len(conditions), 'matches': len(matches), 'files': manifest}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    run(parser.parse_args().out)

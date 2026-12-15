const cache = new Map();
export function permutations(n) {
  if (!Number.isInteger(n) || n < 1 || n > 6)
    throw Error("This census has 1–6 vertices.");
  if (cache.has(n)) return cache.get(n);
  const walk = (prefix, rest) =>
    rest.length
      ? rest.flatMap((v, i) =>
          walk(
            [...prefix, v],
            rest.filter((_, j) => i !== j),
          ),
        )
      : [prefix];
  const result = walk(
    [],
    Array.from({ length: n }, (_, i) => i),
  );
  cache.set(n, result);
  return result;
}
function count(assignment, order, graph) {
  const fixed = new Set(graph.asymmetric),
    n = graph.n;
  if (
    assignment.length !== n ||
    [...assignment].sort((a, b) => a - b).some((v, i) => v !== i)
  )
    throw Error("Invalid saved assignment.");
  let correct = 0,
    exact = 0,
    orbitCompatible = 0;
  for (let i = 0; i < n; i++) {
    const same = assignment[i] === order[i];
    exact += +same;
    if (fixed.has(order[i])) correct += +same;
    orbitCompatible += +graph.orbits
      .find((o) => o.includes(order[i]))
      .includes(assignment[i]);
  }
  return {
    asymmetric_correct: correct,
    asymmetric_total: fixed.size,
    asymmetric_accuracy: fixed.size ? correct / fixed.size : null,
    exact_correct: exact,
    orbit_compatible: orbitCompatible,
  };
}
export function inspect(graph, condition, row) {
  const n = graph.n,
    k = row.k;
  if (
    !Number.isInteger(k) ||
    k < 1 ||
    k > n ||
    row.condition !== condition.id ||
    graph.id !== condition.graph
  )
    throw Error("Saved case and K do not match.");
  const u = condition.eigenvectors,
    v = graph.reference_eigenvectors;
  const score = Array.from({ length: n }, (_, i) =>
    Array.from({ length: n }, (_, j) =>
      Array.from(
        { length: k },
        (_, t) => Math.abs(u[i][t]) * Math.abs(v[j][t]),
      ).reduce((a, b) => a + b, 0),
    ),
  );
  if (score.flat().some((x) => !Number.isFinite(x)))
    throw Error("Non-finite score.");
  const objectives = permutations(n)
    .map((p) => p.reduce((s, j, i) => s + score[i][j], 0))
    .sort((a, b) => b - a);
  const objective = row.assignment.reduce((s, j, i) => s + score[i][j], 0);
  if (Math.abs(objective - objectives[0]) > 1e-10)
    throw Error("Saved assignment is not an optimum.");
  const margins = condition.order.flatMap((ref, i) =>
    graph.asymmetric.includes(ref)
      ? [score[i][ref] - Math.max(...score[i].filter((_, j) => j !== ref))]
      : [],
  );
  return {
    score,
    objective,
    assignment_gap: objectives[0] - objectives[1],
    oracle_row_margin: margins.length ? Math.min(...margins) : null,
    ...count(row.assignment, condition.order, graph),
  };
}
export function covarianceControl(graph, condition, row) {
  if (row.condition !== condition.id) throw Error("Wrong covariance control.");
  const n = graph.n,
    reference = graph.reference_covariance,
    c = condition.covariance;
  const objective = (p) =>
    p.reduce(
      (sum, ref, i) =>
        sum +
        p.reduce(
          (s, other, j) => s + (reference[ref][other] - c[i][j]) ** 2,
          0,
        ),
      0,
    );
  const values = permutations(n)
    .map(objective)
    .sort((a, b) => a - b);
  const actual = objective(row.assignment);
  if (Math.abs(actual - values[0]) > 1e-10)
    throw Error("Saved covariance control is not optimal.");
  return {
    squared_frobenius_residual: actual,
    objective_gap: values[1] - values[0],
    ...count(row.assignment, condition.order, graph),
  };
}

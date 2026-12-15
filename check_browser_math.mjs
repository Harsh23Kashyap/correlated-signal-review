import fs from "node:fs";
import zlib from "node:zlib";
import assert from "node:assert/strict";
import { inspect, covarianceControl, permutations } from "./site/math.mjs";
const read = (name) =>
  JSON.parse(
    name.endsWith(".gz")
      ? zlib.gunzipSync(fs.readFileSync("results/" + name))
      : fs.readFileSync("results/" + name),
  );
const graphs = new Map(read("graphs.json").map((g) => [g.id, g])),
  conditions = new Map(read("conditions.json.gz").map((c) => [c.id, c]));
let max = 0,
  fields = 0;
function close(x, y) {
  if (x === null || y === null) {
    assert.equal(x, y);
    return;
  }
  const error = Math.abs(x - y);
  assert.ok(Number.isFinite(error) && error <= 1e-10, error);
  max = Math.max(max, error);
  fields++;
}
const rows = read("matches.json.gz");
for (const row of rows) {
  const got = inspect(
    graphs.get(row.graph),
    conditions.get(row.condition),
    row,
  );
  for (let i = 0; i < got.score.length; i++)
    for (let j = 0; j < got.score.length; j++)
      close(got.score[i][j], row.score[i][j]);
  for (const key of [
    "objective",
    "assignment_gap",
    "oracle_row_margin",
    "asymmetric_accuracy",
  ])
    close(got[key], row[key]);
  for (const key of [
    "asymmetric_correct",
    "asymmetric_total",
    "exact_correct",
    "orbit_compatible",
  ])
    assert.equal(got[key], row[key]);
}
const controls = read("covariance-controls.json.gz");
for (const row of controls) {
  const got = covarianceControl(
    graphs.get(row.graph),
    conditions.get(row.condition),
    row,
  );
  for (const key of [
    "squared_frobenius_residual",
    "objective_gap",
    "asymmetric_accuracy",
  ])
    close(got[key], row[key]);
  for (const key of [
    "asymmetric_correct",
    "asymmetric_total",
    "exact_correct",
    "orbit_compatible",
  ])
    assert.equal(got[key], row[key]);
}
assert.throws(() => permutations(7));
assert.throws(() =>
  inspect([...graphs.values()][0], [...conditions.values()][0], { k: 0 }),
);
console.log(
  JSON.stringify({
    status: "passed",
    matching_rows: rows.length,
    covariance_controls: controls.length,
    numeric_fields: fields,
    maximum_absolute_difference: max,
    scope:
      "Browser reconstructs saved scores and optima; it preserves the saved Hungarian choice rather than inventing stable ties.",
  }),
);

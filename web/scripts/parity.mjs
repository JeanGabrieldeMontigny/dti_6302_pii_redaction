// Model-level parity check: the exported TF.js model must reproduce Keras' probabilities.
//
//   node web/scripts/parity.mjs artifacts/web_models/<model_version>
//
// Uses the pure-JavaScript backend (what the browser falls back to), loads model.json and the
// weights from disk, runs the windows stored in parity_fixture.json (written by the exporter
// from the Keras model), and fails if any probability differs by more than TOLERANCE.
import fs from "node:fs";
import path from "node:path";
import * as tf from "@tensorflow/tfjs";

const TOLERANCE = 1e-4;

async function loadModel(dir) {
  const json = JSON.parse(fs.readFileSync(path.join(dir, "model.json"), "utf8"));
  const group = json.weightsManifest[0];
  const bin = fs.readFileSync(path.join(dir, group.paths[0]));
  const weightData = bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength);
  return tf.loadLayersModel(
    tf.io.fromMemory({ modelTopology: json.modelTopology, weightSpecs: group.weights, weightData }),
  );
}

async function main() {
  const dir = process.argv[2];
  if (!dir) throw new Error("usage: node web/scripts/parity.mjs <exported model dir>");
  await tf.setBackend("cpu");
  const model = await loadModel(dir);
  const fixture = JSON.parse(fs.readFileSync(path.join(dir, "parity_fixture.json"), "utf8"));
  const ids = tf.tensor2d(fixture.ids, undefined, "int32");
  const t0 = performance.now();
  const probs = model.predict(ids);
  const got = await probs.array();
  const ms = performance.now() - t0;

  let maxDiff = 0;
  let argmaxMismatch = 0;
  let positions = 0;
  fixture.probs.forEach((win, w) =>
    win.forEach((row, c) => {
      const out = got[w][c];
      let bestK = 0;
      let bestJ = 0;
      row.forEach((p, k) => {
        maxDiff = Math.max(maxDiff, Math.abs(p - out[k]));
        if (p > row[bestK]) bestK = k;
        if (out[k] > out[bestJ]) bestJ = k;
      });
      positions += 1;
      // A different top tag only counts when it is meaningfully worse in the reference
      // (near-ties, e.g. from an untrained model, may flip either way).
      if (row[bestJ] < row[bestK] - TOLERANCE) argmaxMismatch += 1;
    }),
  );
  const result = {
    backend: tf.getBackend(),
    windows: fixture.ids.length,
    window: fixture.window,
    positions,
    max_abs_diff: maxDiff,
    argmax_mismatches: argmaxMismatch,
    ms_per_window: ms / fixture.ids.length,
    pass: maxDiff <= TOLERANCE && argmaxMismatch === 0,
  };
  console.log(JSON.stringify(result));
  if (!result.pass) process.exit(1);
}

main().catch((err) => {
  console.error(err);
  process.exit(2);
});

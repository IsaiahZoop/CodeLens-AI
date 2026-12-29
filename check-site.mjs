import assert from "node:assert/strict";
import { readFileSync, statSync } from "node:fs";
const read = (name) => readFileSync("dist/" + name, "utf8");
const assets = [...read("index.html").matchAll(/(?:src|href)="([^"]+)"/g)]
  .map((m) => m[1])
  .filter((p) => !p.startsWith("data:"));
assert(assets.some((p) => p.endsWith(".js")));
for (const file of assets) assert(file.startsWith("./"), file);
for (const file of [
  ...assets,
  "worker.js",
  "notices.txt",
  "python/features.py",
  "python/boost_rank.py",
  "python/pyodide.js",
  "python/pyodide.asm.js",
  "python/pyodide-lock.json",
  "python/python_stdlib.zip",
]) {
  assert(statSync("dist/" + file).size > 0, file);
}
assert(WebAssembly.validate(readFileSync("dist/python/pyodide.asm.wasm")));
const model = JSON.parse(read("python/boost_model.json"));
assert.equal(model.features.length, 73);
assert(model.trees.length > 0);
console.log("Relative URLs, worker, runtime, model and notices verified.");

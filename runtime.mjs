import { copyFileSync as copy, mkdirSync } from "node:fs";
mkdirSync("dist/python", { recursive: true });
for (const f of [
  "pyodide.js",
  "pyodide.asm.js",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
  "pyodide-lock.json",
])
  copy("node_modules/pyodide/" + f, "dist/python/" + f);
for (const f of ["features.py", "boost_rank.py", "boost_model.json"])
  copy(f, "dist/python/" + f);
copy("worker.js", "dist/worker.js");

import { readFileSync, writeFileSync } from "node:fs";
const read = (path) => readFileSync(path, "utf8");
const texts = [
  "Pyodide 0.27.7 · Source: https://github.com/pyodide/pyodide/tree/0.27.7",
  read("notices/Pyodide.txt"),
  "CPython 3.12.7 · https://github.com/python/cpython/tree/v3.12.7",
  read("notices/Python.txt"),
  "Training data: PyResBugs · https://github.com/dessertlab/PyResBugs",
  read("notices/PyResBugs.txt"),
];
for (const [dir, pkg] of Object.entries(
  JSON.parse(read("package-lock.json")).packages,
)) {
  if (!dir || pkg.dev || dir === "node_modules/pyodide") continue;
  texts.push(dir.slice(13) + " " + pkg.version, read(dir + "/LICENSE"));
}
writeFileSync("dist/notices.txt", texts.join("\n\n"));

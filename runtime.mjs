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

const base = new URL("./python/", location.href).href;
async function init() {
  importScripts(base + "pyodide.js");
  const py = await loadPyodide({ indexURL: base });
  for (const file of ["features.py", "boost_rank.py", "boost_model.json"]) {
    const response = await fetch(base + file);
    if (!response.ok) throw Error(file);
    py.FS.writeFile(file, await response.text());
  }
  py.runPython(`
import json,sys
sys.path.insert(0,'.')
from features import parse_function, measure
from boost_rank import compare
model=json.load(open('boost_model.json'))
def analyze(inputs):
    functions=[]
    sources=json.loads(inputs)
    for i,source in enumerate(sources):
        label='Revision '+'AB'[i]+' · ' if len(sources)==2 else ''
        try:
            functions.append(parse_function(source))
        except SyntaxError as e:
            return json.dumps(dict(error=f"{label}Line {e.lineno}: {e.msg}"))
        except (RecursionError,ValueError) as e:
            return json.dumps(dict(error=f"{label}{e}"))
    out=dict(metrics=[measure(f) for f in functions])
    if len(functions)==2:
        try:
            out.update(compare(*functions,model))
        except ValueError as e:
            out=dict(error=str(e))
    return json.dumps(out)
`);
  return py;
}
const ready = init();
onmessage = async ({ data }) => {
  try {
    const py = await ready;
    py.globals.set("inputs", JSON.stringify(data));
    postMessage(JSON.parse(py.runPython("analyze(inputs)")));
  } catch (e) {
    postMessage({
      error: "Could not start the analyzer. Retry or refresh this page.",
      restart: true,
    });
  }
};

# CodeLens AI

[Try CodeLens AI](https://isaiahzoop.github.io/CodeLens-AI/) · [Compare revisions](https://isaiahzoop.github.io/CodeLens-AI/#compare) · [Model report](https://isaiahzoop.github.io/CodeLens-AI/#report)

Explore a Python function's structure and compare two revisions with an experimental model trained on historical bug fixes. The app runs in the browser. Pasted functions are parsed locally and never executed.

## Try it in a minute

Install Node.js 22 and run these commands from the repository root.

```sh
npm ci
npm run build
npm start
```

Open [the local preview](http://127.0.0.1:4173). The build includes Python, the feature extractor and the trained model. No API key, Python installation or training dataset is needed to try the interface.

1. **Analyze** the order-total example. Its estimated cyclomatic complexity is 5. Edit the function, then press Ctrl+Enter to recompute its 26 structural metrics.
2. **Compare** the nested-search revisions. The model favors B. Swap the inputs and the margin changes from approximately +0.440 to −0.440. Open **Compare all 26 metrics** and check **Changed only** to inspect the differences.
3. **Model report** compares the experiments with a simple baseline and describes where the model struggles.

## How it works

React and TypeScript manage the workspace, and CodeMirror provides Python editing. A Web Worker runs the same Python syntax-tree extractor used for training via Pyodide. A portable ensemble compares 73 feature differences, including the 26 measurements shown in the UI. The table describes structural differences. It does not attribute the model's decision to those individual changes.

## What the model learned

On 2,983 repair pairs from 24 projects, gradient boosting earned **70.57%** in nested project-grouped cross-validation. Always choosing the larger syntax tree earned **69.14%**. Each tie counts for half a point.

When a fix made the tree smaller, the model earned only 73 points on 740 pairs. On 40 independent QuixBugs examples, its entire advantage over the size rule came from resolving one tie. A ranking margin does not measure the probability of a bug. Use tests to verify behavior.

| Engineering evidence | Where to look |
| --- | --- |
| Input validation, deduplication and evaluation groups | [Data preparation](PREPARATION.md) |
| Research question and sources | [Design](ML_DESIGN.md) |
| Logistic regression and error analysis | [First experiment](RESULTS.md) |
| Tuning, baselines and external evaluation | [Experiment report](EXPERIMENTS.md) |
| Local runtime and browser regression checks | [Web guide](WEB.md) |

## Verify the implementation

Use Python 3.12 in a virtual environment for the Python suite.

```sh
python -m pip install -r experiment-requirements.txt
python -m unittest -v
```

Data-dependent checks skip when their local artifacts are absent. Follow the preparation and experiment guides to reproduce those artifacts. Raw datasets, local environments and generated builds are excluded from Git.

## Development workflow

This project uses AI-assisted development. The project owner directs product choices and reviews the work. Codex assists with implementation, experiments and testing. The first source import captures the existing workspace together so later commits show individual changes.

# CodeLens AI

CodeLens measures the structure of Python code without executing it. The long-term goal is a free browser demo where reviewers can inspect a prediction and the evidence behind it. An experimental ranking model is available locally.

## Try it locally

Use Python 3.10 or newer. No packages are required. On Windows, double-click check.cmd to run the example and tests together. From a terminal in this folder, run

    python analyzer.py sample.py
    python -m unittest -v

Expected sample output

    if statements = 1
    loops = 2

## Why parse the code?

Searching for the word "for" would count a comment like "# for later". Python's parser builds an abstract syntax tree (AST) that distinguishes executable statements from text. The analyzer walks the tree and counts each matching statement once, including nested statements. Each elif is another If node. We count for, async for and while statements. Comprehensions use a separate syntax and are excluded.

## What the tests prove

The tests cover nested and asynchronous loops, comments, strings, comprehensions, elif, invalid syntax and a snippet that would raise an exception if executed. They verify the measurements. Changing a comparison from == to != can leave both counts unchanged while reversing a function's behavior.

## Machine learning research

See [the design and reproduction steps](ML_DESIGN.md) and [dataset audit](audit.json). The proposed model compares revisions of a Python function. The first training run is complete. Deployment is pending.

## Two modes and training data

See [the preparation guide](PREPARATION.md) for the single-function and revision commands, feature definitions, data checks and evaluation folds.

## First trained model

See [experimental results](RESULTS.md) for reproduction and limitations. The larger-tree rule beat our first logistic model.


## Optimization experiments

See [boosting, forests and external validation](EXPERIMENTS.md). Double-click try_boost.cmd to compare the example revisions locally.

## Interactive workspace

See [browser setup and verification](WEB.md). Run npm ci, npm run build and npm start for a local preview.

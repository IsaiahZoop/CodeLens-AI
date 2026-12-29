# CodeLens AI | First ranking experiment

**Decision.** Retain the model for experiments. Keep the public-facing design focused on measured differences until a learned method improves on the size rule on unseen projects. No public release has been made.

## Reproduce locally

Use Python 3.12.14 with NumPy 2.3.5. Data preparation also uses openpyxl 3.1.5. See [preparation](PREPARATION.md) for the input file. From the repository root run

    python train.py
    python -m unittest
    python rank.py sample.py sample_revision.py

Training writes evaluation.json, model.json and a local data/processed/held_out.csv with one score per comparison per method. The export uses all pairs for future inference. Only the five separate held-out runs contribute to the metrics. The rank command uses the standard library and the export. Positive scores favor B. Tiny margins such as +0.0044 on the example indicate little separation. They do not establish correctness.

## Design

Predict which of two versions matches a recorded repair. Use the fixed project groups, holding out each group once. No project, commit, ID, or code hash enters the predictors. During fitting only, reverse each pair and flip its label to enforce balance. Scale each feature by its training root mean square (1 for constant zero). Fit a no-intercept linear logistic model with Newton steps on summed log loss plus half the squared weight norm. The fixed penalty was not tuned. Swap the functions to negate the score. Count absolute scores up to 1e-10 as ties worth half a point.

| Method | Pair-weighted | Equal project weights | Ties |
|---|---:|---:|---:|
| Random guess, expected | 50.00% | 50.00% | — |
| Prefer more syntax nodes | 69.14% | 72.01% | 361 |
| Logistic, conditions and loops | 56.96% | 54.35% | 1,922 |
| Logistic, 24 counts without nodes or statements | 64.70% | 61.91% | 778 |
| Logistic, those 24 features divided by nodes before differencing | 58.41% | 66.31% | 323 |
| Logistic, all 26 features | 66.31% | 65.54% | 322 |

All 2,983 comparisons were scored once. The full model trailed the size rule in every fold. A paired percentile bootstrap of 10,000 resamples of 24 projects (seed 42) places the pooled difference at −4.71 to −1.77 percentage points (95%). It holds predictions fixed and does not account for refitting, project selection, or future distribution shifts. Some projects have just one observation. See [all results](evaluation.json).

## What explains the gap?

| Recorded fix | Pairs | Full correct | Wrong | Tied |
|---|---:|---:|---:|---:|
| Larger | 1,882 | 1,611 | 271 | 0 |
| Smaller | 740 | 179 | 561 | 0 |
| Same size | 361 | 27 | 12 | 322 |

The model recovers 179 shrinking fixes but gives up 271 growing fixes. Breaking 39 equal-size ties adds only 7.5 net points. Total deficit is 84.5 points. Size is measured in syntax nodes. Grouping by actual repair size is retrospective and cannot be used as an input.

Next experiment: distinguish edits to literal values and return expressions that leave structural counts unchanged. Test both successes and regressions. Treat subsequent experiments on these folds as development work and reserve new independent data for confirmation. Never present this ranking metric as defect detection accuracy.

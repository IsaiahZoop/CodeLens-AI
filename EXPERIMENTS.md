# CodeLens AI | Can a model beat the size rule?

Gradient boosting earned 70.57% on the 2,983 development comparisons, up 1.42 percentage points from always choosing the larger syntax tree. The original logistic model earned 66.31%. Keep the new model experimental. These scores describe how often a method selects the recorded repair, with half a point per tie. They do not measure whether arbitrary code contains a bug.

| Method | PyResBugs | External QuixBugs |
|---|---:|---:|
| Original logistic | 66.31% | 62.50% |
| Tuned logistic, 26 features | 67.78% | 65.00% |
| Tuned logistic, 73 features | 67.05% | 47.50% |
| Size rule | 69.14% | 70.00% |
| Size then original logistic on ties | 69.39% | 72.50% |
| Size then expanded logistic on ties | 69.43% | 72.50% |
| Random forest | 69.95% | 71.25% |
| Gradient boosting | **70.57%** | 71.25% |

Percentages are rounded separately. Both tie-breaking rules slightly outscored boosting on the small external set. The original logistic tie-breaker was motivated by earlier development results, so treat it as exploratory.

## Where the gain came from

| Repair | Pairs | Size points | Boosting points | Change |
|---|---:|---:|---:|---:|
| Larger tree | 1,882 | 1,882 | 1,846 | −36 |
| Same size | 361 | 180.5 | 186 | +5.5 |
| Smaller tree | 740 | 0 | 73 | +73 |

Net gain was 42.5 points. Boosting won 1,967 comparisons, lost 740 and tied 276. It still favors larger trees. On shrinking repairs it earned just 9.86%, below the first logistic model's 24.19%. Size groups are retrospective diagnostics only.

| Held-out group | Size | Boosting |
|---|---:|---:|
| 1 | 70.27% | 71.15% |
| 2 | 68.68% | 70.33% |
| 3 | 69.42% | 70.60% |
| 4 | 69.96% | 72.64% |
| 5 | 66.44% | 67.78% |

Giving each project equal weight yields 75.15% vs 72.01%. Boosting improved on 14 projects, tied on six and lost on four. Several projects are tiny. The paired project bootstrap interval for pooled gain was +0.88 to +2.34 percentage points (10,000 draws, seed 42). It holds predictions fixed and does not correct for model comparisons, prior fold inspection or refitting. These are development results.

## Protocol

Reuse the original five project folds and join 47 extra syntax counts by normalized tree hash. They cover literals, operators, return expressions, arguments and name usage. No raw names, hashes or labels enter the predictors. Each model sees both orders of each training pair. Subtract swapped prediction from forward prediction at inference. Zero within 1e-10 counts as a tie. The margin is not a calibrated probability.

Choose settings by pooled accuracy on four inner validation groups, always excluding the outer group. Grid order breaks ties. Logistic C values are 0.01, 1 and 100, with training-only RMS scaling and no intercept. Random forests use 120 trees and minimum leaf sizes 3 or 20. Histogram gradient boosting uses 80 stages, learning rate 0.08, L2 penalty 1 and 3 or 9 leaves. The two tree families use 73 inputs. No controlled tree ablation isolates the contribution of the new features. See [settings and metrics](experiments.json).

The final portable model uses three leaves per tree, selected by five-fold development results and refitted on all pairs. Different outer folds chose three or nine. The nested result measures the selection procedure. Never evaluate the refit on its own training set as evidence of generalization.

## External check

[QuixBugs](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf) provided 40 Python algorithm repairs. Parse one changed same-named top-level function per matched program, exclude test helpers, screen against training using the original 90% token-shingle threshold. No matches were excluded. No benchmark code was executed. The external data did not enter tuning. There were 22 correct, 5 incorrect and 13 ties for boosting. Only quicksort moved from a size tie to a correct choice, gaining half a point. This is weak evidence on a different distribution. Reserve new data before further confirmatory tests.

## Reproduce

Use Python 3.12 from the project root. Follow PREPARATION.md and RESULTS.md first for the original workbook, pairs, model and held-out CSV. Install the pinned dependencies in a virtual environment if needed. The downloaded archive stays under ignored data/raw.

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r experiment-requirements.txt
    Invoke-WebRequest https://codeload.github.com/jkoppel/QuixBugs/zip/4257f44b0ff1181dedaedee6a447e133219fcebf -OutFile data/raw/quix.zip
    .\.venv\Scripts\python.exe edit_features.py
    .\.venv\Scripts\python.exe experiment.py
    .\.venv\Scripts\python.exe -m unittest
    .\.venv\Scripts\python.exe boost_rank.py sample.py sample_revision.py

The export checks scikit-learn versus portable margins within 1e-12 across 3,023 pairs. This is an implementation check only. For sample inference, run try_boost.cmd. Keep the original logistic model and the size comparison visible alongside the experimental preference.

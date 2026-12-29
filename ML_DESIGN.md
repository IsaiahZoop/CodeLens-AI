# CodeLens AI | First model design

## Product decision

Keep one-function analysis for measured structure. Add a comparison mode for two revisions of the same function. Ask which version resembles the recorded repair. Show the strongest contributing differences and invite a user to swap inputs. A repair can contain unrelated edits or other bugs. Neither a correctness verdict nor an absolute defect probability follows from this data.

## Source and reproducibility

Use [PyResBugs](https://github.com/dessertlab/PyResBugs/tree/27d2a38682d861339275e37c17b52826292dd458) by Cotroneo, De Rosa and Liguori, [FORGE 2025](https://doi.org/10.1109/Forge66646.2025.00024). The authors publish the dataset under MIT. Keep the downloaded license, attribute the authors, keep raw data out of Git and use original demo examples. Review upstream notices before any redistribution.

[PyTraceBugs](https://github.com/acheshkov/pytracebugs) is a candidate for a later single-function study. It overlaps with PyResBugs, so do not assume it is independent. [BugsInPy](https://github.com/soarsmu/BugsInPy) is useful for reproducing specific bugs with tests, but requires project environments and also overlaps.

Local audit uses Python 3.12.14 and openpyxl 3.1.5. The standard analyzer remains dependency-free. To recreate the inputs from PowerShell in the repository root with that Python environment, run

    $base = "https://raw.githubusercontent.com/dessertlab/PyResBugs/27d2a38682d861339275e37c17b52826292dd458"
    New-Item -ItemType Directory -Force data/raw
    Invoke-WebRequest "$base/PyresBugs.xlsx" -OutFile data/raw/PyresBugs.xlsx
    Invoke-WebRequest "$base/LICENSE" -OutFile data/raw/LICENSE
    python audit_data.py

The script verifies the workbook SHA-256 and prints the aggregate report in audit.json. No source snippets are executed.

## Audit and limits

Of 5,007 rows, the initial scope filter removed 342 by source or explicit security labels. This is a conservative scope choice, not a guarantee about unlabelled data. Another 1,175 failed parsing or the single-function constraint on at least one side. We dropped 76 structurally identical and 27 duplicate pairs. The 3,387 candidates cover 24 project names, including 1,177 pandas pairs.

Workbook cells encode tabs and line breaks as text. The provisional decoder can change escapes inside string literals. Before training, check representative records against their original revisions, quarantine ambiguous escapes and truncated rows, verify matching function identities, and report revised counts. Audit a sample of exclusions for selection bias.

In 2,180 pairs both versions have identical loop and if counts. The fixed tree is larger in 2,145 pairs and tied in 402. Choosing the larger syntax tree earns (2145 + 402 / 2) / 3387 = 69.3% over this exploratory sample. This is a shortcut diagnostic, not a held-out score.

## Training contract

1. Save pair ID, project, commit, source and both normalized syntax hashes for grouping. Reject conflicting orientations. Group by repository across provenance sources. Keep both versions together. Remove cross-group copies and near-clones using normalized token similarity before fitting. Freeze the split manifest and exclusions.
2. Use five outer folds grouped by project, balancing pair counts where possible. Tune regularization only inside each training fold using project groups. Report out-of-project performance. No chronological claims without independently verified dates.
3. Extract a shared vector per function. Start with counts of conditions, loops, guards, exception handlers, returns, comparison operators, calls and nesting depth. Compare counts with per-node rates and a version excluding size features. Never feed descriptions, project names, commit IDs, patch markers, comments or label columns into the model.
4. For A and B compute d = features(B) - features(A). Train L2 logistic regression with no intercept on both orientations, with label 1 when B is the recorded fix. Divide by training-fold scales without centering. Reversing inputs negates the score. Evaluate each pair once. A zero score means no preference. Explain the signed score with weight times scaled difference per feature.
5. Compare coin flip, larger-tree rule, and existing two-feature model on the same folds. Report pooled and project-average pair accuracy with half credit for ties, tie rate, per-project results and separate results for equal-size and shrinking fixes. Bootstrap by project for uncertainty. Compare against size alone before claiming added value. If the gain is unclear, publish the experiment and retain descriptive analysis.

## Free deployment plan

Train locally on CPU. Export feature order, scales, weights, parser version and model version as JSON. Run the shared Python extractor in a browser worker using Pyodide, with local-only input, input limits and a timeout. Never evaluate pasted source. Test Python/browser feature equality, score parity, input reversal, identical inputs, malformed input and oversized input. Use original examples and static hosting. No paid API or inference server required. See [first training results](RESULTS.md). Deployment is pending.

## Example for review

Compare a function returning total / count with a revision that handles count == 0 first. An added guard is observable. Whether returning zero is correct depends on the product requirements. Changing the guard to count != 0 tests whether the model notices operator differences. A high ranking cannot substitute for a behavioral test.


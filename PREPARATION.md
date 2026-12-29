# From workbook to comparison vectors

## Try the two modes

Use Python 3.12. The two commands use only the standard library. Neither runs the input function.

    python features.py sample.py
    python features.py sample.py sample_revision.py

The revision returns an empty list when groups is None. It adds one guard, one return and one branch. Whether that is desirable depends on the caller's contract. Reversing file order reverses each difference. The comparison currently measures changes only.

## Rebuild

Use openpyxl 3.1.5 and the pinned workbook from [ML_DESIGN.md](ML_DESIGN.md). Run from the project root.

    python prepare.py
    python -m unittest -v

[preparation.json](preparation.json) records the exact schema, fold manifest, exclusions and fingerprints. The earlier audit.json is a preliminary sample with more permissive decoding. Both start from the original 5,007 rows. Counts below are from the stricter run.

1. Verify the workbook hash and keep the established scope. Reject missing metadata, ambiguous escapes, possible truncation, invalid syntax, extra top-level statements, changed function names and unchanged trees. Normalize away outer decorators and docstrings. These choices can omit real fixes. The escape screen is conservative and cannot catch every workbook transformation.
2. Reject opposite labels or cross-project copies of the same unordered pair. Retain one duplicate per project. Remove pairs sharing a commit, syntax hash or near-copy across project names. For near-copies, unparse each tree, mask identifiers and literals, then compare sets of five consecutive tokens. Drop both sides of cross-project matches with Jaccard similarity at least 0.90. This heuristic can remove unrelated short functions and miss more heavily edited copies.
3. Assign whole projects to five folds, largest first into the smallest available fold. Pandas alone has 1,014 of 2,983 pairs. Report both pooled and project-average results. No chronological split is implied.
4. Store one row per pair locally in data/processed/pairs.jsonl. The unordered pair hash determines presentation order. vectors contains A and B. delta is B minus A. b_is_fix equals 1 when B is the recorded repair. Only use delta values in the reported feature order for model input. The identifier determines the label by construction, so never include it, metadata, fold or hashes. Mirror only training rows and fit scales on each training split. Retain zero differences for honest tie reporting.

## Feature definitions

The 26 values include tree size, statement count excluding the outer definition, outer parameter count including all argument forms, individual comparison operators, and whole-tree counts including nested definitions. Boolean links count operands minus one. Comprehensions count generator clauses. Guards count if statements without an else whose last direct statement returns or raises.

Nesting and approximate cyclomatic complexity traverse the outer body, skipping nested callables and classes. Nesting counts if, loop, try, with and match blocks. The syntax tree represents elif as a nested if. Complexity starts at one and adds conditional branches, loops, handlers, Boolean links, comprehension generators and filters, non-default match cases and match guards. It is a documented estimate, not a full control-flow graph.

## Evidence and limitations

Workbook Commit_URL sometimes points to CPython for unrelated projects. For spot checks use Url plus Commit_sha and the first parent. Six function trees matched after removing decorators and docstrings. These manual checks covered worksheet rows 1000 (Django, extra top-level content excluded), 2000 (pandas) and 4500 (scikit-learn). See [Django](https://github.com/django/django/commit/92ebb29c5376c1811e8607e96bddc90d24e44e2a), [pandas](https://github.com/pandas-dev/pandas/commit/6ca893f5d071a82bd7e2d90f32b3b6ecf50bcaea) and [scikit-learn](https://github.com/scikit-learn/scikit-learn/commit/fc06baef499b8e0a6d677d4a19fa983f173ad06c). The other rows remain unverified against upstream code.

The old counts tie on 1,922 pairs. All 26 features tie on 322. A literal-only edit may still be invisible. The larger-tree rule scores (1882 + 361 / 2) / 2983 = 69.14% with half credit for ties, an exploratory reference only. No model has been fitted.

"""Reproduce the CodeLens pre-training audit. Never execute dataset code."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
from textwrap import dedent
import warnings

import openpyxl

from analyzer import analyze

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "data/raw/PyresBugs.xlsx"
SHA256 = "1af352626c98a0fe7fdc7cb25e5281cdbac235f48cb8d996e8708b3a4ff03b7a"


def function(source):
    if not isinstance(source, str):
        raise ValueError
    source = dedent(source.replace(r"\n", "\n").replace(r"\t", "\t"))
    tree = ast.parse(source)
    if len(tree.body) != 1 or not isinstance(tree.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise ValueError
    key = hashlib.sha256(ast.dump(tree).encode()).hexdigest()
    return key, analyze(source), sum(1 for _ in ast.walk(tree))


def audit(rows):
    counts, projects = Counter(), Counter()
    seen = set()
    for row in rows:
        counts["rows"] += 1
        if (row["CVE-ID"] or row["Bug_Type"] == "security"
                or row["Dataset_input"] in {"PySecDB", "CVEFixes", "MoreFixes", "patch-tracer"}):
            counts["scope_excluded"] += 1
            continue
        if not row["Project"] or not row["Commit_sha"]:
            counts["missing_group"] += 1
            continue
        try:
            a, b = (function(row[k]) for k in ("Faulty Code", "Fault Free Code"))
        except (ValueError, SyntaxError, RecursionError):
            counts["invalid_or_not_single_function"] += 1
            continue
        if a[0] == b[0]:
            counts["identical_ast"] += 1
            continue
        pair = tuple(sorted((a[0], b[0])))
        if pair in seen:
            counts["duplicate_pair"] += 1
            continue
        seen.add(pair)
        projects[row["Project"]] += 1
        counts["candidate_pairs"] += 1
        counts["same_current_features"] += int(a[1] == b[1])
        counts["fix_larger_ast"] += int(a[2] < b[2])
        counts["same_ast_size"] += int(a[2] == b[2])
    return {"sha256": SHA256, "counts": dict(counts), "project_count": len(projects),
            "projects": dict(projects.most_common())}


if __name__ == "__main__":
    with FILE.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != SHA256:
        raise SystemExit("Unexpected workbook revision")
    book = openpyxl.load_workbook(FILE, read_only=True, data_only=True)
    try:
        values = book["PyResBugs"].values
        headers = next(values)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            print(json.dumps(audit(dict(zip(headers, row)) for row in values), indent=2))
    finally:
        book.close()


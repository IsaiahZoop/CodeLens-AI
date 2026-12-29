"""Build deterministic, project-grouped Python repair comparison data."""
import ast
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
import io
import json
import keyword
import re
import sys
import tokenize
import warnings

import openpyxl

from audit_data import FILE, ROOT, SHA256
from features import parse_function, measure, delta

OUT = ROOT / "data/processed"
EXCLUDED = {"PySecDB", "CVEFixes", "MoreFixes", "patch-tracer"}


def digest(text):
    return sha256(text.encode()).hexdigest()


def decode(raw):
    if not isinstance(raw, str) or len(raw) >= 32767:
        raise ValueError("missing_or_truncated")
    # Only restore workbook line separators and leading indentation.
    if "\\\\" in raw or re.search(r"\\n(?!\\t| |\\n|$)", raw):
        raise ValueError("ambiguous_escape")
    lines = raw.split(r"\n")
    for i, line in enumerate(lines):
        prefix = re.match(r"(?:\\t)*", line).end()
        lines[i] = "\t"*(prefix//2)+line[prefix:]
    source = "\n".join(lines)
    fn = parse_function(source)
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type in (tokenize.STRING, tokenize.FSTRING_MIDDLE) and token.start[0] != token.end[0]:
            raise ValueError("ambiguous_escape")
    return fn


def shingles(fn):
    tokens = []
    for t in tokenize.generate_tokens(io.StringIO(ast.unparse(fn)).readline):
        if t.type == tokenize.NAME and not keyword.iskeyword(t.string):
            tokens.append("ID")
        elif t.type in (tokenize.STRING, tokenize.NUMBER, tokenize.FSTRING_MIDDLE):
            tokens.append("LIT")
        elif t.type != tokenize.ENDMARKER:
            tokens.append(t.string)
    return {tuple(tokens[i:i+5]) for i in range(len(tokens)-4)}


def overlaps(items):
    """Exact set Jaccard >= 0.9 via rare-first prefix indexing."""
    freq = Counter(g for _, _, grams in items for g in grams)
    index = defaultdict(list)
    bad = set()
    for pos, (key, group, grams) in enumerate(items):
        prefix = sorted(grams, key=lambda g: (freq[g], g))[:len(grams)//10+1]
        candidates = set()
        for g in prefix:
            candidates.update(index[g])
        for j in candidates:
            other, project, previous = items[j]
            if project == group or 10*min(len(grams), len(previous)) < 9*max(len(grams), len(previous)):
                continue
            if 10*len(grams & previous) >= 9*len(grams | previous):
                bad.update((key, other))
        for g in prefix:
            index[g].append(pos)
    return bad


def read_pair(row):
    if row["CVE-ID"] or row["Bug_Type"] == "security" or row["Dataset_input"] in EXCLUDED:
        raise ValueError("scope")
    project = str(row["Project"] or "").strip().lower()
    commit = str(row["Commit_sha"] or "").strip().lower()
    if not project or not re.fullmatch("[a-f0-9]{10,40}", commit):
        raise ValueError("metadata")
    a, b = (decode(row[k]) for k in ("Faulty Code", "Fault Free Code"))
    if a.name != b.name:
        raise ValueError("renamed")
    ids = [digest(ast.dump(f)) for f in (a, b)]
    if ids[0] == ids[1]:
        raise ValueError("unchanged")
    key = digest("".join(sorted(ids)))
    return dict(id=key, project=project, commit=commit, hashes=ids,
                vectors=[measure(a), measure(b)], grams=[shingles(a), shingles(b)])


def build(rows):
    counts = Counter()
    groups = defaultdict(list)
    for row in rows:
        try:
            pair = read_pair(row)
            groups[pair["id"]].append(pair)
        except ValueError as exc:
            reason = str(exc)
            counts[reason if reason in {"scope","metadata","ambiguous_escape","missing_or_truncated",
                                        "renamed","unchanged"} else "invalid_function"] += 1
        except (SyntaxError, RecursionError, tokenize.TokenError):
            counts["invalid_function"] += 1
    unique = []
    for copies in groups.values():
        if len({(p["project"], p["hashes"][0]) for p in copies}) > 1:
            counts["conflict_or_shared_pair"] += len(copies)
        else:
            counts["duplicate"] += len(copies)-1
            unique.append(copies[0])
    bad = overlaps([(p["id"], p["project"], g) for p in unique for g in p.pop("grams")])
    owners = defaultdict(set)
    for p in unique:
        for identity in [p["commit"], *p["hashes"]]:
            owners[identity].add(p["project"])
    keep = []
    for p in unique:
        if p["id"] in bad or any(len(owners[x]) > 1 for x in [p["commit"], *p["hashes"]]):
            counts["cross_project_overlap"] += 1
        else:
            keep.append(p)
    return keep, counts


def export(pairs, excluded):
    projects = Counter(p["project"] for p in pairs)
    if len(projects) < 5:
        raise ValueError("Need at least five projects")
    loads = [0]*5
    folds = {}
    for project in sorted(projects, key=lambda k: (-projects[k], k)):
        fold = loads.index(min(loads))
        folds[project] = fold
        loads[fold] += projects[project]
    OUT.mkdir(exist_ok=True, parents=True)
    ties = old = bigger = equal = 0
    with (OUT/"pairs.jsonl").open("w", encoding="utf8", newline="\n") as out:
        for p in sorted(pairs, key=lambda p:p["id"]):
            a, b = p["vectors"]
            d = delta(a, b)
            ties += not any(d.values())
            old += d["loops"] == d["conditions"] == 0
            bigger += d["nodes"] > 0
            equal += d["nodes"] == 0
            # One orientation per evaluation pair. Mirror only in training.
            label = int(p["id"][0], 16) % 2
            if not label:
                p["vectors"].reverse()
                p["hashes"].reverse()
            p.update(fold=folds[p["project"]], b_is_fix=label, delta=delta(*p["vectors"]))
            out.write(json.dumps(p, separators=(",", ":"))+"\n")
    with (OUT/"pairs.jsonl").open("rb") as stream:
        fingerprint = file_digest(stream, "sha256").hexdigest()
    report = dict(workbook=SHA256, pairs_sha256=fingerprint, excluded=dict(excluded),
                  pairs=len(pairs), features=list(d), projects=dict(projects), folds=folds,
                  fold_sizes=loads, old_ties=old, new_ties=ties, larger_fix=bigger, equal_size=equal)
    (ROOT/"preparation.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("projects","folds")}))


if __name__ == "__main__":
    if sys.version_info[:2] != (3,12):
        raise SystemExit("Use Python 3.12 for the pinned syntax schema")
    with FILE.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != SHA256:
            raise SystemExit("Workbook checksum mismatch")
    book = openpyxl.load_workbook(FILE, read_only=True, data_only=True)
    try:
        values = book["PyResBugs"].values
        names = next(values)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            export(*build(dict(zip(names, row)) for row in values))
    finally:
        book.close()

"""Additional syntax features. Join only to the frozen repair manifest by AST hash."""
import ast
from boost_rank import extra
import json
import tokenize
import warnings
import zipfile

import openpyxl

from features import FUNCTIONS, normalize, measure, delta
from prepare import FILE, OUT, SHA256, decode, digest, file_digest, overlaps, shingles
from train import load

QUIX_SHA = "0926648bc8bb4a027428785c5fbb8e36acae4555e4beec181934859d53298c62"


def external():
    archive = FILE.with_name("quix.zip")
    with archive.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest() != QUIX_SHA:
            raise ValueError("Unexpected QuixBugs archive")
    with zipfile.ZipFile(archive) as z:
        for path in sorted(z.namelist()):
            other = path.replace("/python_programs/", "/correct_python_programs/")
            if path.endswith("_test.py") or path == other or other not in z.namelist() or not path.endswith(".py"):
                continue
            def functions(p):
                tree = ast.parse(z.read(p))
                return {f.name:f for f in tree.body if isinstance(f,FUNCTIONS)}
            a,b = functions(path),functions(other)
            changes = []
            for key in sorted(a.keys() & b.keys()):
                normalize(a[key])
                normalize(b[key])
                if ast.dump(a[key]) != ast.dump(b[key]):
                    changes.append((a[key],b[key]))
            if len(changes) == 1:
                yield path.split("/")[-1], *changes[0]


def build():
    _, rows = load()
    needed = {h for row in rows for h in row["hashes"]}
    found, grams = {}, []
    with FILE.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest() != SHA256:
            raise ValueError("Workbook changed")
    book = openpyxl.load_workbook(FILE, read_only=True, data_only=True)
    try:
        it = book["PyResBugs"].values
        names = next(it)
        for values in it:
            row = dict(zip(names,values))
            if row["CVE-ID"] or row["Bug_Type"]=="security" or row["Dataset_input"] in {"PySecDB","CVEFixes","MoreFixes","patch-tracer"}:
                continue
            for col in ("Faulty Code","Fault Free Code"):
                try:
                    fn = decode(row[col])
                    key = digest(ast.dump(fn))
                except (SyntaxError, ValueError, RecursionError, tokenize.TokenError):
                    continue
                if key in needed and key not in found:
                    found[key] = extra(fn)
                    grams.append((key,"train",shingles(fn)))
    finally:
        book.close()
    if needed != found.keys():
        raise ValueError("Missing frozen inputs")
    external_rows = []
    for name,a,b in external():
        grams.extend((name,"external",shingles(f)) for f in (a,b))
        external_rows.append(dict(name=name, delta=delta(measure(a)|extra(a),measure(b)|extra(b))))
    bad = overlaps(grams)
    out = {"edits":[delta(*(found[h] for h in row["hashes"])) for row in rows],
           "ids":[r["id"] for r in rows],
           "external":[r for r in external_rows if r["name"] not in bad],
           "excluded":[r["name"] for r in external_rows if r["name"] in bad]}
    (OUT/"edits.json").write_text(json.dumps(out,allow_nan=False))
    print(len(rows),len(out["edits"][0]),len(out["external"]),out["excluded"])


if __name__ == "__main__":
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",SyntaxWarning)
        build()



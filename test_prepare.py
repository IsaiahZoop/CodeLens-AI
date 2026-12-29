import json
import unittest
from collections import Counter
from hashlib import file_digest

from prepare import OUT, ROOT, build, decode, overlaps
from features import delta


class PipelineTests(unittest.TestCase):
    def test_escapes(self):
        self.assertEqual(decode(r"def f():\n\treturn '\t'").body[0].value.value, "\t")
        with self.assertRaises(ValueError):
            decode(r"def f():\n    return '\n'")

    def test_conflicting_labels(self):
        row = {"CVE-ID":None,"Bug_Type":None,"Dataset_input":"demo","Project":"demo",
               "Commit_sha":"a"*40,"Faulty Code":"def f(): return 1",
               "Fault Free Code":"def f(): return 2"}
        reverse = {**row,"Faulty Code":row["Fault Free Code"],"Fault Free Code":row["Faulty Code"]}
        self.assertEqual(build([row, reverse])[0], [])
        self.assertEqual(len(build([row, row])[0]), 1)

    def test_clone_threshold(self):
        items = [("a","one",set(range(10))), ("b","two",set(range(9))),
                 ("c","three",set(range(7)))]
        self.assertEqual(overlaps(items), {"a","b"})
        self.assertFalse(overlaps([("a","one",{1}), ("b","one",{1})]))

    @unittest.skipUnless((OUT/"pairs.jsonl").exists(), "Run prepare.py for artifact checks")
    def test_export(self):
        report = json.loads((ROOT/"preparation.json").read_text())
        with (OUT/"pairs.jsonl").open("rb") as stream:
            self.assertEqual(file_digest(stream,"sha256").hexdigest(), report["pairs_sha256"])
        seen, owners, labels, sizes = set(), {}, set(), Counter()
        with (OUT/"pairs.jsonl").open() as data:
            for line in data:
                p = json.loads(line)
                fold = p["fold"]
                sizes[fold] += 1
                labels.add(p["b_is_fix"])
                self.assertEqual(report["folds"][p["project"]], fold)
                self.assertNotIn(p["id"], seen)
                seen.add(p["id"])
                for key in [p["commit"], *p["hashes"]]:
                    self.assertEqual(owners.setdefault(key, fold), fold)
                self.assertEqual(list(p["delta"]), report["features"])
                self.assertEqual(p["delta"], delta(*p["vectors"]))
        self.assertEqual(labels, {0,1})
        self.assertEqual([sizes[i] for i in range(5)], report["fold_sizes"])
        self.assertEqual(len(seen), report["pairs"])
        self.assertEqual(len(seen)+sum(report["excluded"].values()), 5007)

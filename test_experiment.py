import csv
import importlib.util
import json
import unittest
from unittest.mock import patch

import numpy as np
from train import DATA, ROOT, points


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "Install experiment-requirements.txt")
class Experiments(unittest.TestCase):
    def test_swap_and_equal(self):
        from experiment import GRID,predict
        x = np.random.default_rng(7).normal(size=(60,73))
        test = np.vstack([x[0],-x[0],np.zeros(73)])
        for family,params in GRID.items():
            a,b,tie = predict(family,params[0],x,np.arange(60)%2,test)
            self.assertAlmostEqual(a,-b)
            self.assertEqual(tie,0)

    def test_outer_labels_cannot_change_own_predictions(self):
        import experiment as e
        x = np.arange(10).reshape(10,1)+1
        folds = np.arange(10)%5
        y = np.arange(10)%2
        def fake(key,p,train,labels,test,export=False):
            return test[:,0]*(labels.sum()+1)*p
        with patch.object(e,"GRID",{"fake":[1,-1]}), patch.object(e,"predict",fake):
            first = e.tune(x,y,folds,x)[0]["fake"]
            for fold in range(5):
                changed = np.where(folds==fold,1-y,y)
                second = e.tune(x,changed,folds,x)[0]["fake"]
                np.testing.assert_equal(first[folds==fold],second[folds==fold])

    def test_added_features(self):
        from edit_features import extra
        from features import parse_function
        a = extra(parse_function("def f(x): return x + 1"))
        b = extra(parse_function("def f(x): return x - 2"))
        self.assertEqual(len(a),47)
        self.assertEqual((a["Add"],b["Sub"],b["magnitude"]),(1,1,2))

    @unittest.skipUnless((DATA.parent/"experiments.csv").exists(),"Run experiments first")
    def test_export(self):
        from experiment import inputs
        rows,x,y,folds,groups,ext = inputs()
        report = json.loads((ROOT/"experiments.json").read_text())
        for path,key,labels in [("experiments","development",y),("external","external",np.ones(40))]:
            with (DATA.parent/(path+".csv")).open() as stream:
                data = list(csv.DictReader(stream))
            self.assertEqual(len(data),len(labels))
            self.assertEqual(len({r["id"] for r in data}),len(labels))
            for method,stats in report[key].items():
                s = np.array([float(r[method]) for r in data])
                self.assertTrue(np.isfinite(s).all())
                self.assertAlmostEqual(points(s*(2*labels-1)).mean(),stats["score"])
            for r in data:
                if float(r["size"]) != 0:
                    self.assertEqual(float(r["size_then_expanded"]),float(r["size"]))


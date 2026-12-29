import json
import unittest

import numpy as np

from train import DATA, ROOT, fit, points, load
from rank import rank, MODEL


class TrainingTests(unittest.TestCase):
    def test_known_solution(self):
        # One mirrored positive pair, unit scale. At optimum w = 2/(1+exp(w)).
        scales, w = fit(np.array([[1.,0.]]), np.array([1]))
        np.testing.assert_equal(scales, [1,1])
        self.assertAlmostEqual(w[0], 2/(1+np.exp(w[0])), places=7)
        self.assertEqual(w[1], 0)

    def test_balanced_identical_features(self):
        _, w = fit(np.ones((2,1)), np.array([1,0]))
        self.assertEqual(w[0], 0)
        np.testing.assert_equal(points(np.array([-1,0,1])), [0,.5,1])

    def test_swap(self):
        model = json.loads(MODEL.read_text())
        d = dict.fromkeys(model["features"],0)
        self.assertEqual(rank(d, model)["experimental_preference"],"tie")
        d["nodes"] = 2
        self.assertAlmostEqual(rank(d,model)["score"], -rank({k:-v for k,v in d.items()},model)["score"])

    @unittest.skipUnless(DATA.exists(),"Requires local training data")
    def test_export_and_held_out(self):
        import csv
        manifest, rows = load()
        model = json.loads(MODEL.read_text())
        self.assertEqual(model["pairs_sha256"], manifest["pairs_sha256"])
        x = np.array([[r["delta"][k] for k in model["features"]] for r in rows], float)
        y = np.array([r["b_is_fix"] for r in rows])
        scales, w = fit(x,y)
        scores = [rank(r["delta"],model)["score"] for r in rows]
        np.testing.assert_allclose(scores,(x/scales)@w,atol=1e-10)
        with (DATA.parent/"held_out.csv").open() as f:
            predictions = list(csv.DictReader(f))
        self.assertEqual([r["id"] for r in predictions], [r["id"] for r in rows])
        result = json.loads((ROOT/"evaluation.json").read_text())
        for key in ("larger","two","no_size","rates","full"):
            margins = np.array([float(p[key]) for p in predictions])*(2*y-1)
            self.assertAlmostEqual(float(points(margins).mean()),result["pooled"][key])

"""Nested project CV. Reuse predictions when two inner/outer folds trade roles."""
from itertools import combinations
import csv
import json
import os
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from train import DATA, ROOT, load, points, save

GRID = {"logistic":[.01, 1, 100], "expanded":[.01, 1, 100],
        "forest":[3, 20], "boost":[3, 9]}
FOLDS = range(5)


def inputs():
    manifest, rows = load()
    extra = json.loads((DATA.parent/"edits.json").read_text())
    if [r["id"] for r in rows] != extra["ids"] or len(extra["external"]) != 40:
        raise ValueError("Unexpected inputs")
    names = manifest["features"] + list(extra["edits"][0])
    if names[0] != "nodes" or len(set(names)) != 73:
        raise ValueError("Feature schema")
    def matrix(dicts):
        return np.array([[d[k] for k in names] for d in dicts],float)
    x = matrix(r["delta"]|e for r,e in zip(rows,extra["edits"],strict=True))
    external = matrix(r["delta"] for r in extra["external"])
    y = np.array([r["b_is_fix"] for r in rows])
    folds = np.array([r["fold"] for r in rows])
    groups = np.array([r["project"] for r in rows])
    return rows, x, y, folds, groups, external


def predict(family, param, x, y, test, export=False):
    if family == "logistic":
        x,test = x[:,:26],test[:,:26]
    if family in ("logistic","expanded"):
        scale = np.sqrt((x*x).mean(axis=0))
        scale[scale==0] = 1
        x,test = x/scale,test/scale
        model = LogisticRegression(C=param,fit_intercept=False,max_iter=2000,tol=1e-10)
    elif family == "forest":
        model = RandomForestClassifier(n_estimators=120,min_samples_leaf=param,random_state=42)
    else:
        model = HistGradientBoostingClassifier(max_leaf_nodes=param,max_iter=80,
                    learning_rate=.08,early_stopping=False,l2_regularization=1,random_state=42)
    model.fit(np.vstack([x,-x]),np.r_[y,1-y])
    if export:
        from boost_rank import pack, margin
        from features import parse_function, measure
        from edit_features import extra
        fn = parse_function("def example(): pass")
        names = list(measure(fn) | extra(fn))
        if names != json.loads((ROOT/"preparation.json").read_text())["features"] + list(json.loads((DATA.parent/"edits.json").read_text())["edits"][0]):
            raise ValueError("Export feature order mismatch")
        portable = pack(model, names, param)
        both = np.vstack([x,test])
        expected = model.predict_proba(both)[:,1]-model.predict_proba(-both)[:,1]
        actual = [margin(row,portable) for row in both]
        np.testing.assert_allclose(expected,actual,atol=1e-12,rtol=0)
        save("boost_model.json",portable)
    def score(z):
        return model.predict_proba(z)[:,1]
    return score(test)-score(-test)


def tune(x,y,folds,external):
    # For a given outer test fold, each inner score excludes it from fitting AND validation.
    results, final, tuning = {}, {}, {}
    for family,params in GRID.items():
        print(family,flush=True)
        inner = np.zeros((5,len(params)))
        outer = np.zeros((len(params),len(y)))
        for j,param in enumerate(params):
            for a,b in combinations(FOLDS,2):
                valid = (folds==a)|(folds==b)
                scores = predict(family,param,x[~valid],y[~valid],x[valid])
                credit = points(scores*(2*y[valid]-1))
                inner[a,j] += credit[folds[valid]==b].sum()
                inner[b,j] += credit[folds[valid]==a].sum()
            for a in FOLDS:
                test = folds==a
                outer[j,test] = predict(family,param,x[~test],y[~test],x[test])
        best = inner.argmax(axis=1)
        results[family] = outer[best[folds],np.arange(len(y))]
        # Choose external-only settings from all five development folds.
        j = int(points(outer*(2*y-1)).sum(axis=1).argmax())
        tuning[family] = dict(grid=params, selected=[params[i] for i in best],
                              final=params[j], inner_points=inner.tolist())
        final[family] = predict(family,params[j],x,y,external,export=family=="boost")
    return results, final, tuning


def add_rules(scores,x,original):
    size = x[:,0]
    scores["size"] = size
    scores["v1"] = original
    scores["size_then_v1"] = np.where(size==0,original,size)
    scores["size_then_expanded"] = np.where(size==0,scores["expanded"],size)


def report(scores,y,groups=None,folds=None):
    sign = 2*y-1
    size = sign*scores["size"]
    base = points(size)
    summary = {}
    for name,s in scores.items():
        c = points(s*sign)
        row = dict(score=float(c.mean()),correct=int(sum(c==1)),ties=int(sum(c==.5)),
                   gained=int(sum(c>base)),lost=int(sum(c<base)))
        for k,mask in [("growth",size>0),("same",size==0),("shrink",size<0)]:
            row[k] = [int(mask.sum()),float(c[mask].sum())]
        if groups is not None:
            projects = np.unique(groups)
            row["projects"] = {p:float(c[groups==p].mean()) for p in projects}
            row["macro"] = float(np.mean(list(row["projects"].values())))
            row["folds"] = [float(c[folds==a].mean()) for a in FOLDS]
            totals = np.array([(c-base)[groups==p].sum() for p in projects])
            counts = np.array([sum(groups==p) for p in projects])
            draws = np.random.default_rng(42).integers(len(projects),size=(10000,len(projects)))
            row["gain_interval"] = np.quantile(totals[draws].sum(1)/counts[draws].sum(1),[.025,.975]).tolist()
        summary[name] = row
        print(name,round(100*c.mean(),3),row["ties"],row["gained"],row["lost"],
              [round(v*100,3) for v in row.get("gain_interval",[])])
    return summary


def main():
    rows,x,y,folds,groups,ext = inputs()
    with (DATA.parent/"held_out.csv").open() as f:
        old = list(csv.DictReader(f))
    if [r["id"] for r in rows] != [r["id"] for r in old]:
        raise ValueError("Old scores misaligned")
    results, final, settings = tune(x,y,folds,ext)
    add_rules(results,x,np.array([float(r["full"]) for r in old]))
    model = json.loads((ROOT/"model.json").read_text())
    add_rules(final,ext,(ext[:,:26]/model["scales"])@model["weights"])
    for filename, ids, mapping in [("experiments",[r["id"] for r in rows],results),
             ("external",[r["name"] for r in json.loads((DATA.parent/"edits.json").read_text())["external"]],final)]:
        with (DATA.parent/(filename+".csv")).open("w",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id",*mapping])
            writer.writerows(zip(ids,*mapping.values(),strict=True))
    dev = report(results,y,groups,folds)
    print("QuixBugs")
    check = report(final,np.ones(len(ext)))
    save("experiments.json",dict(settings=settings,development=dev,external=check))


if __name__=="__main__":
    main()


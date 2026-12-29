"""Project-held-out ranking experiment. Requires NumPy, Python 3.12."""
import csv
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data/processed/pairs.jsonl"
L2 = 1.0
EPS = 1e-10


def fit(x, y):
    """Newton steps for summed binary log loss plus L2/2 times squared norm."""
    # Mirroring makes the mean zero, so RMS is the mirrored standard deviation.
    scale = np.sqrt(np.mean(x*x, axis=0))
    scale[scale == 0] = 1
    z = np.vstack((x, -x)) / scale
    target = np.concatenate((y, 1-y))
    w = np.zeros(z.shape[1])
    penalty = L2 * np.eye(len(w))
    for _ in range(100):
        logits = z @ w
        p = np.exp(-np.logaddexp(0, -logits))
        gradient = z.T @ (p-target) + L2*w
        if np.max(np.abs(gradient)) < 1e-7:
            return scale, w
        hessian = z.T @ ((p*(1-p))[:, None]*z) + penalty
        w -= np.linalg.solve(hessian, gradient)
    raise RuntimeError("Model failed to converge")


def cross_validate(x, y, folds):
    scores = np.full(len(y), np.nan)
    for fold in range(5):
        test = folds == fold
        scales, weights = fit(x[~test], y[~test])
        scores[test] = (x[test]/scales) @ weights
    if not np.isfinite(scores).all():
        raise ValueError("Missing or invalid predictions")
    return scores


def points(margins):
    return np.where(abs(margins) <= EPS, 0.5, (margins > 0).astype(float))


def summarize(scores, y, groups, folds):
    sign = 2*y-1
    size = sign*scores["larger"]
    credits = {name: points(sign*s) for name,s in scores.items()}
    projects = np.unique(groups)

    def subset(mask):
        return dict(n=int(mask.sum()), **{k: float(v[mask].mean()) for k,v in credits.items()})

    per_project = {g: subset(groups == g) for g in projects}
    macro = {k: float(np.mean([v[k] for v in per_project.values()])) for k in scores}
    # Resample whole projects together, keeping paired out-of-fold results fixed.
    diff = credits["full"] - credits["larger"]
    totals = np.array([diff[groups == g].sum() for g in projects])
    sizes = np.array([(groups == g).sum() for g in projects])
    draws = np.random.default_rng(42).integers(len(projects),
                                                size=(10000, len(projects)))
    gain = totals[draws].sum(axis=1)/sizes[draws].sum(axis=1)
    return dict(chance_expected=0.5, pooled=subset(np.ones(len(y), dtype=bool)),
                macro=macro, ties={k:int((v == .5).sum()) for k,v in credits.items()},
                correct={k:int((v == 1).sum()) for k,v in credits.items()},
                gain_full_vs_larger=float(diff.mean()),
                gain_95_interval=np.quantile(gain,[.025,.975]).tolist(),
                by_size={"growth":subset(size>0),"same":subset(size==0),"shrink":subset(size<0)},
                by_fold=[subset(folds==f) for f in range(5)], by_project=per_project)


def load():
    manifest = json.loads((ROOT/"preparation.json").read_text())
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != manifest["pairs_sha256"]:
        raise ValueError("Pair file changed")
    rows = [json.loads(line) for line in DATA.read_text().splitlines()]
    names = manifest["features"]
    seen, owners = set(), {}
    for r in rows:
        if (manifest["folds"][r["project"]] != r["fold"] or r["id"] in seen
                or r["b_is_fix"] not in (0,1) or list(r["delta"]) != names):
            raise ValueError("Unexpected split or schema")
        seen.add(r["id"])
        for identity in [r["commit"], *r["hashes"]]:
            if owners.setdefault(identity, r["fold"]) != r["fold"]:
                raise ValueError("Cross-fold overlap")
    return manifest, rows


def save(name, obj):
    (ROOT/name).write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n", encoding="utf8")


def main():
    manifest, rows = load()
    names = manifest["features"]
    y = np.array([r["b_is_fix"] for r in rows])
    folds = np.array([r["fold"] for r in rows])
    groups = np.array([r["project"] for r in rows])
    x = np.array([[r["delta"][k] for k in names] for r in rows], dtype=float)
    rate_keys = [k for k in names if k not in ("nodes","statements")]
    rates = np.array([[[v[k]/v["nodes"] for k in rate_keys] for v in r["vectors"]] for r in rows])
    variants = {"two":x[:, [names.index(k) for k in ("conditions","loops")]],
                "no_size":x[:, [names.index(k) for k in rate_keys]],
                "rates":rates[:,1]-rates[:,0], "full":x}
    scores = {"larger": x[:,names.index("nodes")]}
    for key, matrix in variants.items():
        scores[key] = cross_validate(matrix, y, folds)
    result = summarize(scores, y, groups, folds)
    metadata = dict(version="lr-1", python=platform.python_version(), numpy=np.__version__,
                    l2=L2, pairs_sha256=manifest["pairs_sha256"])
    save("evaluation.json", dict(**metadata, **result))
    with (DATA.parent/"held_out.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id","project","fold","b_is_fix",*scores])
        for i,r in enumerate(rows):
            writer.writerow([r["id"], groups[i], folds[i], y[i], *[s[i] for s in scores.values()]])
    # Fit the preselected model on all pairs only after the evaluation is complete.
    scale, weights = fit(x,y)
    save("model.json", dict(**metadata, features=names, scales=scale.tolist(),
                            weights=weights.tolist(), intercept=0, tie_threshold=EPS))
    print(json.dumps({k:v for k,v in result.items() if k!="by_project"}, indent=2))
    print(sorted(zip(names, weights.tolist()),key=lambda kv:-abs(kv[1]))[:6])


if __name__ == "__main__":
    main()

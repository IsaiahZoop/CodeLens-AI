"""Portable inference for the experimental pairwise gradient boosted model."""
import argparse
import ast
from collections import Counter
import json
import math
from pathlib import Path

from features import parse_function, measure, delta


def extra(fn):
    nodes = list(ast.walk(fn))
    types = Counter(type(n).__name__ for n in nodes)
    counts = {s: types[s] for s in ("Add","Sub","Mult","Div","FloorDiv","Mod","Pow","USub",
              "Not","And","Or","Slice","Attribute","Assign","IfExp","Tuple","List","Dict","Set",
              "keyword","Starred","Break","Continue","Yield","With","Await")}
    nums = [n.value for n in nodes if isinstance(n,ast.Constant) and type(n.value) in (int,float)]
    strings = [n.value for n in nodes if isinstance(n,ast.Constant) and type(n.value) is str]
    reads = Counter(n.id for n in nodes if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load))
    calls = [n for n in nodes if isinstance(n,ast.Call)]
    returns = [n.value for n in nodes if isinstance(n,ast.Return)]
    counts.update(numbers=len(nums), zeros=nums.count(0), ones=nums.count(1),
                  magnitude=sum(min(abs(v),100) for v in nums),
                  strings=len(strings), chars=sum(map(len,strings)),
                  nulls=sum(isinstance(n,ast.Constant) and n.value is None for n in nodes),
                  true=sum(isinstance(n,ast.Constant) and n.value is True for n in nodes),
                  false=sum(isinstance(n,ast.Constant) and n.value is False for n in nodes),
                  distinct_reads=len(reads), reads=sum(reads.values()), writes=types["Store"],
                  positional=sum(len(c.args) for c in calls),
                  defaults=len(fn.args.defaults)+sum(v is not None for v in fn.args.kw_defaults),
                  return_nodes=sum(sum(1 for _ in ast.walk(v)) for v in returns if v is not None))
    for kind in (ast.Constant,ast.Call,ast.Name,ast.BinOp,ast.Compare,ast.Subscript):
        counts["return_"+kind.__name__] = sum(isinstance(v,kind) for v in returns)
    return counts



def pack(model, names, leaves):
    # Training only. Pin scikit-learn and verify every exported prediction.
    trees = []
    for (tree,) in model._predictors:
        trees.append([[int(n["feature_idx"]), float(n["num_threshold"]),
                       int(n["left"]), int(n["right"])] if not n["is_leaf"]
                      else [float(n["value"])] for n in tree.nodes])
    return dict(version="boost-1", features=names, max_leaf_nodes=leaves,
                offset=float(model._baseline_prediction.item()), trees=trees)


def margin(row, model):
    def probability(sign):
        total = model["offset"]
        for tree in model["trees"]:
            n = tree[0]
            while len(n) != 1:
                col, threshold, left, right = n
                n = tree[left if sign*row[col] <= threshold else right]
            total += n[0]
        return 1/(1+math.exp(-total))
    return probability(1)-probability(-1)


def compare(a, b, model):
    if a.name != b.name:
        raise ValueError("Expected revisions of the same function")
    d = delta(measure(a)|extra(a),measure(b)|extra(b))
    score = margin([d[k] for k in model["features"]],model)
    return {"experimental_preference":"tie" if abs(score)<=1e-10 else ("B" if score>0 else "A"),
            "ranking_margin":score, "node_change":d["nodes"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a",type=Path)
    parser.add_argument("b",type=Path)
    args = parser.parse_args()
    model = json.loads(Path(__file__).with_name("boost_model.json").read_text())
    try:
        print(json.dumps(compare(*(parse_function(p.read_text(encoding="utf-8-sig"))
                                   for p in (args.a,args.b)),model),indent=2))
    except (OSError,ValueError,SyntaxError,RecursionError) as exc:
        parser.error(str(exc))

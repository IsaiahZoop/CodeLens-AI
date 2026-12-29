"""Experimental pair ranking. This is not a correctness or defect probability."""
import argparse
import json
from math import fsum
from pathlib import Path

from features import compare, parse_function

MODEL = Path(__file__).with_name("model.json")


def rank(d, model):
    keys = model["features"]
    if set(d) != set(keys):
        raise ValueError("Model feature mismatch")
    terms = {k: d[k]/s*w for k,s,w in zip(keys, model["scales"], model["weights"], strict=True)
             if d[k] != 0}
    score = fsum(terms.values())
    preference = "tie" if abs(score) <= model["tie_threshold"] else ("B" if score > 0 else "A")
    return {"experimental_preference":preference, "score":score,
            "contributions":dict(sorted(terms.items(), key=lambda x:-abs(x[1])))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a", type=Path)
    parser.add_argument("b", type=Path)
    args = parser.parse_args()
    try:
        d = compare(*(parse_function(p.read_text(encoding="utf-8-sig")) for p in (args.a,args.b)))
        print(json.dumps(rank(d,json.loads(MODEL.read_text())), indent=2))
    except (OSError, SyntaxError, ValueError, RecursionError) as exc:
        parser.error(str(exc))

"""Shared, static single-function and revision analysis for Python 3.12."""
import argparse
import ast
from collections import Counter
import json
from pathlib import Path
from textwrap import dedent

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
BLOCKS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.TryStar,
          ast.With, ast.AsyncWith, ast.Match)
OPS = ("Eq", "NotEq", "Lt", "LtE", "Gt", "GtE", "Is", "IsNot", "In", "NotIn")


def parse_function(source):
    module = ast.parse(dedent(source))
    if len(module.body) != 1 or not isinstance(module.body[0], FUNCTIONS):
        raise ValueError("Expected exactly one Python function")
    fn = module.body[0]
    # Check contextual syntax (e.g. break outside a loop). Never run the result.
    compile(module, "<input>", "exec")
    normalize(fn)
    return fn


def normalize(fn):
    fn.decorator_list = []
    for node in ast.walk(fn):
        if isinstance(node, (*FUNCTIONS, ast.ClassDef)) and ast.get_docstring(node) is not None:
            node.body.pop(0)


def measure(fn):
    """Whole-subtree counts. Branch metrics exclude nested callable bodies."""
    nodes = list(ast.walk(fn))
    c = Counter(type(n).__name__ for n in nodes)
    args = fn.args
    result = dict(nodes=len(nodes), statements=sum(isinstance(n, ast.stmt) for n in nodes)-1,
                  parameters=len(args.posonlyargs)+len(args.args)+len(args.kwonlyargs)
                  + int(args.vararg is not None)+int(args.kwarg is not None),
                  conditions=c["If"], loops=c["For"]+c["AsyncFor"]+c["While"],
                  returns=c["Return"], raises=c["Raise"], calls=c["Call"],
                  handlers=c["ExceptHandler"], asserts=c["Assert"], subscripts=c["Subscript"],
                  bool_links=sum(len(n.values)-1 for n in nodes if isinstance(n, ast.BoolOp)),
                  comprehensions=c["comprehension"], guards=0, nesting=0, complexity=1)
    result.update({op: c[op] for op in OPS})
    stack = [(s, 0) for s in fn.body]
    while stack:
        n, depth = stack.pop()
        if isinstance(n, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(n, BLOCKS):
            depth += 1
            result["nesting"] = max(depth, result["nesting"])
        if isinstance(n, ast.If) and not n.orelse and isinstance(n.body[-1], (ast.Return, ast.Raise)):
            result["guards"] += 1
        if isinstance(n, (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler)):
            result["complexity"] += 1
        elif isinstance(n, ast.BoolOp):
            result["complexity"] += len(n.values)-1
        elif isinstance(n, ast.comprehension):
            result["complexity"] += 1+len(n.ifs)
        elif isinstance(n, ast.match_case):
            wildcard = isinstance(n.pattern, ast.MatchAs) and n.pattern.pattern is None
            result["complexity"] += int(not wildcard) + int(n.guard is not None)
        stack.extend((child, depth) for child in ast.iter_child_nodes(n))
    return result


def delta(a, b):
    if a.keys() != b.keys():
        raise ValueError("Feature schema mismatch")
    return {key: b[key]-a[key] for key in a}


def compare(a, b):
    if a.name != b.name:
        raise ValueError("Expected revisions with the same function name")
    return delta(measure(a), measure(b))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("revision", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        a = parse_function(args.original.read_text(encoding="utf-8-sig"))
        if args.revision:
            b = parse_function(args.revision.read_text(encoding="utf-8-sig"))
            print(json.dumps({"revision_minus_original": compare(a, b)}, indent=2))
        else:
            print(json.dumps(measure(a), indent=2))
    except (SyntaxError, ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))

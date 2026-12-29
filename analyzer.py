"""Extract measurements from Python source without executing it."""
import ast


def count_loops(tree: ast.AST) -> int:
    """Count for, async for, and while statements, including nested ones."""
    return sum(isinstance(node, (ast.For, ast.AsyncFor, ast.While)) for node in ast.walk(tree))


def analyze(source: str) -> dict[str, int]:
    tree = ast.parse(source)
    conditions = sum(isinstance(node, ast.If) for node in ast.walk(tree))
    return {"if statements": conditions, "loops": count_loops(tree)}


if __name__ == "__main__":
    import argparse
    import tokenize

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="Path to a trusted Python source file")
    args = parser.parse_args()
    try:
        with tokenize.open(args.file) as file:
            results = analyze(file.read())
    except (OSError, SyntaxError, UnicodeError, ValueError) as error:
        parser.error(str(error))
    for name, value in results.items():
        print(name, "=", value)

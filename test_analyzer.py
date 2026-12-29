import ast
import unittest

from analyzer import analyze, count_loops


class AnalyzerTests(unittest.TestCase):
    def test_counts_if_and_elif(self):
        source = "if x: pass\nelif y: pass\nelse: pass"
        self.assertEqual(analyze(source)["if statements"], 2)

    def test_ignores_text_and_does_not_execute(self):
        source = "raise RuntimeError('if x: pass')  # if y: pass"
        self.assertEqual(analyze(source)["if statements"], 0)

    def test_nested_loop_integration(self):
        source = "for row in rows:\n    for item in row:\n        if item: break"
        self.assertEqual(analyze(source), {"if statements": 1, "loops": 2})

    def test_invalid_source(self):
        with self.assertRaises(SyntaxError):
            analyze("if x")


class LoopTests(unittest.TestCase):
    def test_loop_counts(self):
        cases = [
            ("# for x in items:\nprint('while')", 0),
            ("for x in xs:\n    while x: break", 2),
            ("async def read(xs):\n    async for x in xs: pass", 1),
            ("values = [x for x in xs]", 0),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(count_loops(ast.parse(source)), expected)

import unittest

from features import compare, measure, parse_function


class FeatureTests(unittest.TestCase):
    def test_structure(self):
        f = parse_function("""def f(x, /, y, *args, z, **kwargs):
            if x and y:
                for a in args:
                    if a != z:
                        raise ValueError()
            return [v for v in args if v > 0]
        """)
        m = measure(f)
        self.assertEqual(len(m), 26)
        self.assertEqual([m[k] for k in ("complexity","nesting","parameters","guards","NotEq","Gt")],
                         [7,3,5,1,1,1])

    def test_comparison_symmetry(self):
        a = parse_function("def check(x): return x == 0")
        b = parse_function("def check(x): return x != 0")
        self.assertEqual(compare(a,b)["Eq"], -1)
        self.assertEqual(compare(b,a), {k:-v for k,v in compare(a,b).items()})
        self.assertFalse(any(compare(a,a).values()))

    def test_scope_and_handlers(self):
        f = parse_function("""async def read():
            def nested(x):
                if x: return x
            try:
                return await next_item()
            except ValueError:
                return None
        """)
        self.assertEqual(measure(f)["complexity"], 2)
        self.assertEqual(measure(f)["handlers"], 1)

    def test_normalization_and_no_execution(self):
        a = parse_function("@missing()\ndef f(x=missing()):\n    'doc'\n    raise Exception()")
        b = parse_function("def f(x=missing()): raise Exception()")
        self.assertEqual(measure(a), measure(b))

    def test_rejects(self):
        with self.assertRaises(ValueError):
            parse_function("def f(): pass\nprint(1)")
        with self.assertRaises(SyntaxError):
            parse_function("def f(): break")
        with self.assertRaises(ValueError):
            compare(parse_function("def f(): pass"), parse_function("def g(): pass"))

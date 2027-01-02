import unittest
from src.pratt import parse_expr, eval_ast


class TestPratt(unittest.TestCase):
    def test_precedence_and_right_assoc_power(self):
        self.assertEqual(eval_ast(parse_expr("2 + 3 * 4")), 14.0)
        self.assertEqual(eval_ast(parse_expr("2 ^ 3 ^ 2")), 512.0)  # right-associative 2^(3^2)
        self.assertEqual(eval_ast(parse_expr("-2 ^ 2")), -4.0)      # -(2^2) since ^ binds tighter than unary -
        self.assertAlmostEqual(eval_ast(parse_expr("sqrt(x^2 + y^2)"), {"x": 3, "y": 4}), 5.0)

    def test_errors(self):
        with self.assertRaises(ValueError):
            parse_expr("1 + (2 * 3")
        with self.assertRaises(ZeroDivisionError):
            eval_ast(parse_expr("1 / 0"))


if __name__ == "__main__":
    unittest.main()

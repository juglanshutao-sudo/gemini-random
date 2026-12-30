import cmath, math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from stencils import forward_diff, central_diff_2, central_diff_4, complex_step_diff

class TestStencils(unittest.TestCase):
    def test_complex_step_hits_machine_precision(self):
        f = lambda x: cmath.exp(x) * cmath.sin(x) if isinstance(x, complex) else math.exp(x) * math.sin(x)
        exact = math.exp(1.2) * (math.sin(1.2) + math.cos(1.2))
        self.assertLess(abs(complex_step_diff(f, 1.2, 1e-12) - exact), 1e-14)
        self.assertLess(abs(central_diff_4(f, 1.2, 1e-3) - exact), 1e-10)
        self.assertLess(abs(central_diff_2(f, 1.2, 1e-5) - exact), 1e-9)
        self.assertLess(abs(forward_diff(f, 1.2, 1e-7) - exact), 1e-6)

if __name__ == "__main__":
    unittest.main()

import unittest, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from scheme_vm import SchemeVM, compile_program, disassemble

class TestSchemeVM(unittest.TestCase):
    def test_lexical_closures_and_mutation(self):
        code = """
        (define (make-counter start)
          (lambda (step) (begin (set! start (+ start step)) start)))
        (define c1 (make-counter 10))
        (define c2 (make-counter 100))
        (list (c1 5) (c2 1) (c1 3))
        """
        vm = SchemeVM()
        self.assertEqual(repr(vm.run(code)), "(15 101 18)")

    def test_100k_mutual_tail_recursion_constant_stack(self):
        code = """
        (define (even? n) (if (= n 0) #t (odd? (- n 1))))
        (define (odd? n) (if (= n 0) #f (even? (- n 1))))
        (even? 100000)
        """
        vm = SchemeVM()
        self.assertIs(vm.run(code), True)
        self.assertLessEqual(vm.max_frame_depth, 3)  # Proves true O(1) TCO!

    def test_stress_gc_preserves_closures_and_lists(self):
        code = """
        (define (build n acc) (if (= n 0) acc (build (- n 1) (cons n acc))))
        (car (cdr (build 60 '())))
        """
        vm = SchemeVM(stress_gc=True)
        self.assertEqual(vm.run(code), 2)
        self.assertGreater(vm.gc_runs, 50)
        self.assertGreater(vm.gc_freed, 0)

    def test_disassembler(self):
        txt = disassemble(compile_program("(+ 1 2)"))
        self.assertIn("CALL", txt)

if __name__ == "__main__":
    unittest.main()

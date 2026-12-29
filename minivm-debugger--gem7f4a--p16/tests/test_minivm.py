import unittest
import minivm


class TestMiniVM(unittest.TestCase):
    def test_recursive_fibonacci_and_time_travel(self):
        src = """
        fn fib(n) {
            if (n <= 1) { return n; }
            return fib(n - 1) + fib(n - 2);
        }
        let ans = fib(7);
        print(ans);
        """
        vm = minivm.compile_and_load(src)
        end = vm.run_to_end()
        self.assertTrue(end.halted)
        self.assertEqual(end.stdout, [13])
        total_ticks = end.tick
        self.assertGreater(total_ticks, 50)

        # Time-travel back to tick 0 and verify exact restoration
        s0 = vm.goto_tick(0)
        self.assertEqual(s0.stdout, [])
        self.assertEqual(s0.frames[0]["locals"], {})

        # Step forward again to end and verify identical state
        s_end = vm.goto_tick(total_ticks)
        self.assertEqual(s_end.stdout, [13])
        self.assertEqual(s_end.frames[0]["locals"]["ans"], 13)

    def test_while_loop_gcd_and_diff(self):
        src = """
        let a = 48;
        let b = 18;
        while (b != 0) {
            let t = b;
            b = a % b;
            a = t;
        }
        print(a);
        """
        vm = minivm.compile_and_load(src)
        end = vm.run_to_end()
        self.assertEqual(end.stdout, [6])
        diff = vm.diff_ticks(0, end.tick)
        self.assertEqual(diff["locals_diff"]["a"]["after"], 6)
        self.assertEqual(diff["stdout_delta"], [6])


if __name__ == "__main__":
    unittest.main()

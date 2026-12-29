import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from wasm_vm import WasmStackVM, OutOfFuelError, TrapError


class TestWasmVMV2(unittest.TestCase):
    def test_factorial_loop_and_memory(self):
        prog = [
            ("i32.const", 6), ("local.set", 0),
            ("i32.const", 1), ("local.set", 1),
            ("local.get", 1), ("local.get", 0), ("i32.mul",), ("local.set", 1),
            ("local.get", 0), ("i32.const", 1), ("i32.sub",), ("local.set", 0),
            ("i32.const", 1), ("local.get", 0), ("i32.lt_s",), ("br_if", 4),
            ("i32.const", 0), ("local.get", 1), ("i32.store",),
            ("i32.const", 0), ("i32.load",),
        ]
        self.assertEqual(WasmStackVM(1, 500).execute(prog), [("i32", 720)])

    def test_div_s_int32_min_overflow_and_bounds_traps(self):
        with self.assertRaises(TrapError):
            WasmStackVM().execute([("i32.const", -2147483648), ("i32.const", -1), ("i32.div_s",)])
        with self.assertRaises(TrapError):
            WasmStackVM().execute([("br", -1)])
        with self.assertRaises(TrapError):
            WasmStackVM().execute([("local.get", 5)])
        with self.assertRaises(TrapError):
            WasmStackVM().execute([("local.set", 0)])
        with self.assertRaises(OutOfFuelError):
            WasmStackVM(fuel=15).execute([("br", 0)])


if __name__ == "__main__":
    unittest.main()

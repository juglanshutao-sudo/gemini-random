import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from wasm_vm import WasmStackVM, OutOfFuelError, TrapError


class TestWasmVM(unittest.TestCase):
    def test_factorial_loop_and_memory_store(self):
        # Compute 6! = 720 in local 1, store at mem[0], reload
        prog = [
            ("i32.const", 6), ("local.set", 0),   # n = 6
            ("i32.const", 1), ("local.set", 1),   # acc = 1
            # loop pc=4:
            ("local.get", 1), ("local.get", 0), ("i32.mul",), ("local.set", 1),
            ("local.get", 0), ("i32.const", 1), ("i32.sub",), ("local.set", 0),
            ("i32.const", 1), ("local.get", 0), ("i32.lt_s",), ("br_if", 4),
            ("i32.const", 0), ("local.get", 1), ("i32.store",),
            ("i32.const", 0), ("i32.load",),
        ]
        vm = WasmStackVM(mem_pages=1, fuel=500)
        res = vm.execute(prog)
        self.assertEqual(res, [("i32", 720)])

    def test_fuel_metering_traps_infinite_loop(self):
        vm = WasmStackVM(fuel=20)
        with self.assertRaises(OutOfFuelError):
            vm.execute([("br", 0)])

    def test_type_mismatch_traps(self):
        vm = WasmStackVM(fuel=50)
        with self.assertRaises(TrapError):
            vm.execute([("i32.const", 1), ("f64.const", 2.0), ("i32.add",)])


if __name__ == "__main__":
    unittest.main()

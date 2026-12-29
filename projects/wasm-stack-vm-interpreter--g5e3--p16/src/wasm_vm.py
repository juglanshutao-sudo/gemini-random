"""Minimal WebAssembly-inspired typed stack bytecode VM with linear memory & fuel metering (V2)."""
from __future__ import annotations
import struct
from typing import List, Tuple, Any


class OutOfFuelError(RuntimeError):
    pass


class TrapError(RuntimeError):
    pass


def _i32(v: int) -> int:
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v & 0x80000000 else v


class WasmStackVM:
    def __init__(self, mem_pages: int = 1, fuel: int = 10000):
        if mem_pages < 0 or fuel < 0:
            raise ValueError("mem_pages and fuel must be >= 0")
        self.memory = bytearray(mem_pages * 65536)
        self.fuel = fuel
        self.stack: List[Tuple[str, Any]] = []
        self.locals: List[Tuple[str, Any]] = []

    def _pop(self, expected_type: str):
        if not self.stack:
            raise TrapError("stack underflow")
        t, v = self.stack.pop()
        if t != expected_type:
            raise TrapError(f"type mismatch: expected {expected_type}, got {t}")
        return v

    def execute(self, program: List[Tuple[Any, ...]], locals_init: List[Tuple[str, Any]] | None = None) -> List[Tuple[str, Any]]:
        self.locals = list(locals_init or [])
        pc = 0
        n = len(program)
        while pc < n:
            if self.fuel <= 0:
                raise OutOfFuelError("execution ran out of fuel")
            self.fuel -= 1
            ins = program[pc]
            op = ins[0]
            if op == "i32.const":
                self.stack.append(("i32", _i32(int(ins[1]))))
            elif op == "f64.const":
                self.stack.append(("f64", float(ins[1])))
            elif op == "local.get":
                idx = int(ins[1])
                if idx < 0 or idx >= len(self.locals):
                    raise TrapError(f"invalid local index: {idx}")
                self.stack.append(self.locals[idx])
            elif op == "local.set":
                idx = int(ins[1])
                if idx < 0:
                    raise TrapError(f"invalid local index: {idx}")
                if not self.stack:
                    raise TrapError("stack underflow")
                val = self.stack.pop()
                while len(self.locals) <= idx:
                    self.locals.append(("i32", 0))
                self.locals[idx] = val
            elif op == "i32.add":
                b, a = self._pop("i32"), self._pop("i32")
                self.stack.append(("i32", _i32(a + b)))
            elif op == "i32.sub":
                b, a = self._pop("i32"), self._pop("i32")
                self.stack.append(("i32", _i32(a - b)))
            elif op == "i32.mul":
                b, a = self._pop("i32"), self._pop("i32")
                self.stack.append(("i32", _i32(a * b)))
            elif op == "i32.div_s":
                b, a = self._pop("i32"), self._pop("i32")
                if b == 0:
                    raise TrapError("integer divide by zero")
                if a == -0x80000000 and b == -1:
                    raise TrapError("integer overflow")
                q = abs(a) // abs(b)
                if (a < 0) ^ (b < 0):
                    q = -q
                self.stack.append(("i32", _i32(q)))
            elif op == "i32.lt_s":
                b, a = self._pop("i32"), self._pop("i32")
                self.stack.append(("i32", 1 if a < b else 0))
            elif op == "f64.add":
                b, a = self._pop("f64"), self._pop("f64")
                self.stack.append(("f64", a + b))
            elif op == "i32.store":
                val = self._pop("i32")
                addr = self._pop("i32")
                if addr < 0 or addr + 4 > len(self.memory):
                    raise TrapError("out-of-bounds memory store")
                struct.pack_into("<i", self.memory, addr, val)
            elif op == "i32.load":
                addr = self._pop("i32")
                if addr < 0 or addr + 4 > len(self.memory):
                    raise TrapError("out-of-bounds memory load")
                self.stack.append(("i32", struct.unpack_from("<i", self.memory, addr)[0]))
            elif op == "br":
                target = int(ins[1])
                if target < 0 or target >= n:
                    raise TrapError(f"invalid branch target: {target}")
                pc = target
                continue
            elif op == "br_if":
                target = int(ins[1])
                cond = self._pop("i32")
                if cond != 0:
                    if target < 0 or target >= n:
                        raise TrapError(f"invalid branch target: {target}")
                    pc = target
                    continue
            elif op == "halt":
                break
            else:
                raise TrapError(f"unknown opcode: {op}")
            pc += 1
        return list(self.stack)

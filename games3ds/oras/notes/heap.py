"""Heap snapshot helpers for the 3DS bench (find values that change per update).

    from heap import Heap
    h = Heap(emu)              # lists mapped pages in 0x08000000-0x10000000 once
    a = h.snap()               # numpy uint32 array of all mapped pages, in page order
    h.addr(i)                  # guest address of word index i
"""
import ctypes as C

import numpy as np


class Heap:
    def __init__(self, emu, lo=0x08000000, hi=0x10000000):
        self.emu = emu
        emu.host(lo)  # make sure the page table is found
        self.pages = [v for v in range(lo, hi, 0x1000) if emu.host(v)]
        self.hosts = [emu.host(v) for v in self.pages]

    def snap(self):
        buf = bytearray(len(self.pages) * 0x1000)
        mv = memoryview(buf)
        for i, h in enumerate(self.hosts):
            mv[i * 0x1000:(i + 1) * 0x1000] = C.string_at(h, 0x1000)
        return np.frombuffer(bytes(buf), dtype=np.uint32)

    def addr(self, i):
        return self.pages[i >> 10] + (i & 0x3FF) * 4

    def index(self, addr):
        return self.pages.index(addr & ~0xFFF) * 1024 + (addr & 0xFFF) // 4

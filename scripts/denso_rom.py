#!/usr/bin/env python3
"""Decode a Denso 7gdaq000-class engine-ECU ROM image.

This is the one module that *owns* the ROM. Every fact about the image layout
lives here and nowhere else: the big-endian word format, the self-describing
"framed" table header, the `FD B9 <table>` addressing idiom the firmware uses to
reference calibration tables, the fuel/ignition primary-map geometry, and the
(estimated) rpm/load axis overlays. The CLI scripts around it
(`find_tables.py`, `analyze_roles.py`, `extract_maps.py`, `render_heatmaps.py`,
`render_tables.py`) are thin adapters: they parse argv, call this module, and
write a CSV or PNG.

Pure standard library on purpose — the decode logic carries no numpy/matplotlib
dependency, so it is testable with a tiny synthetic buffer and no real firmware.
See `test_denso_rom.py`.

Vocabulary
----------
Framed table   A 1-D table with a self-describing header `10 00 N0 00 00 0N`
               followed by N big-endian words.
Bare table     A table/curve with no header; its length runs to the next
               referenced table start, with trailing 0x8A82/0xFFFF padding
               trimmed.
Q12            The firmware's fixed-point convention: value / 4096.
Driving input  The sensor/state variable (loaded via `FD BB <var>`) that indexes
               a table. This module reports the raw variable *addresses*; naming
               them (RPM, LOAD, ...) is the adapter's job.
"""
from __future__ import annotations

from dataclasses import dataclass, field


# --- image layout constants (the only place these live) --------------------
CAL_LO, CAL_HI = 0x1800, 0x36FF          # calibration-data block
CODE_LO, CODE_HI = 0x3700, 0x10000       # program code
RPM_FULLSCALE = 6144                     # from the 0x6000 preamble descriptor

# Primary rpm x load maps: name -> (addr, n_load, n_rpm, preamble, scale, unit).
# Stored big-endian, load-major (load=columns, rpm=rows), after a 10-word
# preamble. Grids come back raw; the adapter multiplies by `scale`.
_PRIMARY = {
    "fuel":     (0x23EC, 7,  19, 10, 1.0,       "inj count"),
    "ignition": (0x210E, 11, 19, 10, 1 / 128.0, "°BTDC"),
}

_BARE_PAD = (0x8A82, 0xFFFF)             # trailing filler trimmed from bare tables


@dataclass(frozen=True)
class Table:
    """One calibration table the firmware references via `FD B9 <addr>`.

    Carries everything derivable from the ROM in a single pass: the catalog
    facts (storage kind, how many code sites reference it, the decoded values)
    and the role facts (which index variables drive it, which interpolation
    routines read it). `index_vars` and `interp` are raw addresses; labelling
    them is the caller's responsibility.
    """
    addr: int
    storage: str                 # "framed" | "bare"
    code_refs: int               # number of FD B9 sites pointing at addr
    values: list[int]
    index_vars: list[int]        # raw FD BB variable addresses, in first-seen order
    interp: list[int]            # raw interpolator call targets, sorted

    @property
    def min(self) -> int:
        return min(self.values) if self.values else 0

    @property
    def max(self) -> int:
        return max(self.values) if self.values else 0

    @property
    def q12_range(self) -> tuple[float, float]:
        return (self.min / 4096, self.max / 4096)


@dataclass(frozen=True)
class PrimaryMap:
    """A fuel or ignition rpm x load surface.

    `grid` is raw integers, indexed [load][rpm] with low load first. Multiply by
    `scale` for engineering units (degrees BTDC for ignition; fuel is 1.0).
    """
    name: str
    addr: int
    n_load: int
    n_rpm: int
    scale: float
    unit: str
    grid: list[list[int]]


class DensoRom:
    """A decoded Denso ROM image.

    Construct from bytes (`DensoRom(data)`) or a path (`DensoRom.from_path(p)`).
    The constructor scans the code region once for the `FD B9` table-reference
    idiom and caches the discovered table starts; `tables()` decodes them.
    """

    def __init__(self, data: bytes):
        self._d = data
        self._starts, self._refs, self._idx, self._interp = self._scan()

    @classmethod
    def from_path(cls, path: str) -> "DensoRom":
        with open(path, "rb") as f:
            return cls(f.read())

    # --- low-level ---------------------------------------------------------
    def _word(self, o: int) -> int:
        d = self._d
        return (d[o] << 8) | d[o + 1]

    def _framed_n(self, o: int):
        """N for a self-describing header `10 00 N0 00 00 0N`, else None."""
        d = self._d
        if (d[o] == 0x10 and d[o + 1] == 0x00 and d[o + 3] == 0x00 and
                d[o + 4] == 0x00 and (d[o + 2] >> 4) == d[o + 5] and
                1 <= d[o + 5] <= 15 and (d[o + 2] & 0x0F) == 0):
            return d[o + 5]
        return None

    def _setup_block(self, pos: int):
        """Index vars (FD BB) around the FD B9 at pos, and the interp call.

        Mirrors the firmware idiom: index variables are loaded in a short window
        before the table-base load and/or just after it, then an interpolation
        routine is called (`9D BB/FB <routine>`).
        """
        d = self._d
        idxs, interp = [], None
        for j in range(max(0, pos - 14), pos):
            if d[j] == 0xFD and d[j + 1] == 0xBB:
                idxs.append(self._word(j + 2))
        k = pos + 4
        while k < min(pos + 40, CODE_HI - 3):
            if d[k] == 0xFD and d[k + 1] == 0xBB:
                idxs.append(self._word(k + 2)); k += 4; continue
            if d[k] == 0x9D and d[k + 1] in (0xBB, 0xFB):
                interp = self._word(k + 2); break
            k += 1
        return idxs, interp

    def _scan(self):
        """Single pass over the code region for `FD B9 <table>` references.

        Returns the sorted table starts plus, per start address, the reference
        count, the ordered unique index variables, and the set of interpolators.
        """
        d = self._d
        refs: dict[int, int] = {}
        idx: dict[int, list[int]] = {}
        interp: dict[int, set[int]] = {}
        for i in range(CODE_LO, CODE_HI - 3):
            if d[i] == 0xFD and d[i + 1] == 0xB9:
                a = self._word(i + 2)
                if CAL_LO <= a <= CAL_HI:
                    refs[a] = refs.get(a, 0) + 1
                    ixs, itp = self._setup_block(i)
                    lst = idx.setdefault(a, [])
                    for x in ixs:
                        if x not in lst:
                            lst.append(x)
                    if itp is not None:
                        interp.setdefault(a, set()).add(itp)
        return sorted(refs), refs, idx, interp

    def _values(self, a: int) -> tuple[str, list[int]]:
        """Decode the table at start address `a`: (storage, values)."""
        starts = self._starts
        nxt = starts[starts.index(a) + 1] if starts.index(a) + 1 < len(starts) else CAL_HI + 1
        n = self._framed_n(a)
        if n:                                    # self-describing 1-D table
            return "framed", [self._word(a + 6 + 2 * k) for k in range(n)]
        vals = [self._word(a + 2 * k) for k in range((nxt - a) // 2)]
        while vals and vals[-1] in _BARE_PAD:    # trim trailing filler
            vals.pop()
        return "bare", vals

    # --- public interface --------------------------------------------------
    def tables(self) -> list[Table]:
        """Every referenced calibration table, sorted by address."""
        out = []
        for a in self._starts:
            storage, vals = self._values(a)
            out.append(Table(
                addr=a,
                storage=storage,
                code_refs=self._refs[a],
                values=vals,
                index_vars=list(self._idx.get(a, [])),
                interp=sorted(self._interp.get(a, set())),
            ))
        return out

    def table(self, addr: int) -> Table:
        """The single table at `addr` (must be a referenced start)."""
        if addr not in self._refs:
            raise KeyError(f"0x{addr:04X} is not a referenced table start")
        storage, vals = self._values(addr)
        return Table(
            addr=addr,
            storage=storage,
            code_refs=self._refs[addr],
            values=vals,
            index_vars=list(self._idx.get(addr, [])),
            interp=sorted(self._interp.get(addr, set())),
        )

    def primary_map(self, name: str) -> PrimaryMap:
        """The fuel or ignition rpm x load surface, raw grid + scale."""
        if name not in _PRIMARY:
            raise KeyError(f"unknown primary map {name!r}; "
                           f"expected one of {sorted(_PRIMARY)}")
        addr, n_load, n_rpm, preamble, scale, unit = _PRIMARY[name]
        gs = addr + 2 * preamble
        grid = [[self._word(gs + 2 * (r * n_load + c)) for r in range(n_rpm)]
                for c in range(n_load)]
        return PrimaryMap(name, addr, n_load, n_rpm, scale, unit, grid)

    # --- estimated axis overlays (NOT decoded from the ROM) ----------------
    def estimated_rpm_axis(self, n: int) -> list[int]:
        """Uniform rpm estimate across n columns (~0..RPM_FULLSCALE)."""
        return [round(i * RPM_FULLSCALE / (n - 1) / 10) * 10 for i in range(n)]

    def estimated_load_kpa(self, n: int) -> list[int]:
        """Estimated MAP load axis ~20 kPa (L0) -> ~100 kPa (top)."""
        return [round(20 + 80 * i / (n - 1)) for i in range(n)]

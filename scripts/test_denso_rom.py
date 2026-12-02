#!/usr/bin/env python3
"""Tests for denso_rom, driven by a hand-built synthetic ROM.

No real firmware is needed or committed: `synthetic_rom()` plants a framed
table, a bare table (with trailing padding to prove the trim), a one-entry
framed table that bounds the bare one, a couple of `FD B9` reference sites (one
of them twice, to exercise reference counting and index/interp aggregation), and
miniature fuel/ignition primary maps. Every assertion crosses the public
interface — the same seam the CLI adapters use.
"""
import os, sys

sys.path.insert(0, os.path.dirname(__file__))
from denso_rom import DensoRom, Table, PrimaryMap   # noqa: E402

FUEL_ADDR, FUEL_LOAD, FUEL_RPM = 0x23EC, 7, 19
IGN_ADDR, IGN_LOAD, IGN_RPM = 0x210E, 11, 19
PREAMBLE = 10


def _set_word(buf, off, val):
    buf[off] = (val >> 8) & 0xFF
    buf[off + 1] = val & 0xFF


def synthetic_rom() -> bytes:
    buf = bytearray(0x10000)

    # --- framed table @0x1810, N=3 : header 10 00 30 00 00 03 + 3 words -----
    buf[0x1810:0x1816] = bytes([0x10, 0x00, 0x30, 0x00, 0x00, 0x03])
    for k, v in enumerate((0x0100, 0x0200, 0x0300)):
        _set_word(buf, 0x1816 + 2 * k, v)

    # --- bare table @0x1820 : 2 real words then 0xFFFF padding to @0x1830 ---
    _set_word(buf, 0x1820, 0x000A)
    _set_word(buf, 0x1822, 0x0014)
    for off in range(0x1824, 0x1830, 2):
        _set_word(buf, off, 0xFFFF)

    # --- one-entry framed table @0x1830 : bounds the bare table above -------
    buf[0x1830:0x1836] = bytes([0x10, 0x00, 0x10, 0x00, 0x00, 0x01])
    _set_word(buf, 0x1836, 0x00FF)

    # --- miniature primary maps: value at grid slot k == k ------------------
    for name, addr, n_load, n_rpm in (
            ("fuel", FUEL_ADDR, FUEL_LOAD, FUEL_RPM),
            ("ign", IGN_ADDR, IGN_LOAD, IGN_RPM)):
        gs = addr + 2 * PREAMBLE
        for k in range(n_load * n_rpm):
            _set_word(buf, gs + 2 * k, k)

    # --- code sites in the code region (>= 0x3700) --------------------------
    # framed @0x1810: index var RPM before, interp DCB4 after, referenced twice
    buf[0x3710:0x3714] = bytes([0xFD, 0xBB, 0x08, 0xEE])   # FD BB 08EE (RPM)
    buf[0x3714:0x3718] = bytes([0xFD, 0xB9, 0x18, 0x10])   # FD B9 1810
    buf[0x3718:0x371C] = bytes([0x9D, 0xBB, 0xDC, 0xB4])   # 9D BB DCB4 (MAP2D)
    buf[0x3730:0x3734] = bytes([0xFD, 0xB9, 0x18, 0x10])   # second reference
    # bare @0x1820 and framed @0x1830: one plain reference each
    buf[0x3720:0x3724] = bytes([0xFD, 0xB9, 0x18, 0x20])
    buf[0x3728:0x372C] = bytes([0xFD, 0xB9, 0x18, 0x30])
    return bytes(buf)


# ---------------------------------------------------------------------------
def rom():
    return DensoRom(synthetic_rom())


def test_discovers_exactly_the_referenced_tables():
    addrs = [t.addr for t in rom().tables()]
    assert addrs == [0x1810, 0x1820, 0x1830]          # sorted, no spurious hits


def test_framed_table_decodes_header_and_values():
    t = rom().table(0x1810)
    assert t.storage == "framed"
    assert t.values == [0x0100, 0x0200, 0x0300]


def test_bare_table_trims_trailing_padding():
    t = rom().table(0x1820)
    assert t.storage == "bare"
    assert t.values == [0x000A, 0x0014]               # 0xFFFF padding trimmed


def test_reference_count_and_role_aggregation():
    t = rom().table(0x1810)
    assert t.code_refs == 2                            # referenced twice
    assert t.index_vars == [0x08EE]                    # deduped across sites
    assert t.interp == [0xDCB4]


def test_plain_reference_has_no_role_metadata():
    t = rom().table(0x1820)
    assert t.code_refs == 1
    assert t.index_vars == []
    assert t.interp == []


def test_q12_range():
    t = rom().table(0x1810)
    lo, hi = t.q12_range
    assert abs(lo - 0x0100 / 4096) < 1e-9
    assert abs(hi - 0x0300 / 4096) < 1e-9


def test_primary_map_orientation_and_scale():
    pm = rom().primary_map("ignition")
    assert isinstance(pm, PrimaryMap)
    assert (pm.n_load, pm.n_rpm) == (IGN_LOAD, IGN_RPM)
    assert pm.scale == 1 / 128.0
    # grid is [load][rpm]; slot value k was stored at load-major index r*n_load+c
    assert pm.grid[0][0] == 0
    assert pm.grid[0][1] == IGN_LOAD                   # (r=1,c=0) -> 1*n_load+0
    assert pm.grid[1][0] == 1                          # (r=0,c=1) -> 0*n_load+1


def test_fuel_map_is_unscaled():
    pm = rom().primary_map("fuel")
    assert pm.scale == 1.0
    assert pm.unit == "inj count"


def test_estimated_axes_are_stable():
    r = rom()
    assert r.estimated_rpm_axis(19)[0] == 0
    assert r.estimated_rpm_axis(19)[-1] == 6140
    assert r.estimated_load_kpa(7) == [20, 33, 47, 60, 73, 87, 100]


def test_unknown_primary_map_raises():
    import pytest
    with pytest.raises(KeyError):
        rom().primary_map("boost")

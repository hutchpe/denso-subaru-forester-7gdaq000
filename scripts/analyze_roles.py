#!/usr/bin/env python3
"""Classify every code-referenced table by the SENSOR/STATE variable that indexes it.

Each table is used via the idiom `FD B9 <table>` (+ one or more `FD BB <var>`
index loads) + a call to an interpolation routine. The index variable(s) reveal
which input drives the table, which is the basis for assigning a role.

The ROM scan (which index variables and interpolators are associated with each
table) lives in `denso_rom.DensoRom`; this script only maps those raw addresses
to the human-readable labels below.

Interpolators:  0xDCB4 = 2-D RPM x load map ; 0xDAD2 = 1-D curve ;
                0xDBC0/0xDB1C = table helpers ; 0x9CE0/0xDC2E = other map interps.
Known indices:  0x08EE = RPM ; 0x0966 = LOAD (smoothed; physical unit undecoded).

Usage:  python analyze_roles.py path/to/rom.bin [out.csv]
"""
import sys, csv

from denso_rom import DensoRom

KNOWN = {0x08EE: "RPM", 0x0966: "LOAD"}
INTERP = {0xDCB4: "MAP2D", 0xDAD2: "CURVE1D", 0xDBC0: "help_DBC0",
          0xDB1C: "help_DB1C", 0x9CE0: "MAPi_9CE0", 0xDC2E: "MAPi_DC2E",
          0x9993: "help_9993"}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    rom = DensoRom.from_path(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else "map_roles.csv"

    rows = []
    for t in rom.tables():
        idxlabel = ", ".join(KNOWN.get(x, f"{x:04X}") for x in t.index_vars) if t.index_vars else "-"
        ilabel = "/".join(INTERP.get(x, f"{x:04X}") for x in t.interp) if t.interp else "-"
        rows.append((f"0x{t.addr:04X}", ilabel, idxlabel))

    with open(out, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["addr", "interp", "index_vars"])
        wr.writerows(rows)
    print(f"{len(rows)} tables classified -> {out}")


if __name__ == "__main__":
    main()

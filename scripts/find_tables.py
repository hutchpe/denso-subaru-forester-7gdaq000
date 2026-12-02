#!/usr/bin/env python3
"""Find every calibration table the firmware references.

The firmware addresses tables with the idiom `FD B9 <table_base>`. Scanning the
code region for `FD B9` targets inside the calibration block (0x1800-0x36FF)
yields the authoritative list of tables actually used. The scan, the framed-vs-
bare decode, and the value trimming all live in `denso_rom.DensoRom`; this
script just formats the catalog CSV.

Usage:
    python find_tables.py path/to/rom.bin [out.csv]
"""
import sys, csv

from denso_rom import DensoRom


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    rom = DensoRom.from_path(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else "table_catalog.csv"

    rows = []
    for t in rom.tables():
        vals = t.values
        mn, mx = (min(vals), max(vals)) if vals else (0, 0)
        rows.append((f"0x{t.addr:04X}", t.storage, t.code_refs, len(vals),
                     mn, mx, f"{mn/4096:.3f}", f"{mx/4096:.3f}"))

    with open(out, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["addr", "storage", "code_refs", "n_words",
                     "min", "max", "min_Q12", "max_Q12"])
        wr.writerows(rows)
    print(f"{len(rows)} code-referenced tables -> {out}")


if __name__ == "__main__":
    main()

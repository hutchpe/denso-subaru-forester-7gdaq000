#!/usr/bin/env python3
"""Extract the fuel and ignition maps to CSV, ignition converted to degrees.

Both maps are stored big-endian, load-major (load=columns, rpm=rows), after a
10-word preamble. Output is oriented RPM across the top, load down the side with
low load at the bottom.

  Fuel     @ 0x23EC : 7 load x 19 rpm, raw injection counts
  Ignition @ 0x210E : 11 load x 19 rpm, degrees BTDC = raw / 128

The map geometry, the degrees scale, and the axis estimators all live in
`denso_rom.DensoRom`; this script applies the scale and writes the CSVs.

The RPM axis is a UNIFORM ESTIMATE (~0-6150 rpm). The load axis is MAP, and the
emitted `kPa_est` column is an ESTIMATE: a near-uniform span from ~20 kPa (L0,
overrun) to ~100 kPa (top row, WOT ~atmospheric), anchored by the service-manual
idle MAP (24-41 kPa, which lands at fuel L1 ~33 kPa). Exact breakpoints are not
stored in the ROM. Cell values are exact; the axis labels are estimates.

Usage:
    python extract_maps.py path/to/rom.bin [out_dir]
"""
import sys, os, csv

from denso_rom import DensoRom


def save(path, g, rpm, kpa, fmt):
    # write high load first so the file top matches a low-load-at-bottom image
    with open(path, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["load", "kPa_est"] + [str(r) for r in rpm])
        for li in reversed(range(len(g))):
            wr.writerow([f"L{li}", kpa[li]] + [fmt(v) for v in g[li]])
    print("wrote", path)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    rom = DensoRom.from_path(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else "."
    os.makedirs(out, exist_ok=True)

    fuel = rom.primary_map("fuel")
    rpm = rom.estimated_rpm_axis(fuel.n_rpm)
    save(os.path.join(out, "fuel_table.csv"), fuel.grid, rpm,
         rom.estimated_load_kpa(fuel.n_load), lambda v: str(v))

    ign = rom.primary_map("ignition")
    ign_deg = [[v * ign.scale for v in row] for row in ign.grid]
    save(os.path.join(out, "ignition_degrees.csv"), ign_deg, rpm,
         rom.estimated_load_kpa(ign.n_load), lambda v: f"{v:.1f}")


if __name__ == "__main__":
    main()

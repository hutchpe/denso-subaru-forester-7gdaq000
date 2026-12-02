#!/usr/bin/env python3
"""Render the fuel and ignition maps as clean, annotated heatmaps (PNG).

Oriented RPM across the bottom (uniform estimate) and load up the side (low load
at the bottom). Cell values are exact; axis labels are estimates. Needs matplotlib.

The map geometry and axis estimators come from `denso_rom.DensoRom`; this script
only draws.

Usage:
    python render_heatmaps.py path/to/rom.bin [out_dir]
"""
import sys, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from denso_rom import DensoRom


def heat(ax, G, rpm, kpa, cmap, vfmt, cbar_label, fs=8):
    # G is [load][rpm] low-first; show with low load at bottom -> origin lower
    n_load, n_rpm = G.shape
    im = ax.imshow(G, aspect="auto", origin="lower", cmap=cmap)
    ax.set_xticks(range(n_rpm)); ax.set_xticklabels(rpm, rotation=90, fontsize=7)
    ax.set_yticks(range(n_load)); ax.set_yticklabels([f"L{i} · ~{kpa[i]}" for i in range(n_load)], fontsize=7)
    ax.set_xlabel("RPM (uniform estimate)", fontsize=9)
    ax.set_ylabel("Load — est. MAP (kPa)", fontsize=9)
    vmin, vmax = G.min(), G.max()
    for i in range(n_load):
        for j in range(n_rpm):
            v = G[i, j]; t = (v - vmin) / (vmax - vmin + 1e-9)
            ax.text(j, i, vfmt(v), ha="center", va="center", fontsize=fs,
                    color="white" if t < 0.55 else "black")
    cb = ax.figure.colorbar(im, ax=ax, fraction=0.025, pad=0.012)
    cb.set_label(cbar_label, fontsize=8); cb.ax.tick_params(labelsize=7)
    return im

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    rom = DensoRom.from_path(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else "."
    os.makedirs(out, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "figure.facecolor": "white",
                         "axes.facecolor": "white", "savefig.facecolor": "white"})
    fm = rom.primary_map("fuel")
    im_ = rom.primary_map("ignition")
    rpmF = rom.estimated_rpm_axis(fm.n_rpm)
    fuel = np.array(fm.grid, float)
    ign = np.array(im_.grid, float) * im_.scale
    kpaF = rom.estimated_load_kpa(fm.n_load)
    kpaI = rom.estimated_load_kpa(im_.n_load)

    # fuel
    fig, ax = plt.subplots(figsize=(11, 3.6))
    heat(ax, fuel, rpmF, kpaF, "magma", lambda v: f"{v:.0f}", "injection count")
    ax.set_title("Factory FUEL / injection map — 0x23EC  (raw injection-quantity counts, speed-density rpm×MAP)",
                 fontsize=10, fontweight="bold")
    fig.savefig(os.path.join(out, "fuel_table.png"), dpi=130, bbox_inches="tight"); plt.close(fig)

    # ignition
    fig, ax = plt.subplots(figsize=(11, 4.4))
    heat(ax, ign, rpmF, kpaI, "inferno", lambda v: f"{v:.0f}", "°BTDC")
    ax.set_title("Factory IGNITION advance map — 0x210E  (°BTDC = raw ÷ 128)",
                 fontsize=10, fontweight="bold")
    fig.savefig(os.path.join(out, "ignition_degrees.png"), dpi=130, bbox_inches="tight"); plt.close(fig)

    # combined (stacked) for README
    fig, axs = plt.subplots(2, 1, figsize=(11, 9.2), constrained_layout=True)
    heat(axs[0], ign, rpmF, kpaI, "inferno", lambda v: f"{v:.0f}", "°BTDC")
    axs[0].set_title("IGNITION advance — 0x210E  (°BTDC = raw ÷ 128)", fontsize=10, fontweight="bold", pad=8)
    axs[0].set_xlabel("")                    # shared axis; label only the bottom plot
    axs[0].set_xticklabels([])
    heat(axs[1], fuel, rpmF, kpaF, "magma", lambda v: f"{v:.0f}", "inj count")
    axs[1].set_title("FUEL / injection — 0x23EC  (raw counts)", fontsize=10, fontweight="bold", pad=8)
    fig.suptitle("Subaru Forester EJ202 — factory base maps (rpm × load, load = MAP/kPa)",
                 fontsize=12, fontweight="bold")
    fig.savefig(os.path.join(out, "fuel_vs_ignition.png"), dpi=130); plt.close(fig)
    print("wrote fuel_table.png, ignition_degrees.png, fuel_vs_ignition.png ->", out)

if __name__ == "__main__":
    main()

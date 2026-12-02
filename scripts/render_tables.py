#!/usr/bin/env python3
"""Render a clean heatmap image for every *identified* table (confirmed or
inferred purpose), grouped by subsystem. 2-D tables render as heatmaps; 1-D
curves render as annotated heatmap strips. Unclassified aux/constant tables are
skipped (listed only).

Reads the ROM plus data/table_roles.csv. Writes images/tables/<addr>.png and
prints a grouped manifest (used to build docs/maps.md).

ROM decoding (table discovery, framed/bare values, primary-map grids, axis
estimates) comes from `denso_rom.DensoRom`. The subsystem classification below
is an adapter-local presentation concern.

Usage:
    python render_tables.py path/to/rom.bin data/table_roles.csv out_img_dir
"""
import sys, os, csv, re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from denso_rom import DensoRom

# presentation-only: colormap per primary map (geometry/scale come from the module)
PRIMARY_CMAP = {0x23EC: "magma", 0x210E: "inferno"}

def classify(addr, drv, guess):
    g=guess.lower(); drv_l=drv.lower()
    if addr in (0x23EC,0x210E): return ("1 · Primary maps", {0x23EC:"Fuel / injection map",0x210E:"Ignition advance map"}[addr], "rpm","load")
    if addr==0x1E10: return ("1 · Primary maps","Secondary load×rpm map (combined w/ 0x1DF4)","rpm","load")
    if addr==0x26BC: return ("1 · Primary maps","Rev-limit / RPM-threshold map","rpm","load")
    if addr==0x18D2: return ("1 · Primary maps","Small RPM map → 0x09D4/6 (dwell/idle?)","rpm",None)
    if addr==0x18AE: return ("1 · Primary maps","RPM-indexed curve","rpm",None)
    if addr==0x186A: return ("1 · Primary maps","Rev-limit constant block","index",None)
    if "ignition correction" in g or (drv=="ignition-correction state (warmup/knock timer)"):
        return ("2 · Ignition corrections","Ignition correction curve","index",None)
    if "coolant temp" in drv_l:
        lab="Coolant-temp correction" + (" (disabled ×1.0)" if "disabled" in g else "")
        return ("3 · Coolant-temp (ECT) warmup family", lab, "ECT (cold→hot)", None)
    if "throttle" in drv_l:
        return ("4 · Throttle / acceleration (TPS) family","Throttle/accel correction","TPS/throttle",None)
    if "0x00AA" in drv or "iat" in drv_l:
        return ("5 · Intake-air-temp (IAT) family","Intake-air-temp correction","IAT",None)
    if "engine load" in drv_l:
        return ("6 · Load / MAP corrections","Load(MAP)-indexed correction","MAP/load",None)
    if "subsystem" in drv_l:
        return ("7 · Unidentified subsystem (speed/gear/EGR?)","Aux subsystem table (low confidence)","index",None)
    return (None,None,None,None)  # skip: aux state var / constants / no-index

def render_2d(G, title, sub, xlab, ylab, path, cmapn="viridis", ylabels=None):
    n_r,n_c=G.shape
    fig,ax=plt.subplots(figsize=(max(5,0.55*n_c+2), max(2.6,0.5*n_r+1.3)))
    im=ax.imshow(G,aspect="auto",origin="lower",cmap=cmapn)
    vmin,vmax=G.min(),G.max()
    annot = n_r*n_c<=360
    if annot:
        for i in range(n_r):
            for j in range(n_c):
                t=(G[i,j]-vmin)/(vmax-vmin+1e-9)
                ax.text(j,i,f"{G[i,j]:.0f}",ha="center",va="center",fontsize=6,
                        color="white" if t<0.55 else "black")
    ax.set_xlabel(xlab,fontsize=8); ax.set_ylabel(ylab or "",fontsize=8)
    if ylabels: ax.set_yticks(range(n_r)); ax.set_yticklabels(ylabels,fontsize=6)
    ax.tick_params(labelsize=6)
    ax.set_title(sub,fontsize=7,color="#555",pad=4)
    fig.suptitle(title,fontsize=10,fontweight="bold",y=0.995)
    cb=fig.colorbar(im,ax=ax,fraction=0.03,pad=0.02); cb.ax.tick_params(labelsize=6)
    fig.savefig(path,dpi=130,bbox_inches="tight",facecolor="white"); plt.close(fig)

def render_1d(vals, title, sub, xlab, path):
    arr=np.array(vals,float).reshape(1,-1); n=arr.shape[1]
    fig,ax=plt.subplots(figsize=(max(4,0.42*n+1.5),1.9))
    im=ax.imshow(arr,aspect="auto",cmap="viridis")
    vmin,vmax=arr.min(),arr.max()
    if n<=24:
        for j in range(n):
            t=(arr[0,j]-vmin)/(vmax-vmin+1e-9)
            ax.text(j,0,f"{arr[0,j]:.0f}",ha="center",va="center",fontsize=6,
                    color="white" if t<0.55 else "black")
    ax.set_yticks([]); ax.set_xlabel(f"{xlab} index",fontsize=8); ax.tick_params(labelsize=6)
    ax.set_title(sub,fontsize=7,color="#555",pad=4)
    fig.suptitle(title,fontsize=10,fontweight="bold",y=1.06)
    cb=fig.colorbar(im,ax=ax,fraction=0.02,pad=0.02); cb.ax.tick_params(labelsize=6)
    fig.savefig(path,dpi=130,bbox_inches="tight",facecolor="white"); plt.close(fig)

def load_kpa(rom, n): return rom.estimated_load_kpa(n)

def main():
    rom_path,rolescsv,outdir=sys.argv[1],sys.argv[2],sys.argv[3]
    rom=DensoRom.from_path(rom_path); os.makedirs(outdir,exist_ok=True)
    vals_by_addr={t.addr:t.values for t in rom.tables()}
    plt.rcParams.update({"font.family":"DejaVu Sans"})
    manifest={}; skipped=[]
    rows=list(csv.DictReader(open(rolescsv)))
    for r in rows:
        addr=int(r["addr"],16); dims=r["dims"]; drv=r["driving_input"]; guess=r["prior_guess"]; conf=r["confidence"]
        group,label,xlab,ylab=classify(addr,drv,guess)
        if group is None:
            skipped.append((r["addr"],guess)); continue
        fn=f"{r['addr'].lower()}.png"; path=os.path.join(outdir,fn)
        # dims like "11x19"
        m=re.match(r"(\d+)x(\d+)",dims); A=int(m.group(1)); B=int(m.group(2))
        title=f"{r['addr']} — {label}"
        sub=f"{dims} · driver: {drv} · {conf}"
        if addr in PRIMARY_CMAP:
            pm = rom.primary_map("fuel" if addr==0x23EC else "ignition")
            G=np.array(pm.grid,float)*pm.scale
            ylabs=[f"L{i} · ~{k}" for i,k in enumerate(load_kpa(rom, pm.n_load))]
            render_2d(G,title,sub,"RPM (uniform est.)","Load — est. MAP (kPa)",path,
                      PRIMARY_CMAP[addr], ylabels=ylabs)
        elif B==1 or A==1:   # 1-D curve
            vals=vals_by_addr[addr]
            render_1d(vals,title,sub,xlab,path)
        else:                # other 2-D map: reshape raw values (layout approximate)
            vals=vals_by_addr[addr]; need=A*B
            if len(vals)>=need:
                G=np.array(vals[:need],float).reshape(A,B)
            else:
                render_1d(vals,title,sub+" (short)",xlab,path); manifest.setdefault(group,[]).append((r["addr"],label,fn,dims,conf)); continue
            render_2d(G,title,sub+" · layout approx.","col index","row index",path)
        manifest.setdefault(group,[]).append((r["addr"],label,fn,dims,conf))
    # emit manifest
    import json
    json.dump({"groups":manifest,"skipped":skipped}, open(os.path.join(outdir,"_manifest.json"),"w"), indent=0)
    for g in sorted(manifest):
        print(f"\n{g}  ({len(manifest[g])})")
        for a,l,fn,dims,conf in manifest[g]: print(f"   {a} {dims:7} {conf:12} {l}")
    print(f"\nSKIPPED (purpose not identified): {len(skipped)} -> {[a for a,_ in skipped]}")

if __name__=="__main__":
    main()

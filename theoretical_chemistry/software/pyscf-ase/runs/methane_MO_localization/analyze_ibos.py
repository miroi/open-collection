"""
Comprehensive analysis and visualization of IAO-Pipek-Mezey localized
orbitals for CH4 (RHF/cc-pVDZ), reading the cube files produced by
PySCF's cubegen.orbital: ibo_0.cube ... ibo_4.cube.

For each cube it reports / plots:
  - cube header: origin, voxel steps, grid size, atom list
  - global min / max and their Cartesian positions
  - lobe assignment: which H each positive lobe points at (angle check)
  - an ASCII slice through the plane that contains C, the assigned H,
    and the positive-lobe maximum (so the bond axis lies in the plane)
  - a Matplotlib figure saved as ibo_<i>_slice.png
  - a final summary table: orbital, bonded atom, angle, C/H character,
    lobe extrema, integrated positive/negative density

Usage:
    python analyze_ibos.py            # all ibo_0..4
    python analyze_ibos.py 1 3        # only ibo_1 and ibo_3
"""

import sys
import numpy as np
from ase.io.cube import read_cube_data
import matplotlib
matplotlib.use('Agg')          # headless; change to 'TkAgg' if you have a display
import matplotlib.pyplot as plt

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
CUBE_FMT = 'ibo_{i}.cube'
ATOM_ORDER = ['C', 'H1', 'H2', 'H3', 'H4']   # matches the molecule build
# Tolerance for "lobe points at this atom" (degrees)
ANGLE_TOL = 25.0
# Isosurface level for integrated densities and ASCII plot
ISO_FRACTION = 0.10          # 10% of the global |max|
ASCII_COLS = 60
ASCII_ROWS = 24


# ----------------------------------------------------------------------
# Cube header parser (also returns the raw data array)
# ----------------------------------------------------------------------
def read_cube_full(path):
    """Return (data, atoms, origin, steps, npts)."""
    data, atoms = read_cube_data(path)
    with open(path) as f:
        f.readline(); f.readline()            # 2 comment lines
        line = f.readline().split()
        natm = int(line[0])
        origin = np.array([float(x) for x in line[1:4]])
        npts, steps = [], []
        for _ in range(3):
            l = f.readline().split()
            npts.append(int(l[0]))
            steps.append([float(x) for x in l[1:4]])
        # skip atom lines (already parsed by ASE)
    return data, atoms, origin, np.array(steps), np.array(npts)


def grid_to_cart(idx, origin, steps):
    """Convert a 3-index grid position to Cartesian (Å)."""
    return origin + np.asarray(idx) @ steps


# ----------------------------------------------------------------------
# Core analysis for one orbital
# ----------------------------------------------------------------------
def analyze_one(i):
    path = CUBE_FMT.format(i=i)
    print("=" * 70)
    print(f"Analyzing {path}")
    print("=" * 70)

    data, atoms, origin, steps, npts = read_cube_full(path)

    print(f"  grid size     : {tuple(npts)}")
    print(f"  origin (Å)    : {np.round(origin, 4)}")
    print(f"  voxel steps   : {np.round(steps, 4)}")
    print(f"  atoms         : " +
          ", ".join(f"{a.symbol}{k}({np.round(a.position,3)})"
                    for k, a in enumerate(atoms)))

    vmin, vmax = float(data.min()), float(data.max())
    print(f"  data min/max  : {vmin:+.5f} / {vmax:+.5f}")
    if vmax <= 0 or vmin >= 0:
        print("  WARNING: cube has only one sign; check the orbital.")

    # Extrema positions
    pos_idx = np.array(np.unravel_index(np.argmax(data), data.shape))
    neg_idx = np.array(np.unravel_index(np.argmin(data), data.shape))
    pos_xyz = grid_to_cart(pos_idx, origin, steps)
    neg_xyz = grid_to_cart(neg_idx, origin, steps)
    print(f"  + lobe max at : {np.round(pos_xyz, 4)}  (grid {pos_idx})")
    print(f"  - lobe max at : {np.round(neg_xyz, 4)}  (grid {neg_idx})")

    # ---- Identify which atom the positive lobe points at ----
    C_pos = atoms[0].position
    v = pos_xyz - C_pos
    v_norm = np.linalg.norm(v)
    v_hat = v / v_norm
    angles = []
    for k in range(1, len(atoms)):
        u = atoms[k].position - C_pos
        u_hat = u / np.linalg.norm(u)
        ang = np.degrees(np.arccos(np.clip(v_hat @ u_hat, -1, 1)))
        angles.append((k, ang))
    angles.sort(key=lambda x: x[1])
    bonded_k, bonded_ang = angles[0]
    bonded_name = ATOM_ORDER[bonded_k]

    # Core orbital: positive lobe should point roughly *away* from all H
    if bonded_ang > 90.0:
        print(f"  -> lobe points AWAY from all H (min angle {bonded_ang:.1f} deg)")
        print(f"     likely the C 1s core orbital")
        bonded_k, bonded_name = 0, 'C (core)'
    else:
        print(f"  -> lobe points at {bonded_name} "
              f"(angle {bonded_ang:.1f} deg, |v| = {v_norm:.3f} Å)")

    # ---- Integrated +/- density within ISO_FRACTION of extrema ----
    thr_pos = ISO_FRACTION * vmax
    thr_neg = ISO_FRACTION * vmin
    vol = abs(np.linalg.det(steps))
    int_pos = float((data[data > thr_pos] * vol).sum())
    int_neg = float((data[data < thr_neg] * vol).sum())
    print(f"  integrated +  : {int_pos:+.5f} e·Å^3   (iso > {thr_pos:+.4f})")
    print(f"  integrated -  : {int_neg:+.5f} e·Å^3   (iso < {thr_neg:+.4f})")

    # ---- ASCII slice through the plane C-H_bonded-extremum ----
    # Build the slice plane with normal = (C->lobe) x (C->H) if bonded
    # atom is an H; otherwise use the plane normal to the lobe vector.
    if bonded_k > 0:
        u = atoms[bonded_k].position - C_pos
        n = np.cross(v, u)
    else:
        # core: pick any vector perpendicular to v
        tmp = np.array([1.0, 0.0, 0.0])
        if abs(v_hat @ tmp) > 0.9:
            tmp = np.array([0.0, 1.0, 0.0])
        n = np.cross(v, tmp)
    n_norm = np.linalg.norm(n)
    if n_norm < 1e-8:
        n = np.array([0.0, 0.0, 1.0])
    else:
        n = n / n_norm

    # Sample a 2D grid in the plane through C (origin at C, centered on
    # the lobe direction), and interpolate the cube data trilinearly.
    from scipy.interpolate import RegularGridInterpolator

    # cube axes
    ax = origin[0] + np.arange(npts[0]) * steps[0, 0]
    ay = origin[1] + np.arange(npts[1]) * steps[1, 1]
    az = origin[2] + np.arange(npts[2]) * steps[2, 2]
    interp = RegularGridInterpolator(
        (ax, ay, az), data, bounds_error=False, fill_value=0.0)

    # plane basis: e1 along v_hat, e2 = n x e1
    e1 = v_hat
    e2 = np.cross(n, e1)
    e2 /= np.linalg.norm(e2)

    # extent: enough to cover the molecule
    span = 2.5 * max(np.linalg.norm(atoms[k].position) for k in range(len(atoms)))
    s = np.linspace(-span, span, 200)
    S1, S2 = np.meshgrid(s, s)
    pts = (C_pos[None, None, :]
           + S1[..., None] * e1[None, None, :]
           + S2[..., None] * e2[None, None, :])
    slice_vals = interp(pts.reshape(-1, 3)).reshape(S1.shape)

    # ---- Matplotlib figure ----
    fig, axp = plt.subplots(figsize=(7, 6))
    vmax_abs = max(abs(vmax), abs(vmin), 1e-12)
    levels = np.linspace(-vmax_abs, vmax_abs, 41)
    cs = axp.contourf(S1, S2, slice_vals, levels=levels, cmap='RdBu_r')
    axp.contour(S1, S2, slice_vals,
                levels=[thr_pos, thr_neg], colors='k', linewidths=0.6)
    # project atoms into the plane
    for k, a in enumerate(atoms):
        p = a.position - C_pos
        x = p @ e1
        y = p @ e2
        axp.plot(x, y, 'ko', ms=8)
        axp.text(x + 0.05, y + 0.05,
                 f"{ATOM_ORDER[k]}" if k < len(ATOM_ORDER) else a.symbol,
                 fontsize=9)
    axp.axhline(0, color='gray', lw=0.4)
    axp.axvline(0, color='gray', lw=0.4)
    axp.set_xlabel(f"along {bonded_name} direction (Å)")
    axp.set_ylabel("perpendicular in-plane (Å)")
    axp.set_title(f"{path}: plane through C and {bonded_name}")
    axp.set_aspect('equal')
    fig.colorbar(cs, ax=axp, label='ψ (a.u.)')
    out_png = f"ibo_{i}_slice.png"
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"  wrote         : {out_png}")

    # ---- ASCII version of the same slice ----
    print(f"\n  ASCII slice (plane C–{bonded_name}):")
    print(f"  symbols: # >+{ISO_FRACTION:.0%}max  * >0  .  o <0  @ <-{ISO_FRACTION:.0%}max")
    ys = np.linspace(0, slice_vals.shape[0] - 1, ASCII_ROWS).astype(int)
    xs = np.linspace(0, slice_vals.shape[1] - 1, ASCII_COLS).astype(int)
    coarse = slice_vals[np.ix_(ys, xs)]
    t_p = ISO_FRACTION * coarse.max() if coarse.max() > 0 else 0.0
    t_n = ISO_FRACTION * coarse.min() if coarse.min() < 0 else 0.0
    for row in coarse:
        line = ''.join(
            '#' if v > t_p and v > 0 else
            '*' if v > 0 else
            '.' if abs(v) < 1e-6 else
            'o' if v > t_n else
            '@'
            for v in row)
        print("  " + line)

    return dict(
        index=i,
        bonded=bonded_name,
        angle=bonded_ang,
        vmin=vmin,
        vmax=vmax,
        int_pos=int_pos,
        int_neg=int_neg,
        png=out_png,
    )


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main(argv):
    if len(argv) > 1:
        indices = [int(x) for x in argv[1:]]
    else:
        indices = list(range(5))

    results = []
    for i in indices:
        try:
            results.append(analyze_one(i))
        except FileNotFoundError:
            print(f"  !! {CUBE_FMT.format(i=i)} not found, skipping")

    # ---- Summary table ----
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    hdr = (f"{'orb':>4} {'bonded':>10} {'angle':>8} "
           f"{'vmax':>9} {'vmin':>9} {'∫+':>10} {'∫-':>10}")
    print(hdr)
    print("-" * len(hdr))
    for r in results:
        print(f"{r['index']:>4} {r['bonded']:>10} "
              f"{r['angle']:>7.1f}° "
              f"{r['vmax']:>9.4f} {r['vmin']:>9.4f} "
              f"{r['int_pos']:>10.4f} {r['int_neg']:>10.4f}")

    # ---- Quick equivalence check over the four valence orbitals ----
    val = [r for r in results if r['bonded'].startswith('H')]
    if len(val) == 4:
        vmaxs = np.array([r['vmax'] for r in val])
        print(f"\nValence vmax: mean={vmaxs.mean():.5f}, "
              f"std={vmaxs.std():.6f}, "
              f"max-min={vmaxs.max()-vmaxs.min():.6f}")
        if vmaxs.std() < 1e-3:
            print("=> Four valence orbitals are equivalent.")
        else:
            print("=> Valence orbitals are NOT equivalent.")

    print("\nDone.")


if __name__ == '__main__':
    main(sys.argv)

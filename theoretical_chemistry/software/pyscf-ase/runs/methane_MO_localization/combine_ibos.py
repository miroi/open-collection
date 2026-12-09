"""
Combine all localized orbitals (ibo_0 ... ibo_4) into a single PNG.

Produces:
  ibo_all_together.png

Layout: one row per orbital, three columns:
  col 1 : 2D slice through the bond plane (filled contour)
  col 2 : three orthogonal slices (x-y, x-z, y-z through + lobe max)
  col 3 : side view along the bond axis (looking down C->H)

Fix vs. the previous version:
  - The plane normal in analyze() is now guarded.  When the cross
    product v x u is (near-)zero -- which happens for the core orbital
    (v ~ 0 because the lobe maximum sits on C) and can happen for a
    valence orbital if the grid makes v and u nearly collinear -- the
    code falls back to a normal perpendicular to v.  This removes the
    "invalid value encountered in divide" RuntimeWarning and gives
    every orbital a well-defined bond-plane slice.

Reads ibo_0.cube ... ibo_4.cube from the current directory.

Usage:
    python combine_ibos.py            # all ibo_0..4
    python combine_ibos.py 1 2 3 4    # valence only
"""

import sys
import numpy as np
from ase.io.cube import read_cube_data
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from scipy.interpolate import RegularGridInterpolator

# ----------------------------------------------------------------------
CUBE_FMT = 'ibo_{i}.cube'
ATOM_ORDER = ['C', 'H1', 'H2', 'H3', 'H4']
ISO_FRACTION = 0.10
CORE_DIST_TOL = 0.25
CORE_RATIO_TOL = 5.0
CENTROID_FRACTION = 0.05


# ----------------------------------------------------------------------
def read_cube_full(path):
    data, atoms = read_cube_data(path)
    with open(path) as f:
        f.readline(); f.readline()
        line = f.readline().split()
        origin = np.array([float(x) for x in line[1:4]])
        npts, steps = [], []
        for _ in range(3):
            l = f.readline().split()
            npts.append(int(l[0]))
            steps.append([float(x) for x in l[1:4]])
    return data, atoms, origin, np.array(steps), np.array(npts)


def grid_to_cart(idx, origin, steps):
    return origin + np.asarray(idx) @ steps


def make_interp(data, origin, steps, npts):
    ax = origin[0] + np.arange(npts[0]) * steps[0, 0]
    ay = origin[1] + np.arange(npts[1]) * steps[1, 1]
    az = origin[2] + np.arange(npts[2]) * steps[2, 2]
    return RegularGridInterpolator((ax, ay, az), data,
                                   bounds_error=False, fill_value=0.0)


def positive_lobe_centroid(data, origin, steps):
    vmax = float(data.max())
    mask = data > max(CENTROID_FRACTION * vmax, 0.0)
    if not np.any(mask):
        return None, 0.0
    ix, iy, iz = np.nonzero(mask)
    xs = origin[0] + ix * steps[0, 0]
    ys = origin[1] + iy * steps[1, 1]
    zs = origin[2] + iz * steps[2, 2]
    w = data[mask].astype(float)
    c = np.array([(xs * w).sum() / w.sum(),
                  (ys * w).sum() / w.sum(),
                  (zs * w).sum() / w.sum()])
    return c, float(w.sum())


def fallback_normal(v_hat):
    """Return a unit vector perpendicular to v_hat."""
    tmp = np.array([1.0, 0.0, 0.0])
    if abs(v_hat @ tmp) > 0.9:
        tmp = np.array([0.0, 1.0, 0.0])
    n = np.cross(v_hat, tmp)
    n_norm = np.linalg.norm(n)
    if n_norm < 1e-12:
        return np.array([0.0, 0.0, 1.0])
    return n / n_norm


def analyze(i):
    path = CUBE_FMT.format(i=i)
    data, atoms, origin, steps, npts = read_cube_full(path)
    vmin, vmax = float(data.min()), float(data.max())
    pos_idx = np.array(np.unravel_index(np.argmax(data), data.shape))
    pos_xyz = grid_to_cart(pos_idx, origin, steps)
    C_pos = atoms[0].position
    dist = np.linalg.norm(pos_xyz - C_pos)
    is_core = (dist < CORE_DIST_TOL) and (vmax > CORE_RATIO_TOL * abs(vmin))

    if is_core:
        bonded_k, bonded, ang = 0, 'C (core)', float('nan')
        # For the core orbital any plane through C is fine; use xy plane.
        v_hat = np.array([1.0, 0.0, 0.0])
        n = fallback_normal(v_hat)
    else:
        v = pos_xyz - C_pos
        v_norm = np.linalg.norm(v)
        v_hat = v / v_norm if v_norm > 1e-12 else np.array([1.0, 0.0, 0.0])
        angles = []
        for k in range(1, len(atoms)):
            u = atoms[k].position - C_pos
            u_hat = u / np.linalg.norm(u)
            angles.append((k, np.degrees(
                np.arccos(np.clip(v_hat @ u_hat, -1, 1)))))
        angles.sort(key=lambda x: x[1])
        bonded_k, ang = angles[0]
        bonded = ATOM_ORDER[bonded_k]

        # Plane normal = (lobe direction) x (C->H bond direction).
        # Guard against a near-zero cross product.
        u = atoms[bonded_k].position - C_pos
        n = np.cross(v, u)
        n_norm = np.linalg.norm(n)
        if n_norm < 1e-8:
            n = fallback_normal(v_hat)
        else:
            n = n / n_norm

    centroid, _ = positive_lobe_centroid(data, origin, steps)
    return dict(index=i, path=path, data=data, atoms=atoms,
                origin=origin, steps=steps, npts=npts,
                vmin=vmin, vmax=vmax, pos_xyz=pos_xyz,
                C_pos=C_pos, bonded=bonded, bonded_k=bonded_k,
                angle=ang, is_core=is_core,
                v_hat=v_hat, plane_normal=n, centroid=centroid)


def sample_slice(r, e1, e2, npix=200):
    interp = make_interp(r['data'], r['origin'], r['steps'], r['npts'])
    C = r['C_pos']
    span = 2.5 * max(np.linalg.norm(a.position) for a in r['atoms'])
    s = np.linspace(-span, span, npix)
    S1, S2 = np.meshgrid(s, s)
    pts = (C[None, None, :]
           + S1[..., None] * e1[None, None, :]
           + S2[..., None] * e2[None, None, :])
    return S1, S2, interp(pts.reshape(-1, 3)).reshape(S1.shape)


# ----------------------------------------------------------------------
def draw_bond_plane(axp, r):
    e1 = r['v_hat']
    e2 = np.cross(r['plane_normal'], e1)
    e2_norm = np.linalg.norm(e2)
    if e2_norm < 1e-8:
        e2 = fallback_normal(e1)
    else:
        e2 = e2 / e2_norm
    S1, S2, vals = sample_slice(r, e1, e2)
    vabs = max(abs(r['vmax']), abs(r['vmin']), 1e-12)
    cs = axp.contourf(S1, S2, vals,
                      levels=np.linspace(-vabs, vabs, 41), cmap='RdBu_r')
    try:
        axp.contour(S1, S2, vals,
                    levels=sorted([ISO_FRACTION * r['vmax'],
                                   ISO_FRACTION * r['vmin']]),
                    colors='k', linewidths=0.5)
    except ValueError:
        pass
    for j, a in enumerate(r['atoms']):
        p = a.position - r['C_pos']
        x, y = float(p @ e1), float(p @ e2)
        axp.plot(x, y, 'ko', ms=5)
        axp.text(x + 0.04, y + 0.04,
                 ATOM_ORDER[j] if j < len(ATOM_ORDER) else a.symbol,
                 fontsize=7)
    if r['centroid'] is not None:
        pc = r['centroid'] - r['C_pos']
        axp.plot(float(pc @ e1), float(pc @ e2), 'g*', ms=10)
    axp.set_aspect('equal')
    axp.set_xlim(-2.5, 2.5); axp.set_ylim(-2.5, 2.5)
    axp.axhline(0, color='gray', lw=0.3); axp.axvline(0, color='gray', lw=0.3)
    axp.tick_params(labelsize=6)


def draw_three_slices(axp, r):
    data = r['data']
    nx, ny, nz = data.shape
    ix, iy, iz = np.unravel_index(np.argmax(data), data.shape)
    vabs = max(abs(r['vmax']), abs(r['vmin']), 1e-12)
    lv = np.linspace(-vabs, vabs, 31)
    axp.contourf(data[:, :, iz].T, levels=lv, cmap='RdBu_r', alpha=0.55,
                 extent=[0, nx, 0, ny])
    axp.contourf(data[:, iy, :].T, levels=lv, cmap='RdBu_r', alpha=0.55,
                 extent=[0, nx, ny, ny + nz])
    axp.contourf(data[ix, :, :].T, levels=lv, cmap='RdBu_r', alpha=0.55,
                 extent=[nx, nx + nz, 0, ny])
    axp.plot(ix, iy, 'g*', ms=10)
    axp.set_aspect('equal')
    axp.set_xlim(0, nx + nz); axp.set_ylim(0, ny + nz)
    axp.set_xticks([]); axp.set_yticks([])


def draw_axial_view(axp, r):
    """View down the bond axis (looking from C toward H)."""
    e1 = r['v_hat']
    tmp = np.array([1.0, 0.0, 0.0])
    if abs(e1 @ tmp) > 0.9:
        tmp = np.array([0.0, 1.0, 0.0])
    e2 = np.cross(e1, tmp)
    e2_norm = np.linalg.norm(e2)
    if e2_norm < 1e-12:
        e2 = np.array([0.0, 1.0, 0.0])
    else:
        e2 = e2 / e2_norm
    e3 = np.cross(e1, e2)
    e3_norm = np.linalg.norm(e3)
    if e3_norm < 1e-12:
        e3 = np.array([0.0, 0.0, 1.0])
    else:
        e3 = e3 / e3_norm

    S1, S2, vals = sample_slice(r, e2, e3, npix=200)
    vabs = max(abs(r['vmax']), abs(r['vmin']), 1e-12)
    axp.contourf(S1, S2, vals,
                 levels=np.linspace(-vabs, vabs, 41), cmap='RdBu_r')
    if r['centroid'] is not None:
        pc = r['centroid'] - r['C_pos']
        axp.plot(float(pc @ e2), float(pc @ e3), 'g*', ms=10)
    axp.set_aspect('equal')
    axp.set_xlim(-2.0, 2.0); axp.set_ylim(-2.0, 2.0)
    axp.axhline(0, color='gray', lw=0.3); axp.axvline(0, color='gray', lw=0.3)
    axp.tick_params(labelsize=6)


# ----------------------------------------------------------------------
def main(argv):
    indices = ([int(x) for x in argv[1:]] if len(argv) > 1
               else list(range(5)))
    results = []
    for i in indices:
        try:
            results.append(analyze(i))
        except FileNotFoundError:
            print(f"!! {CUBE_FMT.format(i=i)} not found, skipping")

    n = len(results)
    ncols = 3
    fig = plt.figure(figsize=(11.5, 3.2 * n + 1.0))
    gs = GridSpec(n, ncols, figure=fig, hspace=0.35, wspace=0.25,
                  left=0.06, right=0.97, top=0.93, bottom=0.04)

    for row, r in enumerate(results):
        # --- column 1: bond plane ---
        ax1 = fig.add_subplot(gs[row, 0])
        draw_bond_plane(ax1, r)
        ax1.set_ylabel("in-plane (Å)", fontsize=7)
        if row == n - 1:
            ax1.set_xlabel("bond axis (Å)", fontsize=7)

        # --- column 2: three orthogonal slices ---
        ax2 = fig.add_subplot(gs[row, 1])
        draw_three_slices(ax2, r)
        if row == n - 1:
            ax2.set_xlabel("three orthogonal slices", fontsize=7)

        # --- column 3: axial view ---
        ax3 = fig.add_subplot(gs[row, 2])
        draw_axial_view(ax3, r)
        if row == n - 1:
            ax3.set_xlabel("view along bond axis", fontsize=7)

        # --- row label on the left ---
        if r['is_core']:
            label = f"ibo_{r['index']}:  C 1s core"
        else:
            label = (f"ibo_{r['index']}:  C–{r['bonded']}  "
                     f"({r['angle']:.1f}°)")
        ax1.text(-0.30, 0.5, label, transform=ax1.transAxes,
                 rotation=90, va='center', ha='center',
                 fontsize=9, fontweight='bold')

        # --- small stats box in the upper-right of col 3 ---
        stats = (f"vmax={r['vmax']:.3f}\n"
                 f"vmin={r['vmin']:.3f}")
        if r['centroid'] is not None and not r['is_core']:
            d = np.linalg.norm(r['centroid'] - r['C_pos'])
            stats += f"\n|C–c|={d:.3f} Å"
        ax3.text(0.02, 0.98, stats, transform=ax3.transAxes,
                 va='top', ha='left', fontsize=6,
                 bbox=dict(boxstyle='round,pad=0.3',
                           facecolor='white', alpha=0.8))

    # --- column headers ---
    fig.text(0.19, 0.965, "bond plane", ha='center', fontsize=11,
             fontweight='bold')
    fig.text(0.51, 0.965, "three orthogonal slices", ha='center',
             fontsize=11, fontweight='bold')
    fig.text(0.83, 0.965, "axial view (down C→H)", ha='center',
             fontsize=11, fontweight='bold')

    fig.suptitle("CH4: IAO-Pipek-Mezey localized orbitals  "
                 "(RHF/cc-pVDZ)", fontsize=14, y=0.995)

    out = 'ibo_all_together.png'
    fig.savefig(out, dpi=180, bbox_inches='tight')
    plt.close(fig)
    print(f"Wrote {out}  ({n} orbitals, {ncols} views each)")
    print("Layout: rows = orbitals, columns = [bond plane | "
          "3 orthogonal slices | axial view]")


if __name__ == '__main__':
    main(sys.argv)

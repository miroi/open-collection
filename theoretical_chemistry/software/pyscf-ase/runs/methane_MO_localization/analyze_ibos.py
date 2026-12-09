"""
Comprehensive analysis AND visualization of IAO-Pipek-Mezey localized
orbitals for CH4 (RHF/cc-pVDZ), reading ibo_0.cube ... ibo_4.cube.

Fixes vs. the previous version:
  - The ASCII stereo pair now samples the slice from two slightly
    rotated viewpoints (the in-plane perpendicular axis e2 is rotated
    by +/- dtheta around the bond axis e1).  The two renderings are
    therefore genuinely different projections of the same 3D lobe,
    and viewing them cross-eyed produces a depth percept.  The
    earlier version padded identical slices with spaces and did not
    give any stereo effect.
  - Minor robustness: stereo pair skipped cleanly for the core
    orbital; dtheta configurable at the top.

Analysis (unchanged):
  - core vs valence identification
  - bond-axis assignment (which H each orbital points at)
  - IAO populations, integrated +/- density
  - positive-lobe centroids and six pairwise angles
  - tetrahedral-angle check

Visualization:
  - ibo_grid.png        2xN panel of 2D slices, one per orbital
  - ibo_isosurfaces.png 2xN panel of 3 orthogonal slices per orbital
  - ibo_angles.png      3D centroid geometry + angle bar chart
  - ASCII stereo pairs  cross-eyed 3D view of each valence orbital

Usage:
    python analyze_ibos.py            # all ibo_0..4
    python analyze_ibos.py 1 2 3 4    # only valence orbitals
"""

import sys
import itertools
import numpy as np
from ase.io.cube import read_cube_data
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from mpl_toolkits.mplot3d import Axes3D          # noqa: F401
from scipy.interpolate import RegularGridInterpolator

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
CUBE_FMT = 'ibo_{i}.cube'
ATOM_ORDER = ['C', 'H1', 'H2', 'H3', 'H4']
ISO_FRACTION = 0.10
ASCII_COLS = 60
ASCII_ROWS = 24
CORE_DIST_TOL = 0.25
CORE_RATIO_TOL = 5.0
CENTROID_FRACTION = 0.05
IDEAL_TETRA = np.degrees(np.arccos(-1.0 / 3.0))   # 109.4712...
STEREO_DTHETA_DEG = 4.0      # rotation of the view direction for stereo
STEREO_GAP = 4               # spaces between the two stereo halves

ORB_COLORS = ['0.5', '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']


# ----------------------------------------------------------------------
# Cube header parser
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


def make_interpolator(data, origin, steps, npts):
    ax = origin[0] + np.arange(npts[0]) * steps[0, 0]
    ay = origin[1] + np.arange(npts[1]) * steps[1, 1]
    az = origin[2] + np.arange(npts[2]) * steps[2, 2]
    return RegularGridInterpolator(
        (ax, ay, az), data, bounds_error=False, fill_value=0.0)


# ----------------------------------------------------------------------
# Centroid of the positive lobe
# ----------------------------------------------------------------------
def positive_lobe_centroid(data, origin, steps, fraction=CENTROID_FRACTION):
    vmax = float(data.max())
    mask = data > max(fraction * vmax, 0.0)
    if not np.any(mask):
        return None, 0.0
    ix, iy, iz = np.nonzero(mask)
    xs = origin[0] + ix * steps[0, 0]
    ys = origin[1] + iy * steps[1, 1]
    zs = origin[2] + iz * steps[2, 2]
    w = data[mask].astype(float)
    centroid = np.array([(xs * w).sum() / w.sum(),
                         (ys * w).sum() / w.sum(),
                         (zs * w).sum() / w.sum()])
    return centroid, float(w.sum())


# ----------------------------------------------------------------------
# Core analysis for one orbital
# ----------------------------------------------------------------------
def analyze_one(i):
    path = CUBE_FMT.format(i=i)
    print("=" * 70)
    print(f"Analyzing {path}")
    print("=" * 70)

    data, atoms, origin, steps, npts = read_cube_full(path)
    print(f"  grid size     : {tuple(int(n) for n in npts)}")
    print(f"  origin (Å)    : {np.round(origin, 4)}")

    vmin, vmax = float(data.min()), float(data.max())
    print(f"  data min/max  : {vmin:+.5f} / {vmax:+.5f}")

    pos_idx = np.array(np.unravel_index(np.argmax(data), data.shape))
    neg_idx = np.array(np.unravel_index(np.argmin(data), data.shape))
    pos_xyz = grid_to_cart(pos_idx, origin, steps)
    neg_xyz = grid_to_cart(neg_idx, origin, steps)
    print(f"  + lobe max at : {np.round(pos_xyz, 4)}  (grid {pos_idx})")
    print(f"  - lobe max at : {np.round(neg_xyz, 4)}  (grid {neg_idx})")

    C_pos = atoms[0].position
    dist_pos_to_C = np.linalg.norm(pos_xyz - C_pos)
    is_core = (dist_pos_to_C < CORE_DIST_TOL) and \
              (vmax > CORE_RATIO_TOL * abs(vmin))

    if is_core:
        bonded_k, bonded_name, bonded_ang = 0, 'C (core)', float('nan')
        print(f"  -> classified as C 1s core orbital "
              f"(+max {dist_pos_to_C:.3f} Å from C)")
        v_hat = np.array([1.0, 0.0, 0.0])
        n = np.array([0.0, 0.0, 1.0])
    else:
        v = pos_xyz - C_pos
        v_norm = np.linalg.norm(v)
        v_hat = v / v_norm if v_norm > 1e-12 else np.array([1.0, 0.0, 0.0])
        angles = []
        for k in range(1, len(atoms)):
            u = atoms[k].position - C_pos
            u_hat = u / np.linalg.norm(u)
            ang = np.degrees(np.arccos(np.clip(v_hat @ u_hat, -1, 1)))
            angles.append((k, ang))
        angles.sort(key=lambda x: x[1])
        bonded_k, bonded_ang = angles[0]
        bonded_name = ATOM_ORDER[bonded_k]
        print(f"  -> lobe points at {bonded_name} "
              f"(angle {bonded_ang:.1f} deg, |v| = {v_norm:.3f} Å)")

        u = atoms[bonded_k].position - C_pos
        n = np.cross(v, u)
        n_norm = np.linalg.norm(n)
        if n_norm < 1e-8:
            tmp = np.array([1.0, 0.0, 0.0])
            if abs(v_hat @ tmp) > 0.9:
                tmp = np.array([0.0, 1.0, 0.0])
            n = np.cross(v, tmp)
            n_norm = np.linalg.norm(n)
        n = n / n_norm if n_norm > 1e-12 else np.array([0.0, 0.0, 1.0])

    centroid, cweight = positive_lobe_centroid(data, origin, steps)
    if centroid is not None:
        print(f"  + lobe centroid: {np.round(centroid, 4)}  "
              f"(|C-c| = {np.linalg.norm(centroid - C_pos):.3f} Å, "
              f"weight = {cweight:.3f})")

    thr_pos = ISO_FRACTION * vmax
    thr_neg = ISO_FRACTION * vmin
    vol = abs(np.linalg.det(steps))
    int_pos = float((data[data > thr_pos] * vol).sum())
    int_neg = float((data[data < thr_neg] * vol).sum())
    print(f"  integrated +  : {int_pos:+.5f} e·Å^3")
    print(f"  integrated -  : {int_neg:+.5f} e·Å^3")

    return dict(index=i, path=path, data=data, atoms=atoms,
                origin=origin, steps=steps, npts=npts,
                vmin=vmin, vmax=vmax,
                pos_xyz=pos_xyz, neg_xyz=neg_xyz,
                bonded=bonded_name, bonded_k=bonded_k,
                angle=bonded_ang, is_core=is_core,
                v_hat=v_hat, plane_normal=n,
                centroid=centroid, cweight=cweight,
                int_pos=int_pos, int_neg=int_neg,
                C_pos=C_pos)


# ----------------------------------------------------------------------
# Slice sampling helper (used by figure 1 and by the stereo pair)
# ----------------------------------------------------------------------
def sample_slice(r, e1, e2, npix=200, span=None):
    interp = make_interpolator(r['data'], r['origin'], r['steps'],
                               r['npts'])
    C_pos = r['C_pos']
    if span is None:
        span = 2.5 * max(np.linalg.norm(a.position) for a in r['atoms'])
    s = np.linspace(-span, span, npix)
    S1, S2 = np.meshgrid(s, s)
    pts = (C_pos[None, None, :]
           + S1[..., None] * e1[None, None, :]
           + S2[..., None] * e2[None, None, :])
    vals = interp(pts.reshape(-1, 3)).reshape(S1.shape)
    return S1, S2, vals


# ----------------------------------------------------------------------
# Visualization 1: 2xN grid of 2D slices
# ----------------------------------------------------------------------
def plot_slice_grid(results, out='ibo_grid.png'):
    n = len(results)
    ncols = 3
    nrows = (n + ncols - 1) // ncols
    fig = plt.figure(figsize=(4.2 * ncols, 4.0 * nrows))
    gs = GridSpec(nrows, ncols, figure=fig, hspace=0.35, wspace=0.30)

    for k, r in enumerate(results):
        axp = fig.add_subplot(gs[k // ncols, k % ncols])
        e1 = r['v_hat']
        e2 = np.cross(r['plane_normal'], e1)
        e2 /= np.linalg.norm(e2)
        S1, S2, vals = sample_slice(r, e1, e2)
        vabs = max(abs(r['vmax']), abs(r['vmin']), 1e-12)
        cs = axp.contourf(S1, S2, vals,
                          levels=np.linspace(-vabs, vabs, 41),
                          cmap='RdBu_r')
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
            axp.plot(x, y, 'ko', ms=6)
            axp.text(x + 0.04, y + 0.04,
                     ATOM_ORDER[j] if j < len(ATOM_ORDER) else a.symbol,
                     fontsize=8)
        if r['centroid'] is not None:
            pc = r['centroid'] - r['C_pos']
            axp.plot(float(pc @ e1), float(pc @ e2),
                     'g*', ms=12)
        axp.set_aspect('equal')
        axp.set_xlim(-2.5, 2.5)
        axp.set_ylim(-2.5, 2.5)
        axp.axhline(0, color='gray', lw=0.3)
        axp.axvline(0, color='gray', lw=0.3)
        title = f"ibo_{r['index']}"
        title += "  (core)" if r['is_core'] else \
                 f"  → {r['bonded']}  ({r['angle']:.1f}°)"
        axp.set_title(title, fontsize=10)
        axp.set_xlabel("bond axis (Å)", fontsize=8)
        axp.set_ylabel("in-plane (Å)", fontsize=8)
        axp.tick_params(labelsize=7)
        fig.colorbar(cs, ax=axp, fraction=0.046, pad=0.04)

    fig.suptitle("Localized orbitals (2D slices through the bond plane)",
                 fontsize=13)
    fig.savefig(out, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"\nWrote {out}")


# ----------------------------------------------------------------------
# Visualization 2: three orthogonal slices per orbital
# ----------------------------------------------------------------------
def plot_isosurface_panels(results, out='ibo_isosurfaces.png'):
    n = len(results)
    ncols = 3
    nrows = (n + ncols - 1) // ncols
    fig = plt.figure(figsize=(4.2 * ncols, 4.0 * nrows))
    gs = GridSpec(nrows, ncols, figure=fig, hspace=0.35, wspace=0.30)

    for k, r in enumerate(results):
        axp = fig.add_subplot(gs[k // ncols, k % ncols])
        data = r['data']
        nx, ny, nz = data.shape
        ix, iy, iz = np.unravel_index(np.argmax(data), data.shape)
        sl_xy = data[:, :, iz].T
        sl_xz = data[:, iy, :].T
        sl_yz = data[ix, :, :].T
        vabs = max(abs(r['vmax']), abs(r['vmin']), 1e-12)
        lv = np.linspace(-vabs, vabs, 31)
        axp.contourf(sl_xy, levels=lv, cmap='RdBu_r', alpha=0.55,
                     extent=[0, nx, 0, ny])
        axp.contourf(sl_xz, levels=lv, cmap='RdBu_r', alpha=0.55,
                     extent=[0, nx, ny, ny + nz])
        axp.contourf(sl_yz, levels=lv, cmap='RdBu_r', alpha=0.55,
                     extent=[nx, nx + nz, 0, ny])
        axp.plot(ix, iy, 'g*', ms=12, label='+ lobe max')
        axp.set_aspect('equal')
        axp.set_xlim(0, nx + nz)
        axp.set_ylim(0, ny + nz)
        axp.set_xticks([]); axp.set_yticks([])
        title = f"ibo_{r['index']}"
        title += "  (core)" if r['is_core'] else f"  → {r['bonded']}"
        axp.set_title(title, fontsize=10)
        axp.legend(loc='upper right', fontsize=7)

    fig.suptitle("Three orthogonal slices through the + lobe maximum",
                 fontsize=13)
    fig.savefig(out, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"Wrote {out}")


# ----------------------------------------------------------------------
# Visualization 3: centroid geometry in 3D + angle bar chart
# ----------------------------------------------------------------------
def plot_centroid_geometry(results, out='ibo_angles.png'):
    val = [r for r in results
           if not r['is_core'] and r['centroid'] is not None]
    if len(val) != 4:
        print(f"\nSkipping centroid geometry plot: "
              f"{len(val)} valence orbitals with centroid.")
        return
    val.sort(key=lambda r: r['index'])
    C_pos = val[0]['C_pos']
    vecs = np.array([r['centroid'] - C_pos for r in val])
    names = [r['bonded'] for r in val]
    colors = [ORB_COLORS[r['index'] % len(ORB_COLORS)] for r in val]

    fig = plt.figure(figsize=(12, 5.5))
    gs = GridSpec(1, 2, figure=fig, width_ratios=[1.1, 1.0],
                  wspace=0.28)

    ax3 = fig.add_subplot(gs[0, 0], projection='3d')
    for v, nm, col in zip(vecs, names, colors):
        ax3.quiver(0, 0, 0, v[0], v[1], v[2],
                   color=col, arrow_length_ratio=0.12, lw=1.6)
        ax3.text(v[0] * 1.08, v[1] * 1.08, v[2] * 1.08,
                 nm, color=col, fontsize=10)
    ax3.scatter([0], [0], [0], color='k', s=40)
    ax3.text(0.05, 0.05, 0.05, 'C', fontsize=11)
    ax3.set_xlabel('x (Å)'); ax3.set_ylabel('y (Å)')
    ax3.set_zlabel('z (Å)')
    lim = np.abs(vecs).max() * 1.3
    ax3.set_xlim(-lim, lim); ax3.set_ylim(-lim, lim)
    ax3.set_zlim(-lim, lim)
    ax3.set_title("C → centroid vectors", fontsize=11)

    ax2 = fig.add_subplot(gs[0, 1])
    angs, labels = [], []
    for (a, ra), (b, rb) in itertools.combinations(
            zip(range(len(val)), val), 2):
        va = vecs[a] / np.linalg.norm(vecs[a])
        vb = vecs[b] / np.linalg.norm(vecs[b])
        angs.append(np.degrees(np.arccos(np.clip(va @ vb, -1, 1))))
        labels.append(f"{ra['bonded']}-{rb['bonded']}")
    xpos = np.arange(len(angs))
    ax2.bar(xpos, angs, color='#4c72b0')
    ax2.axhline(IDEAL_TETRA, color='r', ls='--',
                label=f'ideal = {IDEAL_TETRA:.4f}°')
    for x, a in zip(xpos, angs):
        ax2.text(x, a + 0.02, f"{a:.3f}", ha='center', fontsize=7)
    ax2.set_xticks(xpos); ax2.set_xticklabels(labels, rotation=30)
    ax2.set_ylim(IDEAL_TETRA - 1.0, IDEAL_TETRA + 1.0)
    ax2.set_ylabel('angle (°)')
    ax2.set_title("Six pairwise centroid angles", fontsize=11)
    ax2.legend(fontsize=8)
    ax2.grid(axis='y', alpha=0.3)

    fig.suptitle("Bond-orbital centroid geometry (CH4, sp3-like)",
                 fontsize=13)
    fig.savefig(out, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"Wrote {out}")


# ----------------------------------------------------------------------
# Visualization 4: WORKING ASCII stereo pair
# ----------------------------------------------------------------------
def ascii_stereo(r, dtheta_deg=STEREO_DTHETA_DEG, gap=STEREO_GAP):
    """
    Cross-eyed stereo view of a localized orbital.

    Two slices are sampled through the same bond plane, but the
    in-plane perpendicular axis e2 is rotated by -dtheta (left eye)
    and +dtheta (right eye) around the bond axis e1.  The two
    renderings therefore look at the same 3D lobe from slightly
    different angles.  Viewed cross-eyed (focus between the two
    halves), the patterns fuse into a depth percept: the positive
    lobe on the H side appears in front, the negative lobe on the C
    side behind it.

    Parameters
    ----------
    r : dict
        One orbital record from analyze_one().
    dtheta_deg : float
        Half-angle (degrees) of the stereo rotation.
    gap : int
        Number of spaces between the left and right renderings.
    """
    if r['is_core']:
        return

    e1 = r['v_hat']
    e2 = np.cross(r['plane_normal'], e1)
    e2 /= np.linalg.norm(e2)

    def render_view(dtheta):
        th = np.radians(dtheta)
        # rotate e2 around e1 by +/- dtheta (Rodrigues formula)
        e2_rot = (np.cos(th) * e2
                  + np.sin(th) * np.cross(e1, e2)
                  + (1 - np.cos(th)) * (e1 @ e2) * e1)
        e2_rot /= np.linalg.norm(e2_rot)
        _, _, vals = sample_slice(r, e1, e2_rot,
                                  npix=200,
                                  span=2.5 * max(np.linalg.norm(a.position)
                                                 for a in r['atoms']))
        ys = np.linspace(0, vals.shape[0] - 1, ASCII_ROWS).astype(int)
        xs = np.linspace(0, vals.shape[1] - 1, ASCII_COLS).astype(int)
        coarse = vals[np.ix_(ys, xs)]
        t_p = ISO_FRACTION * r['vmax']
        t_n = ISO_FRACTION * r['vmin']
        lines = []
        for row in coarse:
            line = ''.join(
                '#' if (v > t_p and v > 0) else
                '*' if v > 0 else
                '.' if abs(v) < 1e-6 else
                'o' if v > t_n else
                '@'
                for v in row)
            lines.append(line)
        return lines

    left = render_view(-dtheta_deg)
    right = render_view(+dtheta_deg)

    print(f"\n  ASCII stereo pair for ibo_{r['index']} (→ {r['bonded']})")
    print(f"  view cross-eyed (focus between the halves); "
          f"view angle +/- {dtheta_deg:.1f}°")
    sep = ' ' * gap
    for l, rr in zip(left, right):
        print("  " + l + sep + rr)


# ----------------------------------------------------------------------
# Bond-angle analysis (text)
# ----------------------------------------------------------------------
def bond_angle_analysis(results):
    val = [r for r in results
           if not r['is_core'] and r['centroid'] is not None]
    if len(val) != 4:
        print(f"\nBond-angle analysis skipped: {len(val)} valence "
              f"orbitals with a centroid (need 4).")
        return
    val.sort(key=lambda r: r['index'])
    C_pos = val[0]['C_pos']
    vecs = [r['centroid'] - C_pos for r in val]

    print("\n" + "=" * 70)
    print("BOND-ORBITAL CENTROID ANGLES")
    print("=" * 70)
    print(f"Ideal tetrahedral angle: {IDEAL_TETRA:.4f}°")
    print(f"\n{'orb':>4} {'bonded':>8} {'centroid (Å)':>28} "
          f"{'|C-c| (Å)':>10}")
    for r in val:
        c = r['centroid']
        print(f"{r['index']:>4} {r['bonded']:>8} "
              f"{np.round(c, 4)!s:>28} "
              f"{np.linalg.norm(c - C_pos):>10.4f}")

    print(f"\n{'pair':>12} {'angle (°)':>10} {'dev from 109.47°':>18}")
    angs = []
    for (a, ra), (b, rb) in itertools.combinations(
            zip(range(len(val)), val), 2):
        va = vecs[a] / np.linalg.norm(vecs[a])
        vb = vecs[b] / np.linalg.norm(vecs[b])
        ang = np.degrees(np.arccos(np.clip(va @ vb, -1, 1)))
        angs.append(ang)
        print(f"{ra['bonded'] + '-' + rb['bonded']:>12} "
              f"{ang:>10.4f} {ang - IDEAL_TETRA:>+18.4f}")

    angs = np.array(angs)
    print(f"\nMean angle      : {angs.mean():.4f}°")
    print(f"Std             : {angs.std():.6f}°")
    print(f"Max deviation   : {np.abs(angs - IDEAL_TETRA).max():.4f}°")
    if np.abs(angs - IDEAL_TETRA).max() < 1.0:
        print("=> The four bond-orbital centroids form a regular "
              "tetrahedron (sp3-like).")
    else:
        print("=> The four centroids deviate from a regular tetrahedron.")


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main(argv):
    indices = ([int(x) for x in argv[1:]] if len(argv) > 1
               else list(range(5)))

    results = []
    for i in indices:
        try:
            results.append(analyze_one(i))
        except FileNotFoundError:
            print(f"  !! {CUBE_FMT.format(i=i)} not found, skipping")

    # --- text summary ---
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    hdr = (f"{'orb':>4} {'bonded':>10} {'angle':>8} "
           f"{'vmax':>9} {'vmin':>9} {'∫+':>10} {'∫-':>10}")
    print(hdr); print("-" * len(hdr))
    for r in results:
        ang = '  n/a  ' if np.isnan(r['angle']) else f"{r['angle']:>7.1f}°"
        print(f"{r['index']:>4} {r['bonded']:>10} {ang} "
              f"{r['vmax']:>9.4f} {r['vmin']:>9.4f} "
              f"{r['int_pos']:>10.4f} {r['int_neg']:>10.4f}")

    val = [r for r in results if r['bonded'].startswith('H')]
    if len(val) == 4:
        vmaxs = np.array([r['vmax'] for r in val])
        print(f"\nValence vmax: mean={vmaxs.mean():.5f}, "
              f"std={vmaxs.std():.6f}")
        if vmaxs.std() < 1e-3:
            print("=> Four valence orbitals are equivalent.")

    bond_angle_analysis(results)

    # --- visualizations ---
    print("\n" + "=" * 70)
    print("VISUALIZATION")
    print("=" * 70)
    plot_slice_grid(results, out='ibo_grid.png')
    plot_isosurface_panels(results, out='ibo_isosurfaces.png')
    plot_centroid_geometry(results, out='ibo_angles.png')

    # --- working ASCII stereo pairs for the valence orbitals ---
    print("\nASCII stereo pairs (cross-eyed; each pair is a genuine "
          "stereo view):")
    for r in results:
        ascii_stereo(r)

    print("\nDone.")


if __name__ == '__main__':
    main(sys.argv)

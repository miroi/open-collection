"""
View and manipulate all localized orbitals (ibo_0 ... ibo_4) at once
in a single interactive Mayavi scene.

Fixes vs. the previous version:
  - The isovalue slider now updates the contour levels through the
    nested contour component of the IsoSurface:
        pos_surf.contour.contours = [iso * vmax]
    instead of the non-existent pos_surf.contours attribute, which
    raised TraitError on every slider movement.
  - Grid spacing and origin are read from the cube header, so the
    isosurfaces line up with the atoms even if the cube box changes.
  - The positive and negative surfaces are stored together with the
    source and are updated atomically.

Requires:
    conda install -c conda-forge mayavi

Usage:
    python view_ibos_3d.py
    python view_ibos_3d.py --iso 0.03
    python view_ibos_3d.py --cubes ibo_1.cube ibo_2.cube
"""

import argparse
import os
import sys

import numpy as np
from ase.io.cube import read_cube_data

from mayavi import mlab
from mayavi.core.ui.api import MayaviScene, MlabSceneModel, SceneEditor
from traits.api import (HasTraits, Instance, Range, Bool, Button,
                        on_trait_change)
from traitsui.api import View, Item, HGroup, VGroup

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
ATOM_ORDER = ['C', 'H1', 'H2', 'H3', 'H4']
ELEMENT_COLOR = {
    'H': (0.85, 0.85, 0.85),
    'C': (0.30, 0.30, 0.30),
    'N': (0.20, 0.20, 0.90),
    'O': (0.90, 0.20, 0.20),
}
ELEMENT_RADIUS = {'H': 0.20, 'C': 0.35, 'N': 0.35, 'O': 0.35}

POS_COLORS = {
    0: (0.60, 0.60, 0.60),
    1: (0.12, 0.47, 0.71),
    2: (1.00, 0.50, 0.05),
    3: (0.17, 0.63, 0.17),
    4: (0.84, 0.15, 0.16),
}
NEG_COLORS = {
    0: (0.40, 0.40, 0.40),
    1: (0.05, 0.25, 0.45),
    2: (0.55, 0.25, 0.00),
    3: (0.05, 0.35, 0.05),
    4: (0.45, 0.05, 0.05),
}


# ----------------------------------------------------------------------
# Cube loading (header included so we can set spacing/origin correctly)
# ----------------------------------------------------------------------
def load_cube(path):
    """
    Return (data, atoms, origin, steps, npts).
    origin : (3,) Å
    steps  : (3, 3) Å -- diagonal for orthogonal cube grids
    npts   : (3,) int
    """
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


# ----------------------------------------------------------------------
# Mayavi viewer
# ----------------------------------------------------------------------
class OrbitalViewer(HasTraits):
    scene = Instance(MlabSceneModel, ())

    iso = Range(0.005, 0.30, 0.03, desc='isovalue (fraction of vmax)')

    show0 = Bool(True, label='ibo_0 (core)')
    show1 = Bool(True, label='ibo_1')
    show2 = Bool(True, label='ibo_2')
    show3 = Bool(True, label='ibo_3')
    show4 = Bool(True, label='ibo_4')

    reset = Button('reset camera')

    view = View(
        VGroup(
            Item('scene', editor=SceneEditor(scene_class=MayaviScene),
                 height=650, width=800, show_label=False),
            HGroup(
                VGroup(
                    Item('iso', label='isovalue'),
                    Item('reset', show_label=False),
                    label='controls', show_border=True,
                ),
                VGroup(
                    Item('show0'),
                    Item('show1'),
                    Item('show2'),
                    Item('show3'),
                    Item('show4'),
                    label='visibility', show_border=True,
                ),
            ),
        ),
        resizable=True,
        title='Localized orbitals (CH4)',
    )

    # ------------------------------------------------------------------
    def __init__(self, cubes, atoms, **kw):
        super().__init__(**kw)
        self._cubes = cubes          # idx -> (data, origin, steps, npts)
        self._atoms = atoms
        self._pos = {}               # idx -> (src, iso_surface)
        self._neg = {}               # idx -> (src, iso_surface)
        self._initial_iso = self.iso

    # ------------------------------------------------------------------
    @on_trait_change('scene.activated')
    def _init_scene(self):
        self.scene.background = (1.0, 1.0, 1.0)
        self.scene.foreground = (0.0, 0.0, 0.0)

        self._draw_atoms()
        for i, payload in self._cubes.items():
            self._draw_orbital(i, payload)

        mlab.view(azimuth=45, elevation=65, distance=9,
                  focalpoint=(0.0, 0.0, 0.0))
        self._sync_visibility()

    # ------------------------------------------------------------------
    def _draw_atoms(self):
        atoms = self._atoms
        pos = atoms.get_positions()
        syms = atoms.get_chemical_symbols()
        for k, (p, s) in enumerate(zip(pos, syms)):
            color = ELEMENT_COLOR.get(s, (0.5, 0.5, 0.5))
            r = ELEMENT_RADIUS.get(s, 0.3)
            mlab.points3d(p[0], p[1], p[2],
                          scale_factor=r,
                          color=color,
                          resolution=24)
            label = ATOM_ORDER[k] if k < len(ATOM_ORDER) else s
            mlab.text3d(p[0] + 0.35, p[1] + 0.35, p[2] + 0.35,
                        label, scale=0.25, color=(0, 0, 0))

    # ------------------------------------------------------------------
    def _draw_orbital(self, i, payload):
        data, origin, steps, npts = payload
        vmax = float(data.max())
        vmin = float(data.min())

        # Cube grids from PySCF are orthogonal, so the spacing is the
        # diagonal of the steps matrix.
        spacing = (steps[0, 0], steps[1, 1], steps[2, 2])

        def make_surface(level, color, opacity, name):
            src = mlab.pipeline.scalar_field(data)
            src.spacing = spacing
            src.origin = tuple(origin)
            surf = mlab.pipeline.iso_surface(
                src, contours=[level],
                color=color, opacity=opacity, name=name,
            )
            return src, surf

        pos_src, pos_surf = make_surface(
            self.iso * vmax,
            POS_COLORS.get(i, (0.2, 0.4, 0.9)),
            0.45, f'ibo_{i}_pos',
        )
        neg_src, neg_surf = make_surface(
            self.iso * vmin,
            NEG_COLORS.get(i, (0.1, 0.2, 0.5)),
            0.35, f'ibo_{i}_neg',
        )
        self._pos[i] = (pos_src, pos_surf)
        self._neg[i] = (neg_src, neg_surf)

    # ------------------------------------------------------------------
    def _sync_visibility(self):
        flags = [self.show0, self.show1, self.show2, self.show3, self.show4]
        for i in self._pos:
            visible = flags[i]
            for src, surf in (self._pos[i], self._neg[i]):
                src.visible = visible
                surf.visible = visible

    # ------------------------------------------------------------------
    @on_trait_change('show0, show1, show2, show3, show4')
    def _on_visibility_change(self):
        self._sync_visibility()

    # ------------------------------------------------------------------
    @on_trait_change('iso')
    def _on_iso_change(self):
        # The contour levels live on the nested `contour` component of
        # the IsoSurface, not directly on the IsoSurface itself.
        for i, (pos_src, pos_surf) in self._pos.items():
            data, _, _, _ = self._cubes[i]
            vmax = float(data.max())
            vmin = float(data.min())
            pos_surf.contour.contours = [self.iso * vmax]
            neg_src, neg_surf = self._neg[i]
            neg_surf.contour.contours = [self.iso * vmin]

    # ------------------------------------------------------------------
    @on_trait_change('reset')
    def _on_reset(self):
        mlab.view(azimuth=45, elevation=65, distance=9,
                  focalpoint=(0.0, 0.0, 0.0))


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cubes', nargs='+', default=None,
                   help='cube files to load (default: ibo_0..4 in cwd)')
    p.add_argument('--iso', type=float, default=0.03,
                   help='initial isovalue as a fraction of vmax (default 0.03)')
    args = p.parse_args(argv)

    cubes_paths = args.cubes if args.cubes is not None \
        else [f'ibo_{i}.cube' for i in range(5)]

    cubes = {}
    atoms_ref = None
    for k, path in enumerate(cubes_paths):
        if not os.path.exists(path):
            print(f"  !! {path} not found, skipping")
            continue
        data, atoms, origin, steps, npts = load_cube(path)
        try:
            idx = int(os.path.basename(path)
                      .replace('ibo_', '').replace('.cube', ''))
        except ValueError:
            idx = k
        cubes[idx] = (data, origin, steps, npts)
        if atoms_ref is None:
            atoms_ref = atoms
        print(f"  loaded {path}  (idx {idx}, data {data.shape}, "
              f"origin {np.round(origin, 3)}, "
              f"spacing {np.round(np.diag(steps), 3)})")

    if not cubes:
        sys.exit("No cube files loaded.")

    viewer = OrbitalViewer(cubes=cubes, atoms=atoms_ref)
    viewer.iso = args.iso
    viewer.configure_traits()


if __name__ == '__main__':
    main()

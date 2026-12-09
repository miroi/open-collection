"""
View and manipulate all localized orbitals (ibo_0 ... ibo_4) at once
in a single interactive Mayavi scene.

Features:
  - loads every ibo_*.cube file and draws its positive and negative
    isosurfaces in one scene
  - each orbital gets its own colour (grey for the core, four distinct
    colours for the valence orbitals)
  - a small control panel lets you toggle each orbital on/off, change
    the isovalue, and reset the camera
  - the atoms are drawn as small spheres so you can orient yourself

Requires:
    conda install -c conda-forge mayavi
    (or pip install mayavi, if VTK is already present)

Usage:
    python view_ibos_3d.py
    python view_ibos_3d.py --iso 0.03
    python view_ibos_3d.py --cubes ibo_1.cube ibo_2.cube
"""

import argparse
import glob
import os
import sys

import numpy as np
from ase.io.cube import read_cube_data

from mayavi import mlab
from mayavi.core.ui.api import MayaviScene, MlabSceneModel, SceneEditor
from traits.api import (HasTraits, Instance, Range, Bool, Button,
                        on_trait_change)
from traitsui.api import View, Item, Group, HGroup, VGroup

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

# positive / negative lobe colours per orbital index
POS_COLORS = {
    0: (0.60, 0.60, 0.60),   # core: grey
    1: (0.12, 0.47, 0.71),   # blue
    2: (1.00, 0.50, 0.05),   # orange
    3: (0.17, 0.63, 0.17),   # green
    4: (0.84, 0.15, 0.16),   # red
}
NEG_COLORS = {
    0: (0.40, 0.40, 0.40),
    1: (0.05, 0.25, 0.45),
    2: (0.55, 0.25, 0.00),
    3: (0.05, 0.35, 0.05),
    4: (0.45, 0.05, 0.05),
}


# ----------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------
def load_cube(path):
    """Return (data, atoms) from a cube file."""
    data, atoms = read_cube_data(path)
    return data, atoms


# ----------------------------------------------------------------------
# The Mayavi scene model
# ----------------------------------------------------------------------
class OrbitalViewer(HasTraits):
    scene = Instance(MlabSceneModel, ())

    iso = Range(0.005, 0.30, 0.03, desc='isovalue (fraction of vmax)')

    # one bool per orbital index 0..4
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
        self._cubes = cubes
        self._atoms = atoms
        self._pos_surfs = {}
        self._neg_surfs = {}
        self._atom_glyphs = None

    # ------------------------------------------------------------------
    @on_trait_change('scene.activated')
    def _init_scene(self):
        self.scene.background = (1.0, 1.0, 1.0)
        self.scene.foreground = (0.0, 0.0, 0.0)

        self._draw_atoms()
        for i, data in self._cubes.items():
            self._draw_orbital(i, data)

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
    def _draw_orbital(self, i, data):
        vmax = float(data.max())
        vmin = float(data.min())
        pos_level = self.iso * vmax
        neg_level = self.iso * vmin

        pos_src = mlab.pipeline.scalar_field(data)
        pos_src.spacing = (0.106, 0.106, 0.106)   # adjust if cube header differs
        pos_src.origin = (-4.1888, -4.1888, -4.1888)
        pos_surf = mlab.pipeline.iso_surface(
            pos_src, contours=[pos_level],
            color=POS_COLORS.get(i, (0.2, 0.4, 0.9)),
            opacity=0.45,
            name=f'ibo_{i}_pos',
        )
        self._pos_surfs[i] = (pos_src, pos_surf)

        neg_src = mlab.pipeline.scalar_field(data)
        neg_src.spacing = (0.106, 0.106, 0.106)
        neg_src.origin = (-4.1888, -4.1888, -4.1888)
        neg_surf = mlab.pipeline.iso_surface(
            neg_src, contours=[neg_level],
            color=NEG_COLORS.get(i, (0.1, 0.2, 0.5)),
            opacity=0.35,
            name=f'ibo_{i}_neg',
        )
        self._neg_surfs[i] = (neg_src, neg_surf)

    # ------------------------------------------------------------------
    def _sync_visibility(self):
        flags = [self.show0, self.show1, self.show2, self.show3, self.show4]
        for i in range(5):
            if i not in self._pos_surfs:
                continue
            visible = flags[i]
            for src, surf in (self._pos_surfs[i], self._neg_surfs[i]):
                src.visible = visible
                surf.visible = visible

    # ------------------------------------------------------------------
    @on_trait_change('show0, show1, show2, show3, show4')
    def _on_visibility_change(self):
        self._sync_visibility()

    # ------------------------------------------------------------------
    @on_trait_change('iso')
    def _on_iso_change(self):
        for i, (pos_src, pos_surf) in self._pos_surfs.items():
            data = self._cubes[i]
            vmax = float(data.max())
            vmin = float(data.min())
            pos_surf.contours = [self.iso * vmax]
            neg_src, neg_surf = self._neg_surfs[i]
            neg_surf.contours = [self.iso * vmin]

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

    if args.cubes is None:
        cubes_paths = [f'ibo_{i}.cube' for i in range(5)]
    else:
        cubes_paths = args.cubes

    cubes = {}
    atoms_ref = None
    for k, path in enumerate(cubes_paths):
        if not os.path.exists(path):
            print(f"  !! {path} not found, skipping")
            continue
        data, atoms = load_cube(path)
        # infer index from filename if possible
        idx = k
        try:
            idx = int(os.path.basename(path).replace('ibo_', '')
                      .replace('.cube', ''))
        except ValueError:
            pass
        cubes[idx] = data
        if atoms_ref is None:
            atoms_ref = atoms
        print(f"  loaded {path}  (idx {idx}, "
              f"data {data.shape}, "
              f"min/max {data.min():+.4f}/{data.max():+.4f})")

    if not cubes:
        sys.exit("No cube files loaded.")

    viewer = OrbitalViewer(cubes=cubes, atoms=atoms_ref)
    viewer.iso = args.iso
    viewer.configure_traits()


if __name__ == '__main__':
    main()

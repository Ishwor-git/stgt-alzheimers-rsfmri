"""Render the Schaefer-200 + Tian S1 atlas figure for the report.

Usage: python plot_atlas.py <resources_dir> <output_png>
Cortex is coloured by Yeo 7-network membership (colours from the Schaefer
lookup table); the 16 Tian S1 regions are coloured by structure, with the
same colour for the left and right regions. Cortex takes priority on shared
voxels, as in the pipeline. The SPM12 EPI template is the grey background.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nifti_min  # noqa: E402

NETWORKS = [('Vis', 'Visual'), ('SomMot', 'Somatomotor'), ('DorsAttn', 'Dorsal attention'),
            ('SalVentAttn', 'Salience / ventral attention'), ('Limbic', 'Limbic'),
            ('Cont', 'Frontoparietal control'), ('Default', 'Default mode')]
SUBCORTEX = [('HIP', 'Hippocampus', '#ffe119'), ('AMY', 'Amygdala', '#00c49a'),
             ('pTHA', 'Posterior thalamus', '#1f3b73'), ('aTHA', 'Anterior thalamus', '#6b8fd6'),
             ('NAc', 'Nucleus accumbens', '#8c564b'), ('GP', 'Globus pallidus', '#17becf'),
             ('PUT', 'Putamen', '#bcbd22'), ('CAU', 'Caudate', '#f58ec8')]

# Slices in MNI millimetres: (plane, coordinate, label)
SLICES = [('axial', -16, 'z = -16'), ('axial', 4, 'z = 4'), ('axial', 28, 'z = 28'),
          ('axial', 52, 'z = 52'), ('coronal', -22, 'y = -22'), ('coronal', -52, 'y = -52'),
          ('sagittal', -6, 'x = -6'), ('sagittal', -26, 'x = -26')]


def network_colours(lut_path):
    colours = {}
    for line in Path(lut_path).read_text().splitlines():
        parts = line.split('\t')
        if len(parts) < 5:
            continue
        idx, name = int(parts[0]), parts[1]
        net = name.split('_')[2]
        colours[idx] = (net, np.array([int(c) for c in parts[2:5]]) / 255.0)
    net_rgb = {}
    for net, rgb in colours.values():
        net_rgb.setdefault(net, rgb)
    return colours, net_rgb


def main(resources, out):
    res = Path(resources)
    cortex, aff = nifti_min.load(res / 'Schaefer2018_200Parcels_7Networks_order_FSLMNI152_2mm.nii.gz')
    sub, aff_s = nifti_min.load(res / 'Tian_Subcortex_S1_3T.nii.gz')
    epi, aff_e = nifti_min.load(res / 'EPI.nii')
    if not (np.allclose(aff, aff_s) and np.allclose(aff, aff_e)):
        raise SystemExit('Atlas and template grids differ')
    cortex, sub = np.rint(cortex).astype(int), np.rint(sub).astype(int)

    parcel, net_rgb = network_colours(res / 'Schaefer2018_200Parcels_7Networks_order.txt')
    sub_names = (res / 'Tian_Subcortex_S1_3T_label.txt').read_text().split()
    struct_rgb = {key: matplotlib.colors.to_rgb(col) for key, _, col in SUBCORTEX}

    rgb = np.ones(cortex.shape + (3,))
    alpha = np.zeros(cortex.shape)
    for idx, (net, _) in parcel.items():
        m = cortex == idx
        rgb[m] = net_rgb[net]
        alpha[m] = 1.0
    for i, name in enumerate(sub_names, start=1):
        m = (sub == i) & (cortex == 0)
        rgb[m] = struct_rgb[name.split('-')[0]]
        alpha[m] = 1.0

    inv = np.linalg.inv(aff)
    bg = epi / np.nanmax(epi)

    fig, axes = plt.subplots(2, 4, figsize=(10, 5.6))
    for ax, (plane, mm, label) in zip(axes.ravel(), SLICES):
        if plane == 'axial':
            k = int(round((inv @ [0, 0, mm, 1])[2]))
            b, c, a = bg[:, :, k], rgb[:, :, k], alpha[:, :, k]
        elif plane == 'coronal':
            k = int(round((inv @ [0, mm, 0, 1])[1]))
            b, c, a = bg[:, k, :], rgb[:, k, :], alpha[:, k, :]
        else:
            k = int(round((inv @ [mm, 0, 0, 1])[0]))
            b, c, a = bg[k, :, :], rgb[k, :, :], alpha[k, :, :]
        # rows = second axis; flip so anterior/superior is up; voxel x runs right->left
        # (affine -2 mm), so axial/coronal images show the left hemisphere on the left.
        b, c, a = np.rot90(b), np.rot90(c), np.rot90(a)
        if plane != 'sagittal':
            b, c, a = b[:, ::-1], c[:, ::-1], a[:, ::-1]
        ax.imshow(b, cmap='gray', vmin=0, vmax=1.1, interpolation='nearest')
        ax.imshow(np.dstack([c, a * 0.9]), interpolation='nearest')
        ax.set_title(label, fontsize=10)
        ax.axis('off')

    handles = [Patch(color=net_rgb[k], label=n) for k, n in NETWORKS]
    handles += [Patch(color=struct_rgb[k], label=n) for k, n, _ in SUBCORTEX]
    fig.legend(handles=handles, loc='lower center', ncol=5, fontsize=8, frameon=False,
               title='Cortical networks (Schaefer-200) and subcortical regions (Tian S1)',
               title_fontsize=9)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.2, wspace=0.03, hspace=0.12)
    fig.savefig(out, dpi=300)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

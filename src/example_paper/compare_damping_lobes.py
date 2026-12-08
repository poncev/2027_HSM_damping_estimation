"""
Compare stability lobes for proportional vs non-proportional damping.

The true system comes from system_params.SYSTEM_TRUE. When COMPARE_FITTED is
True, fitted matrices are loaded from data/fitted_systems.npz (produced by
prop-v-nonprop_FRF.py).
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import scipy.linalg

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from system_params import Kn, SYSTEM_TRUE
from lobes import plot_lobes

COMPARE_FITTED = True

IMAGES_DIR = Path(__file__).parent.parent.parent / 'images'
IMAGES_DIR.mkdir(exist_ok=True)

M_true, C_true, K_true = SYSTEM_TRUE

systems = [
    ('True', M_true, C_true, K_true),
]

styles = [
    dict(color='k', linestyle='--', lw=2.0, label='True'),
]

if COMPARE_FITTED:
    data = np.load(Path(__file__).parent / 'data' / 'fitted_systems.npz')
    M_prop, C_prop, K_prop = data['M_prop'], data['C_prop'], data['K_prop']
    M_nonprop, C_nonprop, K_nonprop = (
        data['M_nonprop'], data['C_nonprop'], data['K_nonprop']
    )

    systems = [
        ('Proportional (RealModes)', M_prop, C_prop, K_prop),
        ('Non-proportional (ComplexModes)', M_nonprop, C_nonprop, K_nonprop),
        ('True', M_true, C_true, K_true),
    ]

    styles = [
        dict(color='b', linestyle='-', lw=1.5, label='Proportional (RealModes)'),
        dict(color='r', linestyle='-', lw=1.5, label='Non-proportional (ComplexModes)'),
        dict(color='k', linestyle='--', lw=2.0, label='True'),
    ]

print('Undamped natural frequencies [Hz]:')
for name, M, _, K in systems:
    w2 = scipy.linalg.eigh(K, M)[0]
    freqs = np.sqrt(np.abs(w2)) / (2 * np.pi)
    print(f'  {name}: ' + ', '.join(f'{f:.2f}' for f in freqs))

plt.rcParams.update({'font.size': 12})

fig, ax = plt.subplots(figsize=(10, 7), layout='constrained')

omega_min, omega_max = 25.0, 41.2
for (_, M, C, K), style in zip(systems, styles):
    plot_lobes(
        [M, C, K],
        cut_coeff=Kn,
        omega_min=omega_min, omega_max=omega_max,
        n_omega=300, n_lobes=40, beta_step=0.025,
        show_branches=False, ax=ax,
        representation='mechanical',
    )
    line = ax.lines[-1]
    line.set_xdata(line.get_xdata() * 60)   # rev/s → rev/min
    line.set_ydata(line.get_ydata() * 1000)  # m → mm
    line.set(**style)

ax.set_xlabel(r'Spindle speed $\Omega$ [rev/min]')
ax.set_ylabel('Depth of cut $a$ [mm]')
ax.legend()
ax.grid(True)
ax.set_xlim(omega_min * 60, omega_max * 60)
ax.autoscale(enable=True, axis='y')
ax.relim()
ax.autoscale_view()

out_path = IMAGES_DIR / 'compare_damping_lobes.jpg'
fig.savefig(out_path, dpi=350)
print(f'\nSaved to: {out_path}')
plt.show()

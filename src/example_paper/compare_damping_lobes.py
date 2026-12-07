"""
Compare stability lobes for proportional vs non-proportional damping.

Loads fitted matrices from data/fitted_systems.npz (produced by prop-v-nonprop_FRF.py).
Cutting coefficient: Kc = Kn [N/m²] × feed [mm/rev] × 1e-3 → [N/m].
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import scipy.linalg

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from system_params import Kn, m1
from lobes import plot_lobes

IMAGES_DIR = Path(__file__).parent.parent.parent / 'images'
IMAGES_DIR.mkdir(exist_ok=True)

# Specific cutting pressure [N/m²] normalised by tool modal mass [kg]
Kc = Kn / m1

data = np.load(Path(__file__).parent / 'data' / 'fitted_systems.npz')
M_true, C_true, K_true = data['M_true'], data['C_true'], data['K_true']
M_prop, C_prop, K_prop = data['M_prop'], data['C_prop'], data['K_prop']
M_nonprop, C_nonprop, K_nonprop = (
    data['M_nonprop'], data['C_nonprop'], data['K_nonprop']
)

systems = [
    ('Proportional (RealModes)', M_prop, C_prop, K_prop),
    ('Non-proportional (ComplexModes)', M_nonprop, C_nonprop, K_nonprop),
    ('True', M_true, C_true, K_true),
]

print('Undamped natural frequencies [Hz]:')
for name, M, _, K in systems:
    w2 = scipy.linalg.eigh(K, M)[0]
    freqs = np.sqrt(np.abs(w2)) / (2 * np.pi)
    print(f'  {name}: ' + ', '.join(f'{f:.2f}' for f in freqs))

styles = [
    dict(color='b', linestyle='-', lw=1.5, label='Proportional (RealModes)'),
    dict(color='r', linestyle='-', lw=1.5, label='Non-proportional (ComplexModes)'),
    dict(color='k', linestyle='--', lw=2.0, label='True'),
]

fig, ax = plt.subplots(figsize=(10, 7))

omega_min, omega_max = 50.0, 300.0
for (_, M, C, K), style in zip(systems, styles):
    plot_lobes(
        [M, C, K],
        cut_coeff=Kc,
        omega_min=omega_min, omega_max=omega_max,
        n_omega=250, n_lobes=40, beta_step=0.025,
        show_branches=False, ax=ax,
        representation='mechanical',
    )
    line = ax.lines[-1]
    line.set_ydata(line.get_ydata() * 1000)  # m → mm
    line.set(**style)

ax.set_xlabel(r'Spindle speed $\Omega$ [rad/s]')
ax.set_ylabel('Depth of cut $a$ [mm]')
ax.legend()
ax.grid(True)
ax.set_xlim(omega_min, omega_max)
ax.autoscale(enable=True, axis='y')
ax.relim()
ax.autoscale_view()

out_path = IMAGES_DIR / 'compare_damping_lobes.jpg'
fig.savefig(out_path, dpi=350)
print(f'\nSaved to: {out_path}')
plt.show()

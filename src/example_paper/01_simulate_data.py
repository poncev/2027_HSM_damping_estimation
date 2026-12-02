"""
Generate synthetic modal measurements for the boring bar + TMD system.

Computes exact modal parameters (poles, amplitudes, mode shapes) from the
true M, C, K matrices and saves them to data/synthetic_measurements.npz.
Run this script once before 03_compare_damping_assumptions.py or
05_generate_paper_figures.py.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from indar import ema
from system_params import SYSTEM_TRUE, FS, DURATION

DATA_DIR = Path(__file__).parent / 'data'
DATA_DIR.mkdir(exist_ok=True)

M_true, C_true, K_true = SYSTEM_TRUE
dt = 1.0 / FS
ns = int(DURATION * FS)
n_dof = M_true.shape[0]
n_out = n_dof
n_in = 1

print("=" * 60)
print("GENERATING SYNTHETIC MEASUREMENTS")
print("=" * 60)

# Exact modal parameters from true system
mode_shapes_true, nat_freqs_true = ema.system_to_modal(M_true, C_true, K_true)

# Reduced normalization (indar convention)
mode_shapes_norm = mode_shapes_true / np.sqrt(np.imag(nat_freqs_true))[np.newaxis, :]

# Exact residues (amplitudes)
amps_true = ema.mode_to_amps(mode_shapes_norm, n_out, n_in)

print(f"\nNatural frequencies:")
for i, lam in enumerate(nat_freqs_true):
    fn = np.abs(np.imag(lam)) / (2 * np.pi)
    zeta = -np.real(lam) / np.abs(lam)
    print(f"  Mode {i+1}: f = {fn:.2f} Hz, zeta = {zeta:.6f}")

out_path = DATA_DIR / 'synthetic_measurements.npz'
np.savez(
    out_path,
    M=M_true,
    C=C_true,
    K=K_true,
    nat_freqs=nat_freqs_true,
    mode_shapes_norm=mode_shapes_norm,
    amps=amps_true,
    fs=FS,
)

print(f"\nSaved to: {out_path}")
print("Done.")

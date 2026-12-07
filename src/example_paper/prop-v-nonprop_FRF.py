"""
Generate FRF comparison figures for the HSM paper.

This script generates high-quality publication-ready figures comparing:
- True system FRF (from known M, C, K)
- ComplexModes reconstruction FRF (non-proportional damping)
- RealModes reconstruction FRF (proportional damping assumption)

The goal is to show the error introduced by the proportional damping assumption,
which should be most visible in the TMD coordinate (coordinate 2).
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from indar import ema
from system_params import DURATION, COORD_LABELS, SYSTEM_TRUE, FS

M_true, C_true, K_true = SYSTEM_TRUE

mode_shapes_true, nat_freqs_true = ema.system_to_modal(M_true, C_true, K_true)
amps_true = ema.mode_to_amps(mode_shapes_true, n_out=2, n_in=1)
dt = 1.0 / FS
ns = int(DURATION * 1e-3 * FS)

n_dof = M_true.shape[0]
n_out = n_dof
n_in = 1

# --- Fit mode shapes using RealModes (proportional assumption) ---
print("\n" + "-" * 70)
print("FITTING MODE SHAPES")
print("-" * 70)

# Convert to discrete-time poles for fitting
poles_discrete = np.exp(nat_freqs_true * dt)

print("\nFitting RealModes (proportional assumption)...")
model_real = ema.RealModes(
    poles=poles_discrete,
    amps=amps_true,
    fs=FS,
    ns=ns,
    response='a'
)

model_real.fit(options_ncg={'disp': 0, 'gtol': 1e-6})

if not model_real.success_:
    print("Warning: RealModes fitting did not converge!")
else:
    print("RealModes fitting successful")

modes_real = model_real.modes_

# --- Fit mode shapes using ComplexModes (non-proportional) ---
print("\nFitting ComplexModes (non-proportional)...")
model_complex = ema.ComplexModes(
    poles=poles_discrete,
    coords=np.arange(n_out),
    amps=amps_true,
    fs=FS,
    ns=ns,
    response='a'
)

model_complex.fit(
    x0=modes_real,
    maxiter=100,
    options={'verbose': 0, 'gtol': 1e-6, 'xtol': 1e-8}
)

print("ComplexModes fitting complete")
modes_complex = model_complex.modes_

# --- Reconstruct M, C, K matrices ---
print("\n" + "-" * 70)
print("RECONSTRUCTING SYSTEM MATRICES")
print("-" * 70)

# Convert discrete poles back to continuous
roots_continuous = np.log(poles_discrete) / dt

print("\nReconstruction from RealModes (proportional)...")
M_prop, C_prop, K_prop = ema.modal_to_system(
    modes_real, roots_continuous,
)

print("Reconstruction from ComplexModes (non-proportional)...")
modes_complex_scaled = (
    modes_complex * np.sqrt(np.imag(roots_continuous))[np.newaxis, :]
)
M_nonprop, C_nonprop, K_nonprop = ema.modal_to_system(
    modes_complex_scaled, roots_continuous,
)

# --- Compute FRFs ---
print("\n" + "-" * 70)
print("COMPUTING FREQUENCY RESPONSE FUNCTIONS")
print("-" * 70)

kernel = ema.Kernel(nat_freqs_true, amps_true)


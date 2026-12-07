"""
Baseline validation: Compare RealModes vs ComplexModes on a PROPORTIONAL damping system.
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from indar import ema
from system_params import m1, m2, wn1, wn2, zeta1, zeta2_opt

# Output directories
IMAGES_DIR = Path(__file__).parent.parent.parent / 'images'
IMAGES_DIR.mkdir(exist_ok=True)

print("=" * 70)
print("MODE SHAPE RECOVERY: PROPORTIONAL DAMPING BASELINE")
print("=" * 70)

# --- Measurement parameters ---
FS = 2048.0        # Hz - sampling frequency
DURATION = 0.05     # s  - measurement duration
dt = 1.0 / FS
ns = int(DURATION * FS)
tt = np.arange(ns) * dt

n_dof = 2
n_out = n_dof  # measure both coordinates
n_in = 1       # single input on coordinate 0

# --- Define modal parameters for proportional system ---
print("\n" + "-" * 70)
print("STEP 1: Create Proportionally Damped System from Modal Parameters")
print("-" * 70)

# Create proportional system using ema.randomSystem using the parameters
# for frequencies, damping and masses from file system_params.
# ema.randomSystem gives the mechanical and modal representation.
mechanical, modal = ema.randomSystem(
    masses=[m1, m2],
    dampings=[zeta1, zeta2_opt],
    roots=[wn1, wn2],
    damping_type='prop',
    seed=42,
)
M_true = mechanical['mass']
C_true = mechanical['damping']
K_true = mechanical['stiffness']
nat_freqs_true = modal['frequencies']   # complex, continuous-time
mode_shapes_true = modal['mode_shapes']  # already reduced-normalized

for i, lam in enumerate(nat_freqs_true):
    fn = np.abs(np.imag(lam)) / (2 * np.pi)
    zeta = -np.real(lam) / np.abs(lam)
    print(f"  Mode {i+1}: f = {fn:.2f} Hz, zeta = {zeta:.6f}")

# --- Verify proportionality ---
print("\n" + "-" * 70)
print("STEP 2: Verify Proportional Damping")
print("-" * 70)

# Phase differences between DOFs should be 0° or 180° for proportional damping
mode_phases = np.angle(mode_shapes_true)
phase_diff = np.abs(mode_phases[0, :] - mode_phases[1, :])
phase_diff = np.minimum(phase_diff, 2 * np.pi - phase_diff)
is_proportional = np.all(
    np.isclose(phase_diff, 0.0, atol=0.01) | np.isclose(phase_diff, np.pi, atol=0.01)
)
print(f"  Phase differences: {np.rad2deg(phase_diff)} deg")
print(f"  System is {'PROPORTIONAL' if is_proportional else 'NON-PROPORTIONAL'}")

# Compute exact amplitudes (residues) - needed for fitting
amps_true = ema.mode_to_amps(mode_shapes_true, n_out, n_in)

# Convert to discrete-time poles for fitting
poles_discrete = np.exp(nat_freqs_true * dt)

# --- Fit mode shapes using RealModes (proportional assumption) ---
print("\n" + "-" * 70)
print("STEP 3: Fit Mode Shapes with Proportional Damping Assumption")
print("-" * 70)

print("\nFitting RealModes using ONLY poles and amplitudes...")
print("(Mode shapes are what we're trying to recover)")

model_real = ema.RealModes(
    poles=poles_discrete,
    amps=amps_true,
    fs=FS,
    ns=ns,
    response='a'
)

model_real.fit(options_ncg={'disp': 2, 'gtol': 1e-6})

print(f"\nOptimization complete:")
print(f"  Success: {model_real.success_}")

modes_real = model_real.modes_
print(f"\nRecovered mode shapes (real, proportional assumption):")
print(modes_real)

# --- Fit mode shapes using ComplexModes (non-proportional) ---
print("\n" + "-" * 70)
print("STEP 4: Fit Mode Shapes without Proportional Assumption")
print("-" * 70)

print("\nFitting ComplexModes using ONLY poles and amplitudes...")
print("(Mode shapes can be complex)")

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
    options={'verbose': 2, 'gtol': 1e-6, 'xtol': 1e-8}
)

print(f"\nOptimization complete")

modes_complex = model_complex.modes_
print(f"\nRecovered mode shapes (complex, non-proportional):")
print(modes_complex)

# Compare with true mode shapes
print(f"\nTrue mode shapes (for comparison):")
print(mode_shapes_true)

# --- Reconstruct M, C, K matrices ---
print("\n" + "-" * 70)
print("STEP 6: Reconstruct M, C, K from Recovered Mode Shapes")
print("-" * 70)

# Convert discrete poles back to continuous
roots_continuous = np.log(poles_discrete) / dt

print("\nReconstruction from RealModes (proportional):")
M_prop, C_prop, K_prop = ema.modal_to_system(modes_real, roots_continuous)

print(f"M (proportional) =")
print(M_prop)
print(f"\nC (proportional) =")
print(C_prop)
print(f"\nK (proportional) =")
print(K_prop)

print("\nReconstruction from ComplexModes (non-proportional):")
M_nonprop, C_nonprop, K_nonprop = ema.modal_to_system(
    modes_complex, roots_continuous
)

print(f"M (non-proportional) =")
print(M_nonprop)
print(f"\nC (non-proportional) =")
print(C_nonprop)
print(f"\nK (non-proportional) =")
print(K_nonprop)

# Compute relative errors
print("\n" + "-" * 70)
print("STEP 7: Compute Matrix Reconstruction Errors")
print("-" * 70)

M_error_prop = np.linalg.norm(M_prop - M_true) / np.linalg.norm(M_true)
C_error_prop = np.linalg.norm(C_prop - C_true) / np.linalg.norm(C_true)
K_error_prop = np.linalg.norm(K_prop - K_true) / np.linalg.norm(K_true)

M_error_nonprop = np.linalg.norm(M_nonprop - M_true) / np.linalg.norm(M_true)
C_error_nonprop = np.linalg.norm(C_nonprop - C_true) / np.linalg.norm(C_true)
K_error_nonprop = np.linalg.norm(K_nonprop - K_true) / np.linalg.norm(K_true)

print(f"\nProportional damping assumption (RealModes):")
print(f"  M error: {M_error_prop*100:.4f}%")
print(f"  C error: {C_error_prop*100:.4f}%")
print(f"  K error: {K_error_prop*100:.4f}%")

print(f"\nNon-proportional damping (ComplexModes):")
print(f"  M error: {M_error_nonprop*100:.4f}%")
print(f"  C error: {C_error_nonprop*100:.4f}%")
print(f"  K error: {K_error_nonprop*100:.4f}%")

print(f"\nExpected result: Both methods should have low errors on proportional system")

# --- Generate IRFs and FRFs for comparison ---
print("\n" + "-" * 70)
print("STEP 8: IRF and FRF Comparison")
print("-" * 70)

kernel_true = ema.Kernel(nat_freqs_true, amps_true)
irf_true = kernel_true(tt)

amps_prop = ema.mode_to_amps(modes_real, n_out, n_in)
kernel_prop = ema.Kernel(roots_continuous, amps_prop)
irf_prop = kernel_prop(tt)

amps_nonprop = ema.mode_to_amps(modes_complex, n_out, n_in)
kernel_nonprop = ema.Kernel(roots_continuous, amps_nonprop)
irf_nonprop = kernel_nonprop(tt)

freqs = np.fft.rfftfreq(ns, d=dt)
frf_true = np.fft.rfft(irf_true, axis=-1) * dt
frf_prop = np.fft.rfft(irf_prop, axis=-1) * dt
frf_nonprop = np.fft.rfft(irf_nonprop, axis=-1) * dt

coord_labels = ['Tool tip', 'TMD mass']
fig, axes = plt.subplots(2, 2, figsize=(12, 7), layout='constrained')

for i, label in enumerate(coord_labels):
    ax_irf = axes[i, 0]
    ax_frf = axes[i, 1]

    ax_irf.plot(tt * 1e3, irf_true[i, 0], 'k-', lw=1.5, label='True')
    ax_irf.plot(tt * 1e3, irf_prop[i, 0], 'r--', lw=1.2, label='RealModes')
    ax_irf.plot(tt * 1e3, irf_nonprop[i, 0], 'b-.', lw=1.2, label='ComplexModes')
    ax_irf.set(xlabel='Time (ms)', ylabel='IRF (m/s²/N)', title=f'IRF – {label}')
    ax_irf.legend(fontsize=8)

    ax_frf.semilogy(freqs, np.abs(frf_true[i, 0]), 'k-', lw=1.5, label='True')
    ax_frf.semilogy(freqs, np.abs(frf_prop[i, 0]), 'r--', lw=1.2, label='RealModes')
    ax_frf.semilogy(freqs, np.abs(frf_nonprop[i, 0]), 'b-.', lw=1.2, label='ComplexModes')
    ax_frf.set(
        xlabel='Frequency (Hz)', ylabel='|FRF| (m/s²/N)',
        title=f'FRF – {label}', xlim=(0, FS / 2),
    )
    ax_frf.legend(fontsize=8)

out_path = IMAGES_DIR / 'prop_baseline_comparison.jpg'
fig.savefig(out_path, dpi=300)
print(f"  Saved to: {out_path}")
plt.show()


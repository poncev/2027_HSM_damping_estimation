"""
FRF comparison: proportional vs non-proportional damping assumption.

Uses the true TMD system (non-proportional) from system_params.py.
Fits mode shapes with RealModes (proportional) and ComplexModes (non-proportional),
then compares IRFs and FRFs. ComplexModes should match the true system; RealModes
shows the error introduced by the proportional damping assumption.
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from indar import ema
from system_params import SYSTEM_TRUE, COORD_LABELS, FS, DURATION

IMAGES_DIR = Path(__file__).parent.parent.parent / 'images'
IMAGES_DIR.mkdir(exist_ok=True)
DATA_DIR = Path(__file__).parent / 'data'
DATA_DIR.mkdir(exist_ok=True)

print("=" * 70)
print("FRF COMPARISON: PROPORTIONAL VS NON-PROPORTIONAL DAMPING")
print("=" * 70)

M_true, C_true, K_true = SYSTEM_TRUE
dt = 1.0 / FS
ns = int(DURATION * 1e-3 * FS)
tt = np.arange(ns) * dt

n_out = M_true.shape[0]
n_in = 1

# --- STEP 1: True modal parameters from system matrices ---
print("\n" + "-" * 70)
print("STEP 1: Compute True Modal Parameters")
print("-" * 70)

mode_shapes_true, nat_freqs_true = ema.system_to_modal(M_true, C_true, K_true)
amps_true = ema.mode_to_amps(mode_shapes_true, n_out, n_in)

for i, lam in enumerate(nat_freqs_true):
    fn = np.abs(np.imag(lam)) / (2 * np.pi)
    zeta = -np.real(lam) / np.abs(lam)
    print(f"  Mode {i+1}: f = {fn:.2f} Hz, zeta = {zeta:.6f}")

# --- STEP 2: Verify non-proportionality ---
print("\n" + "-" * 70)
print("STEP 2: Verify Non-Proportional Damping")
print("-" * 70)

mode_phases = np.angle(mode_shapes_true)
phase_diff = np.abs(mode_phases[0, :] - mode_phases[1, :])
phase_diff = np.minimum(phase_diff, 2 * np.pi - phase_diff)
is_proportional = np.all(
    np.isclose(phase_diff, 0.0, atol=0.01) | np.isclose(phase_diff, np.pi, atol=0.01)
)
print(f"  Phase differences: {np.rad2deg(phase_diff)} deg")
print(f"  System is {'PROPORTIONAL' if is_proportional else 'NON-PROPORTIONAL'}")

# --- STEP 3: Fit RealModes (proportional assumption) ---
print("\n" + "-" * 70)
print("STEP 3: Fit RealModes (proportional assumption)")
print("-" * 70)

poles_discrete = np.exp(nat_freqs_true * dt)

model_real = ema.RealModes(
    poles=poles_discrete,
    amps=amps_true,
    fs=FS,
    ns=ns,
    response='a',
)
model_real.fit(options_ncg={'disp': 2, 'gtol': 1e-6})
print(f"  Success: {model_real.success_}")
modes_real = model_real.modes_

# --- STEP 4: Fit ComplexModes (non-proportional) ---
print("\n" + "-" * 70)
print("STEP 4: Fit ComplexModes (non-proportional)")
print("-" * 70)

model_complex = ema.ComplexModes(
    poles=poles_discrete,
    coords=np.arange(n_out),
    amps=amps_true,
    fs=FS,
    ns=ns,
    response='a',
)
model_complex.fit(
    x0=modes_real,
    maxiter=100,
    options={'verbose': 2, 'gtol': 1e-6, 'xtol': 1e-8},
)
print("  Optimization complete")
modes_complex = model_complex.modes_

# --- STEP 5: Reconstruct M, C, K ---
print("\n" + "-" * 70)
print("STEP 5: Reconstruct M, C, K from Recovered Mode Shapes")
print("-" * 70)

roots_continuous = np.log(poles_discrete) / dt

M_prop, C_prop, K_prop = ema.modal_to_system(modes_real, roots_continuous)
M_nonprop, C_nonprop, K_nonprop = ema.modal_to_system(modes_complex, roots_continuous)

# --- STEP 6: Matrix reconstruction errors ---
print("\n" + "-" * 70)
print("STEP 6: Matrix Reconstruction Errors")
print("-" * 70)

for label, M_, C_, K_ in [
    ('RealModes (proportional)', M_prop, C_prop, K_prop),
    ('ComplexModes (non-prop) ', M_nonprop, C_nonprop, K_nonprop),
]:
    eM = np.linalg.norm(M_ - M_true) / np.linalg.norm(M_true)
    eC = np.linalg.norm(C_ - C_true) / np.linalg.norm(C_true)
    eK = np.linalg.norm(K_ - K_true) / np.linalg.norm(K_true)
    print(f"\n  {label}:  M={eM*100:.4f}%  C={eC*100:.4f}%  K={eK*100:.4f}%")

# Save fitted matrices for use in downstream scripts
out_data = DATA_DIR / 'fitted_systems.npz'
np.savez(
    out_data,
    M_prop=M_prop, C_prop=C_prop, K_prop=K_prop,
    M_nonprop=M_nonprop, C_nonprop=C_nonprop, K_nonprop=K_nonprop,
)
print(f"\n  Matrices saved to: {out_data}")

# --- STEP 7: IRF and FRF comparison ---
print("\n" + "-" * 70)
print("STEP 7: IRF and FRF Comparison")
print("-" * 70)

# Longer signal for better FRF frequency resolution (not limited to measured length)
ns_frf = 16 * ns
tt_frf = np.arange(ns_frf) * dt

kernel_true = ema.Kernel(nat_freqs_true, amps_true)
irf_true = kernel_true(tt_frf)

amps_prop = ema.mode_to_amps(modes_real, n_out, n_in)
kernel_prop = ema.Kernel(roots_continuous, amps_prop)
irf_prop = kernel_prop(tt_frf)

amps_nonprop = ema.mode_to_amps(modes_complex, n_out, n_in)
kernel_nonprop = ema.Kernel(roots_continuous, amps_nonprop)
irf_nonprop = kernel_nonprop(tt_frf)

freqs = np.fft.rfftfreq(ns_frf, d=dt)
frf_true = np.fft.rfft(irf_true, axis=-1) * dt
frf_prop = np.fft.rfft(irf_prop, axis=-1) * dt
frf_nonprop = np.fft.rfft(irf_nonprop, axis=-1) * dt
# frequency resolution: df = FS / ns_frf

fig, axes = plt.subplots(2, 2, figsize=(12, 7), layout='constrained')

for i, label in enumerate(COORD_LABELS):
    ax_re = axes[i, 0]
    ax_im = axes[i, 1]

    ax_re.plot(freqs, np.real(frf_prop[i, 0]), 'b-', lw=1.5, label='RealModes (prop.)')
    ax_re.plot(freqs, np.real(frf_nonprop[i, 0]), 'r-', lw=1.5, label='ComplexModes (non-prop.)')
    ax_re.plot(freqs, np.real(frf_true[i, 0]), 'k--', lw=1.2, label='True')
    ax_re.set(
        xlabel='Frequency (Hz)', ylabel='Re[FRF] (m/s²/N)',
        title=f'Re[FRF] – {label}', xlim=(0, FS / 2),
    )
    ax_re.legend(fontsize=8)

    ax_im.plot(freqs, np.imag(frf_prop[i, 0]), 'b-', lw=1.5, label='RealModes (prop.)')
    ax_im.plot(freqs, np.imag(frf_nonprop[i, 0]), 'r-', lw=1.5, label='ComplexModes (non-prop.)')
    ax_im.plot(freqs, np.imag(frf_true[i, 0]), 'k--', lw=1.2, label='True')
    ax_im.set(
        xlabel='Frequency (Hz)', ylabel='Im[FRF] (m/s²/N)',
        title=f'Im[FRF] – {label}', xlim=(0, FS / 2),
    )
    ax_im.legend(fontsize=8)

out_path = IMAGES_DIR / 'nonprop_frf_comparison.jpg'
fig.savefig(out_path, dpi=300)
print(f"  Saved to: {out_path}")
plt.show()


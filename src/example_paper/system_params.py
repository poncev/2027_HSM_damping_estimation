"""
System parameters for boring bar + TMD example.
Based on Yang, Munoa & Altintas (2010) and Den Hartog optimal tuning.
"""
# %%
import numpy as np

# %%
# --- Primary structure (turning) ---
m1 = 15.2         # kg      modal mass
fn1 = 315.0      # Hz      natural frequency (bare tool, no TMD)
zeta1 = 0.0276    # —       structural damping ratio
wn1 = 2 * np.pi * fn1   # rad/s
k1 = m1 * wn1**2         # N/m 
c1 = 2 * zeta1 * m1 * wn1  # N·s/m

# --- Den Hartog optimal TMD (mass ratio mu = 0.05) ---
mu = 0.05
m2 = mu * m1                                          # kg
f_opt = 1.0 / (1.0 + mu)                              # optimal frequency ratio
zeta2_opt = np.sqrt(3 * mu / (8 * (1.0 + mu)**3))    # optimal damping ratio
wn2 = f_opt * wn1
k2 = m2 * wn2**2
c2 = 2 * zeta2_opt * m2 * wn2

# --- Assembled system matrices ---
M = np.array([
    [m1,  0.0],
    [0.0, m2]
])

C = np.array([
    [c1 + c2, -c2],
    [-c2,      c2]
])

K = np.array([
    [k1 + k2, -k2],
    [-k2,      k2]
])

# System as list [M, C, K]
SYSTEM_TRUE = [M, C, K]

# --- Cutting force coefficient (Inconel 718) ---
Kn = 1.544e9  # N/m²
feed = 0.1  # mm/rev

# --- Measurement parameters ---
FS = 2048        # Hz - sampling frequency
DURATION = 50.0          # ms - measurement duration

# --- Coordinate labels ---
COORD_LABELS = ['Tool tip', 'TMD mass']


# %%
if __name__ == '__main__':
    import matplotlib.pyplot as plt
    from indar import ema

    M_, C_, K_ = SYSTEM_TRUE
    dt = 1.0 / FS
    ns = int(DURATION * 1e-3 * FS)
    tt = np.arange(ns) * dt

    mode_shapes, nat_freqs = ema.system_to_modal(M_, C_, K_)
    amps = ema.mode_to_amps(mode_shapes, n_out=2, n_in=1)

    kernel = ema.Kernel(nat_freqs, amps)
    irf = kernel(tt)  # shape (n_out, n_in, ns)

    freqs = np.fft.rfftfreq(ns, d=dt)
    frf = np.fft.rfft(irf, axis=-1) * dt  # FRF = FFT × dt

    fig, axes = plt.subplots(2, 1, figsize=(8, 6), layout='constrained')
    for i, label in enumerate(COORD_LABELS):
        axes[0].plot(tt * 1e3, irf[i, 0], label=label)
        axes[1].semilogy(freqs, np.abs(frf[i, 0]), label=label)

    axes[0].set(xlabel='Time (ms)', ylabel='IRF (m/s²/N)', title='Impulse Response')
    axes[0].legend()
    axes[1].set(
        xlabel='Frequency (Hz)', ylabel='|FRF| (m/s²/N)',
        title='Frequency Response', xlim=(0, FS / 2),
    )
    axes[1].legend()
    plt.show()

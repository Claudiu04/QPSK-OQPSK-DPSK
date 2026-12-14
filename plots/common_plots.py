"""Graficele comune tuturor modulațiilor (Partea 4).

Fiecare funcție primește `modems`: dict nume -> instanță de Modem (doar
modemurile funcționale; main.py le filtrează) și calea fișierului PNG.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.signal import welch  # noqa: E402

import config  # noqa: E402
from channel.channel import awgn  # noqa: E402
from sim.ber import MIN_RELIABLE_ERRORS  # noqa: E402
from sim.theory import has_theory, theory_ber  # noqa: E402

COLORS = {"QPSK": "#1f77b4", "OQPSK": "#ff7f0e", "DPSK": "#2ca02c", "DQPSK": "#d62728"}
MARKERS = {"QPSK": "o", "OQPSK": "s", "DPSK": "^", "DQPSK": "D"}


def _color(name):
    return COLORS.get(name, None)


def _save(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_ber(results, path, ebn0_db=config.EBN0_DB):
    """BER vs Eb/N0: simulare (markere) peste teorie (linii), toate pe același grafic.

    results: dict nume -> (ber, erori) ; puncte cu < MIN_RELIABLE_ERRORS erori
    apar cu marker gol, puncte cu 0 erori nu apar deloc.
    """
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    fine = np.linspace(min(ebn0_db), max(ebn0_db), 201)

    drawn_theory = {}
    for name in results:
        if not has_theory(name):
            continue
        curve = np.round(np.log10(theory_ber(name, fine[::20])), 6).tobytes()
        if curve in drawn_theory:        # QPSK și OQPSK au aceeași curbă
            drawn_theory[curve].append(name)
            continue
        drawn_theory[curve] = [name]
    for names in drawn_theory.values():
        ax.semilogy(fine, theory_ber(names[0], fine), "-", lw=1.3,
                    color=_color(names[0]), alpha=0.6,
                    label="teorie " + " = ".join(names))

    for name, (ber, errs) in results.items():
        ber = np.asarray(ber, float)
        errs = np.asarray(errs)
        ok = errs >= MIN_RELIABLE_ERRORS
        weak = (errs > 0) & ~ok
        c, m = _color(name), MARKERS.get(name, "x")
        ax.semilogy(np.asarray(ebn0_db)[ok], ber[ok], m, ms=7, color=c,
                    mfc=c, ls="none", label=f"simulat {name}")
        if weak.any():
            ax.semilogy(np.asarray(ebn0_db)[weak], ber[weak], m, ms=7, color=c,
                        mfc="none", ls="none")
    ax.set_xlabel("$E_b/N_0$ [dB]")
    ax.set_ylabel("BER")
    ax.set_title("BER vs $E_b/N_0$ – simulare Monte Carlo vs teorie (AWGN)")
    ax.grid(True, which="both", ls=":", alpha=0.6)
    ax.set_ylim(bottom=1e-7, top=0.5)
    ax.legend(loc="lower left", fontsize=9)
    ax.text(0.99, 0.99, f"marker gol: < {MIN_RELIABLE_ERRORS} erori (nesigur)",
            transform=ax.transAxes, ha="right", va="top", fontsize=8, color="gray")
    return _save(fig, path)


def plot_constellations(modems, path, ebn0_list=(2, 6, 10), n_bits=4000, seed=config.SEED):
    """Constelațiile după filtrul adaptat, la 3 valori Eb/N0, pentru fiecare modem."""
    rng = np.random.default_rng(seed)
    rows = len(modems)
    fig, axes = plt.subplots(rows, len(ebn0_list), figsize=(3.2 * len(ebn0_list), 3.2 * rows),
                             squeeze=False)
    for r, (name, modem) in enumerate(modems.items()):
        n = n_bits - n_bits % modem.bits_per_symbol
        bits = rng.integers(0, 2, n, dtype=np.uint8)
        tx = modem.modulate(bits)
        for c, ebn0 in enumerate(ebn0_list):
            z = modem.rx_samples(awgn(tx, ebn0, n, rng), n)
            ax = axes[r, c]
            ax.plot(z.real, z.imag, ".", ms=2, alpha=0.4, color=_color(name))
            ax.axhline(0, color="k", lw=0.5)
            ax.axvline(0, color="k", lw=0.5)
            lim = 1.1 * np.max(np.abs(np.concatenate([z.real, z.imag])))
            ax.set_xlim(-lim, lim)
            ax.set_ylim(-lim, lim)
            ax.set_aspect("equal")
            ax.set_title(f"{name}, $E_b/N_0$ = {ebn0} dB", fontsize=10)
            ax.set_xlabel("I")
            ax.set_ylabel("Q")
    return _save(fig, path)


def plot_iq_time(modems, path, n_symbols=16, seed=config.SEED):
    """Semnalele I(t) și Q(t) la ieșirea emițătorului, pentru aceeași secvență de biți."""
    rng = np.random.default_rng(seed)
    bits = rng.integers(0, 2, 2 * (n_symbols + 16), dtype=np.uint8)
    fig, axes = plt.subplots(len(modems), 1, figsize=(10, 2.4 * len(modems)),
                             sharex=True, squeeze=False)
    for ax, (name, modem) in zip(axes[:, 0], modems.items()):
        n = len(bits) - len(bits) % modem.bits_per_symbol
        s = modem.modulate(bits[:n])
        t = np.arange(len(s)) / modem.sps
        sel = t <= n_symbols
        ax.plot(t[sel], s.real[sel], color="#1f77b4", lw=1.2, label="I(t)")
        ax.plot(t[sel], s.imag[sel], color="#d62728", lw=1.2, label="Q(t)")
        ax.set_ylabel(name)
        ax.grid(True, ls=":", alpha=0.6)
        ax.legend(loc="upper right", fontsize=8)
    axes[-1, 0].set_xlabel("t / T (perioade de simbol, inclusiv întârzierea filtrului)")
    fig.suptitle("Componentele I și Q ale semnalului emis")
    return _save(fig, path)


def plot_psd(modems, path, n_bits=200_000, seed=config.SEED):
    """PSD comparativ (Welch), cu frecvența normată la debitul binar Rb."""
    rng = np.random.default_rng(seed)
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, modem in modems.items():
        n = n_bits - n_bits % modem.bits_per_symbol
        s = modem.modulate(rng.integers(0, 2, n, dtype=np.uint8))
        # fs = sps (Rs = 1)  ->  f / Rb = f / bits_per_symbol
        f, p = welch(s, fs=modem.sps, nperseg=2048, detrend=False,
                     return_onesided=False)
        order = np.argsort(f)
        f, p = f[order] / modem.bits_per_symbol, p[order]
        ax.plot(f, 10 * np.log10(p / p.max() + 1e-15), label=name, color=_color(name), lw=1.3)
    ax.set_xlim(-2, 2)
    ax.set_ylim(-60, 3)
    ax.set_xlabel("$f / R_b$")
    ax.set_ylabel("PSD normată [dB]")
    ax.set_title(f"Densitatea spectrală de putere (puls {config.PULSE}, β = {config.ROLLOFF})")
    ax.grid(True, ls=":", alpha=0.6)
    ax.legend()
    return _save(fig, path)

"""Analizele specifice Partii 1 (QPSK + filtrul RRC). PROPRIETAR: Student 1.

Genereaza in out_dir:
  qpsk_ochi.png               - diagrama ochi pe I: rect, RRC fara filtru adaptat, RRC cu filtru adaptat
  qpsk_psd.png                - spectrul semnalului: rect vs RRC cu beta = 0.2 / 0.35 / 0.5
  qpsk_gray_vs_natural.png    - bonus: BER cu mapare Gray vs mapare binara naturala

Primele doua figuri depind doar de codul Partii 1, deci merg imediat.
A treia are nevoie de canal (P4); pana atunci e sarita, iar run() semnaleaza
NotImplementedError la final, ca main.py sa o raporteze ca neterminata.

Rulare separata (din radacina repo-ului):  python -m analysis.qpsk_analysis
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import welch

import config
from common import dsp
from modems.qpsk import QPSKModem

C_RECT = "#f47230"                                  # portocaliu
C_RRC_RAMP = ["#6aabf1", "#257de0", "#0f4a96"]      # beta 0.2 -> 0.5
C_GRAY = "#257de0"
C_NATURAL = "#f47230"
C_TEORIE = "#6b6b6b"
C_GRID = "#e4e4e4"
BETAS = [0.2, 0.35, 0.5]
MIN_ERORI_AFISATE = 10


def _stil(ax, titlu, xlabel, ylabel):
    ax.set_title(titlu, fontsize=11, loc="left")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, color=C_GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def _salveaza(fig, out_dir, nume):
    path = out_dir / nume
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _taps_rect(sps=config.SPS):
    h = np.ones(sps)
    return h / np.sqrt(np.sum(h ** 2))


def _formeaza(simboluri, h, sps=config.SPS):
    """Supraesantionare + filtrare cu un filtru dat explicit (independent de config.PULSE)."""
    up = np.zeros(len(simboluri) * sps, dtype=complex)
    up[::sps] = simboluri
    return np.convolve(up, h)


def _simboluri_aleatoare(n_simboluri, seed=config.SEED):
    b = np.random.default_rng(seed).integers(0, 2, 2 * n_simboluri, dtype=np.uint8)
    return QPSKModem().map_bits(b)


# ----------------------------------------------------------------------------- 1
def fig_ochi(out_dir, n_simboluri=400):
    """Ochiul se deschide complet doar unde pulsul total e Nyquist (ISI zero la momentele de decizie)."""
    sps = config.SPS
    s = _simboluri_aleatoare(n_simboluri)
    h_rrc, h_rect = dsp.rrc_taps(sps), _taps_rect(sps)
    cazuri = [
        ("Rect + filtru adaptat", np.convolve(_formeaza(s, h_rect), h_rect[::-1]), len(h_rect) - 1),
        ("RRC fără filtru adaptat", _formeaza(s, h_rrc), (len(h_rrc) - 1) // 2),
        ("RRC + filtru adaptat", np.convolve(_formeaza(s, h_rrc), h_rrc[::-1]), len(h_rrc) - 1),
    ]
    t = np.arange(-sps, sps + 1) / sps               # fereastra de 2 simboluri, decizia la t = 0
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.6))
    for ax, (titlu, y, intarziere) in zip(axs, cazuri):
        for k in range(config.SPAN, n_simboluri - config.SPAN):   # fara capetele tranzitorii
            c = intarziere + k * sps
            ax.plot(t, y[c - sps: c + sps + 1].real, color=C_GRAY, linewidth=0.6, alpha=0.25)
        ax.axvline(0, color=C_TEORIE, linewidth=0.8, linestyle=":")
        _stil(ax, titlu, "timp [simboluri]", "amplitudine I")
    fig.suptitle("Diagrama ochi pe componenta I, fără zgomot", fontsize=12)
    return _salveaza(fig, out_dir, "qpsk_ochi.png")


# ----------------------------------------------------------------------------- 2
def _psd_db(x, sps=config.SPS):
    f, p = welch(x, fs=sps, nperseg=1024, return_onesided=False)   # fs = sps -> frecventa in Rs
    f, p = np.fft.fftshift(f), np.fft.fftshift(p)
    return f, 10 * np.log10(p / p.max())


def fig_psd(out_dir, n_simboluri=20_000):
    """Cu RRC, spectrul se termina la (1 + beta) * Rs / 2; cu rect, lobii laterali scad lent."""
    s = _simboluri_aleatoare(n_simboluri)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    f, p = _psd_db(_formeaza(s, _taps_rect()))
    ax.plot(f, p, color=C_RECT, linewidth=1.5, label="rect")
    for beta, culoare in zip(BETAS, C_RRC_RAMP):
        f, p = _psd_db(_formeaza(s, dsp.rrc_taps(config.SPS, beta)))
        ax.plot(f, p, color=culoare, linewidth=2, label=f"RRC, β = {beta}")
        ax.axvline((1 + beta) / 2, color=culoare, linewidth=0.8, linestyle=":")
    ax.set_xlim(0, 2)
    ax.set_ylim(-70, 3)
    ax.text(0.99, 0.97, "linii punctate: (1 + β) · Rs / 2", transform=ax.transAxes,
            ha="right", va="top", fontsize=8, color=C_TEORIE)
    _stil(ax, "Densitatea spectrală de putere QPSK", "frecvență [f / Rs]", "PSD [dB]")
    ax.legend(frameon=False, loc="lower left")
    return _salveaza(fig, out_dir, "qpsk_psd.png")


# ----------------------------------------------------------------------------- 3
# Maparea naturala: perechea de biti citita ca numar 0..3 -> faza 45 + 90 * numar.
# Ordinea in jurul cercului devine 00, 01, 10, 11: intre 01 si 10 (si intre 11 si 00)
# difera AMBII biti, deci o eroare de simbol spre acel vecin strica 2 biti.
def _mapare_naturala(bits):
    b = np.asarray(bits).astype(int).reshape(-1, 2)
    idx = 2 * b[:, 0] + b[:, 1]
    return np.exp(1j * np.deg2rad(45 + 90 * idx))


def _demapare_naturala(z):
    idx = (np.floor(np.rad2deg(np.angle(z)) % 360 / 90)).astype(int)   # cadranul 0..3
    return np.column_stack([idx >> 1, idx & 1]).astype(np.uint8).ravel()


def _ber_mapare(mapare, demapare, ebn0_db, rng, n_bits):
    from channel import channel                       # P4: importat aici, ca figurile 1-2 sa mearga fara el
    b = rng.integers(0, 2, n_bits, dtype=np.uint8)
    tx = dsp.tx_filter(mapare(b))
    y = dsp.matched_filter(channel.awgn(tx, ebn0_db, n_bits, rng))
    z = y[dsp.total_delay() + np.arange(n_bits // 2) * config.SPS]
    erori = int(np.sum(demapare(z) != b))
    return erori / n_bits if erori >= MIN_ERORI_AFISATE else np.nan


def fig_gray_vs_natural(out_dir, n_bits=1_000_000):
    from sim.theory import theory_ber                 # P4
    m = QPSKModem()
    eb = config.EBN0_DB
    gray_demap = lambda z: np.column_stack([z.real < 0, z.imag < 0]).astype(np.uint8).ravel()
    rng = np.random.default_rng(config.SEED)
    ber_gray = [_ber_mapare(m.map_bits, gray_demap, e, rng, n_bits) for e in eb]
    rng = np.random.default_rng(config.SEED)
    ber_nat = [_ber_mapare(_mapare_naturala, _demapare_naturala, e, rng, n_bits) for e in eb]

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.semilogy(eb, theory_ber("QPSK", eb), "--", color=C_TEORIE, linewidth=1.5, label="teoretic (Gray)")
    ax.semilogy(eb, ber_gray, "-o", color=C_GRAY, linewidth=2, markersize=5, label="Gray, simulat")
    ax.semilogy(eb, ber_nat, "-s", color=C_NATURAL, linewidth=2, markersize=5, label="naturală, simulat")
    # raportul se citeste unde sunt multe erori (0-6 dB); la SNR mare e prea zgomotos
    raport = np.array(ber_nat) / np.array(ber_gray)
    raport_mediu = np.nanmean(raport[np.asarray(eb) <= 6])
    ax.text(0.02, 0.03, f"BER natural / BER Gray, medie 0–6 dB: {raport_mediu:.2f} (teoretic 1.5)",
            transform=ax.transAxes, fontsize=8, color=C_TEORIE)
    _stil(ax, "BER QPSK: mapare Gray vs mapare naturală", "Eb/N0 [dB]", "BER")
    ax.legend(frameon=False)
    return _salveaza(fig, out_dir, "qpsk_gray_vs_natural.png")


# -----------------------------------------------------------------------------
def run(out_dir):
    """out_dir: pathlib.Path. Apelata automat de main.py."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sarite = []
    for f in (fig_ochi, fig_psd, fig_gray_vs_natural):
        try:
            print(f"  [QPSK] {f(out_dir).name}")
        except NotImplementedError:
            sarite.append(f.__name__)
            print(f"  [QPSK] {f.__name__} sarita: depinde de o parte neterminata (canal / teorie)")
    if sarite:
        raise NotImplementedError(f"figuri sarite: {', '.join(sarite)}")


if __name__ == "__main__":
    run(Path(config.RESULTS_DIR))

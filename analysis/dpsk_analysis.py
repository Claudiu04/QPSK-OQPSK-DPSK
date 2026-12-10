"""Analizele specifice Partii 3 (DPSK). PROPRIETAR: Student 3.

Genereaza in out_dir:
  dpsk_constelatie_offset.png  - de ce rotatia de faza nu conteaza: r_k rotit vs z_k
  dpsk_ber_vs_faza.png         - BER vs offset constant de faza, QPSK vs DPSK
  dpsk_offset_frecventa.png    - BER vs Eb/N0 cu offset de frecventa, QPSK vs DPSK
  dpsk_penalizare.png          - cat costa DPSK fata de QPSK coerent (dB la BER 1e-5)

Depinde de: QPSK (P1), channel + sim (P4). Pana le urca ei, run() da NotImplementedError,
iar main.py o raporteaza ca "neimplementat".

Rulare separata (din radacina repo-ului):  python -m analysis.dpsk_analysis
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq

import config
from channel import channel
from modems.dpsk import DPSKModem
from modems.qpsk import QPSKModem
from sim.ber import ber_point
from sim.theory import theory_ber

# culori fixe pe modulatie, aceleasi in toate figurile
C_DPSK = "#257de0"     # albastru
C_QPSK = "#f47230"     # portocaliu
C_DPSK_RAMP = ["#6aabf1", "#257de0", "#0f4a96"]   # deriva mica -> mare
C_TEORIE = "#6b6b6b"
C_GRID = "#e4e4e4"

MIN_ERORI_AFISATE = 10   # sub atatea erori, un punct BER e prea zgomotos ca sa-l desenam


def _stil(ax, titlu, xlabel, ylabel):
    ax.set_title(titlu, fontsize=11, loc="left")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, which="major", color=C_GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def _salveaza(fig, out_dir, nume):
    path = out_dir / nume
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


# ----------------------------------------------------------------------------- 1
def fig_constelatie(out_dir, phi_deg=30, ebn0_db=10, n_bits=2000):
    """Stanga: r_k e rotit cu phi. Dreapta: z_k = r_k*conj(r_{k-1}) revine pe axa reala."""
    m = DPSKModem()
    rng = np.random.default_rng(config.SEED)
    b = rng.integers(0, 2, n_bits, dtype=np.uint8)
    rx = channel.awgn(channel.phase_offset(m.modulate(b), phi_deg), ebn0_db, n_bits, rng)
    r = m.rx_samples(rx, n_bits)
    z = r[1:] * np.conj(r[:-1])

    fig, axs = plt.subplots(1, 2, figsize=(8, 4))
    for ax, pts, titlu in [
        (axs[0], r, f"Simbolurile r_k (rotite cu {phi_deg}°)"),
        (axs[1], z, "Produsul z_k = r_k · conj(r_k-1)"),
    ]:
        ax.scatter(pts.real, pts.imag, s=6, color=C_DPSK, alpha=0.5, linewidths=0)
        ax.axhline(0, color=C_TEORIE, linewidth=0.8)
        ax.axvline(0, color=C_TEORIE, linewidth=0.8)
        lim = 1.1 * np.max(np.abs(pts))
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_aspect("equal")
        _stil(ax, titlu, "I", "Q")
    axs[1].text(0.02, 0.02, "decizie: Re(z) < 0 -> bit 1", transform=axs[1].transAxes, fontsize=9)
    fig.suptitle(f"DPSK cu offset de fază {phi_deg}°, Eb/N0 = {ebn0_db} dB", fontsize=12)
    return _salveaza(fig, out_dir, "dpsk_constelatie_offset.png")


# ----------------------------------------------------------------------------- 2
def fig_ber_vs_faza(out_dir, ebn0_db=8):
    """BER vs offset constant de faza: QPSK coerent cade, DPSK nu se misca."""
    faze = np.arange(0, 181, 15)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for modem, culoare in [(QPSKModem(), C_QPSK), (DPSKModem(), C_DPSK)]:
        ber = [ber_point(modem, ebn0_db, phase_deg=p, rng=np.random.default_rng(config.SEED))
               for p in faze]
        ax.semilogy(faze, ber, "-o", color=culoare, linewidth=2, markersize=5, label=modem.name)
    ax.axhline(0.5, color=C_TEORIE, linewidth=1, linestyle=":")
    ax.text(2, 0.56, "0.5 = ca și cum ai ghici", va="bottom", fontsize=8, color=C_TEORIE)
    ax.set_xticks(faze[::2])
    _stil(ax, f"BER vs offset constant de fază, Eb/N0 = {ebn0_db} dB",
          "offset de fază [grade]", "BER")
    ax.legend(frameon=False)
    return _salveaza(fig, out_dir, "dpsk_ber_vs_faza.png")


# ----------------------------------------------------------------------------- 3
def _ber_cu_frecventa(modem, ebn0_db, deriva_deg_pe_simbol, rng, n_bits=config.N_BITS):
    """BER cu offset de frecventa: faza creste cu `deriva_deg_pe_simbol` la fiecare simbol."""
    f_norm = deriva_deg_pe_simbol / 360 / modem.sps     # rotatie pe esantion
    b = rng.integers(0, 2, n_bits, dtype=np.uint8)
    rx = channel.awgn(channel.freq_offset(modem.modulate(b), f_norm), ebn0_db, n_bits, rng)
    erori = int(np.sum(modem.demodulate(rx, n_bits) != b))
    return erori / n_bits if erori >= MIN_ERORI_AFISATE else np.nan


def fig_offset_frecventa(out_dir):
    """DPSK suporta o deriva mica de faza de la simbol la simbol; QPSK fara recuperare de purtatoare nu."""
    eb = config.EBN0_DB
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.semilogy(eb, theory_ber("DPSK", eb), "--", color=C_TEORIE, linewidth=1.5,
                label="DPSK teoretic, fără offset")
    for deriva, culoare in zip([0, 15, 30], C_DPSK_RAMP):
        rng = np.random.default_rng(config.SEED)
        ber = [_ber_cu_frecventa(DPSKModem(), e, deriva, rng) for e in eb]
        ax.semilogy(eb, ber, "-o", color=culoare, linewidth=2, markersize=5,
                    label=f"DPSK, derivă {deriva}°/simbol")
    rng = np.random.default_rng(config.SEED)
    ber = [_ber_cu_frecventa(QPSKModem(), e, 1, rng) for e in eb]
    ax.semilogy(eb, ber, "-s", color=C_QPSK, linewidth=2, markersize=5,
                label="QPSK, derivă 1°/simbol")
    _stil(ax, "BER vs Eb/N0 cu offset de frecvență", "Eb/N0 [dB]", "BER")
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    ax.text(0.99, 0.86, f"puncte cu < {MIN_ERORI_AFISATE} erori omise",
            transform=ax.transAxes, ha="right", va="top", fontsize=8, color=C_TEORIE)
    return _salveaza(fig, out_dir, "dpsk_offset_frecventa.png")


# ----------------------------------------------------------------------------- 4
def penalizare_db(ber_tinta=1e-5):
    """Diferenta de Eb/N0 [dB] dintre DPSK si QPSK la acelasi BER, din formulele teoretice."""
    def eb_pentru(nume):
        return brentq(lambda e: float(theory_ber(nume, e)) - ber_tinta, 0, 20)
    e_qpsk, e_dpsk = eb_pentru("QPSK"), eb_pentru("DPSK")
    return e_qpsk, e_dpsk, e_dpsk - e_qpsk


def fig_penalizare(out_dir, ber_tinta=1e-5):
    eb_fin = np.linspace(0, 12, 200)
    e_qpsk, e_dpsk, dif = penalizare_db(ber_tinta)
    rng = np.random.default_rng(config.SEED)
    ber_sim = [ber_point(DPSKModem(), e, rng=rng) for e in config.EBN0_DB]

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.semilogy(eb_fin, theory_ber("QPSK", eb_fin), color=C_QPSK, linewidth=2,
                label="QPSK / OQPSK teoretic")
    ax.semilogy(eb_fin, theory_ber("DPSK", eb_fin), color=C_DPSK, linewidth=2,
                label="DPSK teoretic")
    ax.semilogy(config.EBN0_DB, ber_sim, "o", color=C_DPSK, markersize=6,
                markeredgecolor="white", label="DPSK simulat")
    ax.annotate("", xy=(e_dpsk, ber_tinta), xytext=(e_qpsk, ber_tinta),
                arrowprops=dict(arrowstyle="<->", color="black", linewidth=1))
    ax.text(e_qpsk - 0.2, ber_tinta, f"{dif:.2f} dB", ha="right", va="center", fontsize=9)
    ax.set_ylim(1e-6, 0.5)
    _stil(ax, f"Penalizarea DPSK față de QPSK coerent la BER = {ber_tinta:g}",
          "Eb/N0 [dB]", "BER")
    ax.legend(frameon=False)
    return _salveaza(fig, out_dir, "dpsk_penalizare.png")


# -----------------------------------------------------------------------------
def run(out_dir):
    """out_dir: pathlib.Path. Apelata automat de main.py."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in (fig_constelatie, fig_ber_vs_faza, fig_offset_frecventa, fig_penalizare):
        print(f"  [DPSK] {f(out_dir).name}")
    e_qpsk, e_dpsk, dif = penalizare_db()
    print(f"  [DPSK] la BER 1e-5: QPSK {e_qpsk:.2f} dB, DPSK {e_dpsk:.2f} dB -> penalizare {dif:.2f} dB")


if __name__ == "__main__":
    run(Path(config.RESULTS_DIR))

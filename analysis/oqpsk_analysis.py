
"""Analizele specifice OQPSK.

Genereaza in out_dir:
  - oqpsk_iq.png: traiectoria filtrata in planul I-Q, QPSK vs OQPSK
  - oqpsk_envelope.png: anvelopa in timp si histograma, QPSK vs OQPSK
  - oqpsk_ber.png: BER OQPSK suprapus peste BER QPSK si peste teorie
  - oqpsk_amplificator.png: spectrul dupa un amplificator neliniar (spectral regrowth)

Rulare separata (din radacina repo-ului):  python -m analysis.oqpsk_analysis
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import welch

import config
from common import dsp
from modems.qpsk import QPSKModem
from modems.oqpsk import OQPSKModem


# Culori folosite in grafice
C_QPSK = "#257de0"
C_OQPSK = "#f47230"
C_GRID = "#e4e4e4"
C_TEORIE = "#6b6b6b"


def _stil(ax, titlu, xlabel, ylabel):
    """Stil comun pentru grafice."""
    ax.set_title(titlu, fontsize=11, loc="left")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, color=C_GRID, linewidth=0.8)
    ax.set_axisbelow(True)

    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def _salveaza(fig, out_dir, nume):
    """Salveaza figura PNG si inchide fereastra."""
    path = out_dir / nume
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _semnal_comparativ(n_simboluri=300):
    """Genereaza QPSK si OQPSK folosind aceiasi biti."""
    rng = np.random.default_rng(config.SEED)

    bits = rng.integers(
        0, 2, 2 * n_simboluri, dtype=np.uint8
    )

    qpsk = QPSKModem()
    oqpsk = OQPSKModem()

    x_qpsk = qpsk.modulate(bits)
    x_oqpsk = oqpsk.modulate(bits)

    return bits, x_qpsk, x_oqpsk


# ---------------------------------------------------------------------
# 1. TRAIECTORIA IN PLANUL I-Q
# ---------------------------------------------------------------------

def fig_traiectorie_iq(out_dir):
    """Compara traiectoriile semnalelor QPSK si OQPSK in planul I-Q."""

    _, x_qpsk, x_oqpsk = _semnal_comparativ(300)

    # Eliminam tranzitoriile de la inceput si sfarsit
    guard = len(dsp.pulse_taps(config.SPS))

    x_qpsk = x_qpsk[guard:-guard]
    x_oqpsk = x_oqpsk[guard:-guard]

    # Afisam doar o portiune pentru lizibilitate
    n = min(600, len(x_qpsk), len(x_oqpsk))

    fig, axs = plt.subplots(1, 2, figsize=(10, 4.2))

    axs[0].plot(
        x_qpsk[:n].real,
        x_qpsk[:n].imag,
        color=C_QPSK,
        linewidth=0.8
    )
    axs[0].scatter(
        x_qpsk[:n].real,
        x_qpsk[:n].imag,
        color=C_QPSK,
        s=5
    )

    axs[1].plot(
        x_oqpsk[:n].real,
        x_oqpsk[:n].imag,
        color=C_OQPSK,
        linewidth=0.8
    )
    axs[1].scatter(
        x_oqpsk[:n].real,
        x_oqpsk[:n].imag,
        color=C_OQPSK,
        s=5
    )

    _stil(
        axs[0],
        "Traiectoria QPSK",
        "Componenta I",
        "Componenta Q"
    )

    _stil(
        axs[1],
        "Traiectoria OQPSK",
        "Componenta I",
        "Componenta Q"
    )

    fig.suptitle(
        "Comparatia traiectoriilor QPSK si OQPSK",
        fontsize=12
    )

    return _salveaza(fig, out_dir, "oqpsk_iq.png")


# ---------------------------------------------------------------------
# 2. ANVELOPA SI HISTOGRAMA
# ---------------------------------------------------------------------

def fig_anvelopa(out_dir):
    """Compara anvelopa semnalelor QPSK si OQPSK."""

    _, x_qpsk, x_oqpsk = _semnal_comparativ(300)

    guard = len(dsp.pulse_taps(config.SPS))

    x_qpsk = x_qpsk[guard:-guard]
    x_oqpsk = x_oqpsk[guard:-guard]

    envelope_qpsk = np.abs(x_qpsk)
    envelope_oqpsk = np.abs(x_oqpsk)

    # Afisam o secventa scurta in timp
    n = min(300, len(envelope_qpsk), len(envelope_oqpsk))
    t = np.arange(n) / config.SPS

    fig, axs = plt.subplots(2, 2, figsize=(10, 6))

    # Anvelopa QPSK
    axs[0, 0].plot(
        t,
        envelope_qpsk[:n],
        color=C_QPSK,
        linewidth=1
    )

    _stil(
        axs[0, 0],
        "Anvelopa QPSK",
        "Timp [simboluri]",
        "|s(t)|"
    )

    # Anvelopa OQPSK
    axs[0, 1].plot(
        t,
        envelope_oqpsk[:n],
        color=C_OQPSK,
        linewidth=1
    )

    _stil(
        axs[0, 1],
        "Anvelopa OQPSK",
        "Timp [simboluri]",
        "|s(t)|"
    )

    # Histograma QPSK
    axs[1, 0].hist(
        envelope_qpsk,
        bins=50,
        density=True,
        color=C_QPSK,
        alpha=0.8
    )

    _stil(
        axs[1, 0],
        "Histograma anvelopei QPSK",
        "Amplitudine",
        "Densitate"
    )

    # Histograma OQPSK
    axs[1, 1].hist(
        envelope_oqpsk,
        bins=50,
        density=True,
        color=C_OQPSK,
        alpha=0.8
    )

    _stil(
        axs[1, 1],
        "Histograma anvelopei OQPSK",
        "Amplitudine",
        "Densitate"
    )

    fig.suptitle(
        "Comparatia anvelopelor QPSK si OQPSK",
        fontsize=12
    )

    return _salveaza(fig, out_dir, "oqpsk_envelope.png")


# ---------------------------------------------------------------------
# 3. COMPARATIE BER
# ---------------------------------------------------------------------


def _ber_point(modem, ebn0_db, rng):
    """Calculeaza BER folosind simulatorul comun al proiectului."""

    from sim.ber import ber_point

    return ber_point(
        modem,
        ebn0_db,
        rng=rng
    )


def fig_ber(out_dir):
    """Suprapune curbele BER pentru QPSK si OQPSK."""

    ebn0 = config.EBN0_DB

    ber_qpsk = []
    ber_oqpsk = []

    for eb in ebn0:
        rng_qpsk = np.random.default_rng(config.SEED)
        rng_oqpsk = np.random.default_rng(config.SEED)

        ber_qpsk.append(
            _ber_point(QPSKModem(), eb, rng_qpsk)
        )

        ber_oqpsk.append(
            _ber_point(OQPSKModem(), eb, rng_oqpsk)
        )

    from sim.theory import theory_ber

    fig, ax = plt.subplots(figsize=(6.4, 4.2))

    ax.semilogy(
        ebn0,
        theory_ber("QPSK", ebn0),
        "--",
        color=C_TEORIE,
        linewidth=1.5,
        label="teoretic (QPSK = OQPSK)"
    )

    ax.semilogy(
        ebn0,
        ber_qpsk,
        "-o",
        color=C_QPSK,
        linewidth=2,
        markersize=5,
        label="QPSK simulat"
    )

    ax.semilogy(
        ebn0,
        ber_oqpsk,
        "-s",
        color=C_OQPSK,
        linewidth=2,
        markersize=5,
        label="OQPSK simulat"
    )

    _stil(
        ax,
        "Comparatie BER: QPSK vs OQPSK",
        "Eb/N0 [dB]",
        "BER"
    )

    ax.legend(frameon=False)

    return _salveaza(fig, out_dir, "oqpsk_ber.png")


# ---------------------------------------------------------------------
# 4. AMPLIFICATOR NELINIAR (SPECTRAL REGROWTH)
# ---------------------------------------------------------------------
# Un amplificator de putere lucreaza eficient aproape de saturatie, unde nu mai
# e liniar: amplitudinile mari sunt comprimate, iar la saturatie puternica
# anvelopa devine aproape constanta (limitator). Variatiile anvelopei se
# transforma atunci in componente spectrale noi, in afara benzii (spectral
# regrowth), care deranjeaza canalele vecine.
#
# Modelul Rapp (amplificator cu stare solida), aplicat doar pe amplitudine:
#     |y| = |x| / (1 + (|x| / A_sat)^(2p))^(1 / (2p)),   faza ramane aceeasi
# A_sat mic fata de valoarea RMS a semnalului = amplificator puternic saturat.
# Limita A_sat -> 0 este limitatorul ideal: y = x / |x|.

def _rapp(x, a_sat, p=2):
    """Amplificator Rapp: comprima amplitudinea, pastreaza faza."""
    a = np.abs(x)
    return x / (1 + (a / a_sat) ** (2 * p)) ** (1 / (2 * p))


def _limitator(x):
    """Saturatie completa: anvelopa constanta, doar faza trece mai departe."""
    return x / np.maximum(np.abs(x), 1e-12)


def _psd_db(x):
    f, p = welch(x, fs=config.SPS, nperseg=1024, return_onesided=False)
    f, p = np.fft.fftshift(f), np.fft.fftshift(p)
    return f, 10 * np.log10(p / p.max())


def _putere_in_afara_benzii_db(x):
    """Puterea de peste 1.1 * (1 + beta) * Rs / 2, raportata la puterea totala [dB]."""
    f, p = welch(x, fs=config.SPS, nperseg=1024, return_onesided=False)
    margine = 1.1 * (1 + config.ROLLOFF) / 2
    return 10 * np.log10(p[np.abs(f) > margine].sum() / p.sum())


def fig_amplificator(out_dir, n_simboluri=20_000):
    """Spectrul QPSK vs OQPSK dupa un amplificator neliniar."""

    rng = np.random.default_rng(config.SEED)
    bits = rng.integers(0, 2, 2 * n_simboluri, dtype=np.uint8)

    guard = len(dsp.pulse_taps(config.SPS))
    x_qpsk = QPSKModem().modulate(bits)[guard:-guard]
    x_oqpsk = OQPSKModem().modulate(bits)[guard:-guard]

    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))

    # stanga: spectrul la saturatie completa
    f, p = _psd_db(x_qpsk)
    axs[0].plot(f, p, "--", color=C_TEORIE, linewidth=1.2, label="înainte de amplificator (ambele)")
    for x, culoare, nume in [(x_qpsk, C_QPSK, "QPSK"), (x_oqpsk, C_OQPSK, "OQPSK")]:
        f, p = _psd_db(_limitator(x))
        axs[0].plot(f, p, color=culoare, linewidth=1.6, label=f"{nume} după amplificator saturat")
    axs[0].set_xlim(0, 2)
    axs[0].set_ylim(-60, 3)
    _stil(axs[0], "Spectrul la saturație completă (limitator)",
          "frecvență [f / Rs]", "PSD [dB]")
    axs[0].legend(frameon=False, fontsize=8, loc="upper right")

    # dreapta: puterea in afara benzii in functie de saturatie
    nivele = np.array([2.0, 1.5, 1.0, 0.7, 0.5, 0.35, 0.25])
    rms = np.sqrt(np.mean(np.abs(x_qpsk) ** 2))
    for x, culoare, marker, nume in [(x_qpsk, C_QPSK, "o", "QPSK"), (x_oqpsk, C_OQPSK, "s", "OQPSK")]:
        oob = [_putere_in_afara_benzii_db(_rapp(x, k * rms)) for k in nivele]
        axs[1].plot(nivele, oob, "-" + marker, color=culoare, linewidth=2, markersize=5, label=nume)
    axs[1].invert_xaxis()
    axs[1].set_xscale("log")
    axs[1].set_xticks(nivele)
    axs[1].set_xticklabels([f"{k:g}" for k in nivele])
    axs[1].minorticks_off()
    _stil(axs[1], "Putere în afara benzii vs saturație",
          "A_sat / A_rms  (spre dreapta: mai saturat)", "putere în afara benzii [dB]")
    axs[1].legend(frameon=False)

    fig.suptitle("Amplificator neliniar: spectral regrowth QPSK vs OQPSK (dreapta: model Rapp, p = 2)", fontsize=12)
    return _salveaza(fig, out_dir, "oqpsk_amplificator.png")


# ---------------------------------------------------------------------
# FUNCTIA APELATA DE MAIN.PY
# ---------------------------------------------------------------------

def run(out_dir):
    """Genereaza toate analizele specifice OQPSK."""

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"  [OQPSK] {fig_traiectorie_iq(out_dir).name}")
    print(f"  [OQPSK] {fig_anvelopa(out_dir).name}")
    print(f"  [OQPSK] {fig_amplificator(out_dir).name}")

    try:
        print(f"  [OQPSK] {fig_ber(out_dir).name}")
    except NotImplementedError:
        print("  [OQPSK] BER sarit: canalul sau teoria nu sunt implementate.")


if __name__ == "__main__":
    run(Path(config.RESULTS_DIR))

"""Testele proprii ale Partii 1. PROPRIETAR: Student 1.

Loopback-ul, tipurile, energia si BER-ul sunt deja verificate in test_contract.py.
Aici sunt verificarile specifice: filtrul RRC si maparea Gray.
"""
import numpy as np
import pytest

import config
from common import dsp
from modems.qpsk import QPSKModem


# ----------------------------------------------------------------------- RRC
@pytest.mark.parametrize("beta", [0.2, 0.35, 0.5])
def test_rrc_energie_unitara_si_simetric(beta):
    h = dsp.rrc_taps(config.SPS, beta, config.SPAN)
    assert len(h) == config.SPAN * config.SPS + 1          # numar impar de coeficienti
    assert np.sum(h ** 2) == pytest.approx(1.0)
    assert np.allclose(h, h[::-1])                          # simetric fata de mijloc


@pytest.mark.parametrize("beta", [0.2, 0.35, 0.5])
def test_rrc_fara_valori_infinite(beta):
    """Punctele t = 0 si |t| = T/(4*beta) trebuie tratate separat (numitor 0)."""
    assert np.all(np.isfinite(dsp.rrc_taps(config.SPS, beta, config.SPAN)))


@pytest.mark.parametrize("beta", [0.2, 0.35, 0.5])
def test_rrc_plus_filtru_adaptat_da_isi_zero(beta):
    """RRC * RRC = raised-cosine: varf 1 in mijloc, ~0 la fiecare multiplu de T fata de varf."""
    h = dsp.rrc_taps(config.SPS, beta, config.SPAN)
    rc = np.convolve(h, h[::-1])
    mijloc = len(rc) // 2
    assert rc[mijloc] == pytest.approx(1.0)
    k = np.arange(1, config.SPAN)                           # 1..SPAN-1 simboluri distanta
    isi = np.abs(np.concatenate([rc[mijloc + k * config.SPS], rc[mijloc - k * config.SPS]]))
    # nu e 0 perfect, pentru ca filtrul e trunchiat la SPAN simboluri; la beta mic pulsul
    # scade mai lent, deci trunchierea taie mai mult din el (beta 0.2: ~2%, beta 0.5: <1%)
    assert isi.max() < 0.03


def _isi_maxim(beta, span):
    h = dsp.rrc_taps(config.SPS, beta, span)
    rc = np.convolve(h, h[::-1])
    mijloc = len(rc) // 2
    k = np.arange(1, span)
    return np.abs(rc[mijloc + k * config.SPS]).max()


def test_filtru_mai_lung_reduce_isi():
    """Daca trunchierea e cauza ISI-ului rezidual, un filtru de doua ori mai lung il reduce."""
    assert _isi_maxim(0.2, 2 * config.SPAN) < _isi_maxim(0.2, config.SPAN) / 2


def test_rect_inca_functioneaza(monkeypatch):
    """Pulsul dreptunghiular ramane disponibil cu config.PULSE = 'rect'."""
    monkeypatch.setattr(config, "PULSE", "rect")
    b = np.random.default_rng(1).integers(0, 2, 2000, dtype=np.uint8)
    m = QPSKModem()
    assert np.array_equal(m.demodulate(m.modulate(b), len(b)), b)


# ----------------------------------------------------------------------- Gray
def test_exemplu_calculat_de_mana():
    """00, 10, 11, 01 -> 45, 135, 225, 315 grade."""
    s = QPSKModem().map_bits(np.array([0, 0, 1, 0, 1, 1, 0, 1], dtype=np.uint8))
    assert np.allclose(np.rad2deg(np.angle(s)) % 360, [45, 135, 225, 315])


def test_mapare_gray_vecinii_difera_printr_un_bit():
    """Ordonate dupa faza, oricare doua simboluri vecine difera printr-un singur bit."""
    perechi = [(0, 0), (0, 1), (1, 0), (1, 1)]
    m = QPSKModem()
    faze = [np.angle(m.map_bits(np.array(p, dtype=np.uint8))[0]) % (2 * np.pi) for p in perechi]
    ordine = [perechi[i] for i in np.argsort(faze)]
    for a, b in zip(ordine, ordine[1:] + ordine[:1]):        # inclusiv ultimul cu primul
        assert sum(x != y for x, y in zip(a, b)) == 1

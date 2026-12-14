"""Testele specifice OQPSK.

Loopback-ul, tipurile, energia si BER-ul sunt deja verificate in test_contract.py.
Aici se verifica ce deosebeste OQPSK de QPSK: decalajul de T/2 al componentei Q
si consecintele lui (salturi de faza de cel mult 90 de grade, anvelopa fara
treceri prin zero).
"""
import numpy as np
import pytest

import config
from common import dsp
from modems.oqpsk import OQPSKModem
from modems.qpsk import QPSKModem


@pytest.fixture
def bits():
    return np.random.default_rng(42).integers(0, 2, 4000, dtype=np.uint8)


def _fara_tranzitorii(x):
    guard = len(dsp.pulse_taps(config.SPS))
    return x[guard:-guard]


def test_constructor_refuza_sps_impar():
    """OQPSK are nevoie de SPS par: decalajul este SPS // 2 esantioane."""
    with pytest.raises(ValueError):
        OQPSKModem(sps=7)


def test_exemplu_calculat_de_mana():
    """Aceeasi mapare Gray ca QPSK: 00, 10, 11, 01 -> 45, 135, 225, 315 grade."""
    s = OQPSKModem().map_bits(np.array([0, 0, 1, 0, 1, 1, 0, 1], dtype=np.uint8))
    assert np.allclose(np.rad2deg(np.angle(s)) % 360, [45, 135, 225, 315])


def test_q_este_qpsk_intarziat_cu_jumatate_de_simbol(bits):
    """Fata de QPSK, I e identic, iar Q e acelasi semnal intarziat cu SPS/2 esantioane."""
    x_q = QPSKModem().modulate(bits)
    x_o = OQPSKModem().modulate(bits)
    d = config.SPS // 2
    n = len(x_q)
    assert np.allclose(x_o.real[:n], x_q.real)
    assert np.allclose(x_o.imag[d:d + n], x_q.imag)
    assert np.allclose(x_o.imag[:d], 0)


def test_anvelopa_nu_coboara_spre_zero(bits):
    """Anvelopa OQPSK filtrata ramane departe de 0; cea QPSK coboara practic la 0.

    Pragul relativ la valoarea RMS face testul sa deosebeasca cele doua modulatii
    (un simplu min > 0 ar trece si pentru QPSK).
    """
    env_o = np.abs(_fara_tranzitorii(OQPSKModem().modulate(bits)))
    env_q = np.abs(_fara_tranzitorii(QPSKModem().modulate(bits)))
    rms = np.sqrt(np.mean(env_o ** 2))
    assert env_o.min() > 0.3 * rms          # OQPSK: ~0.46 * RMS
    assert env_q.min() < 0.05 * rms         # QPSK: practic 0


def test_salt_maxim_de_faza_90_grade(bits, monkeypatch):
    """Cu puls dreptunghiular semnalul e constant pe portiuni, deci saltul de faza se citeste direct.

    La OQPSK, I si Q nu se schimba niciodata in acelasi moment, deci faza sare cu cel
    mult 90 de grade. La QPSK ambele se pot schimba simultan: salt de 180 de grade.
    """
    monkeypatch.setattr(config, "PULSE", "rect")

    def salt_maxim_grade(x):
        x = x[config.SPS:-config.SPS]                 # fara capetele cu valoare 0
        return np.rad2deg(np.abs(np.angle(x[1:] * np.conj(x[:-1])))).max()

    assert salt_maxim_grade(OQPSKModem().modulate(bits)) == pytest.approx(90, abs=1e-6)
    assert salt_maxim_grade(QPSKModem().modulate(bits)) == pytest.approx(180, abs=1e-6)


def test_rotatie_de_90_grade_strica_jumatate_din_biti(bits):
    """Ca orice receptor coerent, OQPSK nu suporta o rotatie de faza necompensata."""
    m = OQPSKModem()
    rx = m.modulate(bits) * np.exp(1j * np.pi / 2)
    ber = np.mean(m.demodulate(rx, len(bits)) != bits)
    assert ber == pytest.approx(0.5, abs=0.05)

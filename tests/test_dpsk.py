"""Testele proprii ale Partii 3. PROPRIETAR: Student 3.

Loopback-ul, tipurile, energia si BER-ul sunt deja verificate in test_contract.py.
Aici sunt verificarile specifice DPSK.
"""
import numpy as np
import pytest

from modems.dpsk import DPSKModem


@pytest.fixture
def bits():
    return np.random.default_rng(3).integers(0, 2, 10_000, dtype=np.uint8)


def test_exemplu_calculat_de_mana():
    """1, 0, 1, 1, 0 cu referinta d0 = 0 -> d = 0,1,1,0,1,1 -> simboluri +1,-1,-1,+1,-1,-1."""
    s = DPSKModem().map_bits(np.array([1, 0, 1, 1, 0], dtype=np.uint8))
    assert np.allclose(s, [1, -1, -1, 1, -1, -1])


def test_simbol_de_referinta(bits):
    """map_bits intoarce n_bits + 1 simboluri, iar primul este referinta +1."""
    s = DPSKModem().map_bits(bits)
    assert len(s) == len(bits) + 1
    assert s[0] == 1


@pytest.mark.parametrize("phi_deg", [0, 30, 45, 90, 135, 180, 270])
def test_invariant_la_rotatie_de_faza(bits, phi_deg):
    """O rotatie constanta de faza nu afecteaza DPSK (fara zgomot)."""
    m = DPSKModem()
    rx = m.modulate(bits) * np.exp(1j * np.deg2rad(phi_deg))
    assert np.array_equal(m.demodulate(rx, len(bits)), bits)


def test_un_simbol_gresit_da_doua_erori_de_bit(bits):
    """Daca un singur simbol receptionat e inversat, se strica 2 biti: cei doi care il folosesc."""
    m = DPSKModem()
    n = len(bits)
    r = m.rx_samples(m.modulate(bits), n)
    r[500] = -r[500]                               # stricam simbolul 500
    out = (np.real(r[1:] * np.conj(r[:-1])) < 0).astype(np.uint8)
    erori = np.flatnonzero(out != bits)
    # bitul j foloseste perechea (r[j], r[j+1]) -> r[500] intra in bitii 499 si 500
    assert list(erori) == [499, 500]

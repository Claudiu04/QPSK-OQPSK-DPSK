"""Testele de integrare.

Testele de acceptare pe modem (loopback, tipuri, energie, BER) sunt în
test_contract.py. Aici se verifică piesele comune (canal, teorie, motorul
BER) cu un modem BPSK ideal definit local, independent de modemurile proiectului, plus
rularea cap-coadă a lui main.py.
"""
import numpy as np
import pytest

import config
import main as main_module
from channel.channel import apply_channel, awgn, freq_offset, phase_offset
from sim.ber import ber_curve, ber_point, ber_stats
from sim.theory import ebn0_for_ber, theory_ber


# ------------------------------------------------------ B. piesele comune
class IdealBPSK:
    """Modem de referință minimal: 1 eșantion/simbol, fără filtre."""
    name = "BPSK"
    bits_per_symbol = 1
    sps = 1

    def modulate(self, bits):
        return (1 - 2 * bits.astype(int)).astype(complex)

    def demodulate(self, rx, n_bits):
        return (np.real(rx[:n_bits]) < 0).astype(np.uint8)


def test_awgn_varianta_zgomotului():
    rng = np.random.default_rng(0)
    x = np.ones(400_000, dtype=complex)      # Eb = 1 (un bit pe eșantion)
    ebn0_db = 3.0
    n = awgn(x, ebn0_db, len(x), rng) - x
    n0 = 1 / 10 ** (ebn0_db / 10)
    assert np.var(n.real) == pytest.approx(n0 / 2, rel=0.02)
    assert np.var(n.imag) == pytest.approx(n0 / 2, rel=0.02)
    assert abs(np.mean(n.real * n.imag)) < 0.01 * n0   # I și Q necorelate


def test_awgn_scala_cu_n_bits():
    """Același semnal, de două ori mai mulți biți -> Eb la jumătate -> zgomot la jumătate."""
    x = np.ones(200_000, dtype=complex)
    n1 = awgn(x, 5, len(x), np.random.default_rng(1)) - x
    n2 = awgn(x, 5, 2 * len(x), np.random.default_rng(1)) - x
    assert np.var(n2) == pytest.approx(np.var(n1) / 2, rel=1e-9)


def test_offset_faza_si_frecventa():
    x = np.ones(16, dtype=complex)
    assert np.allclose(phase_offset(x, 90), 1j)
    assert np.allclose(phase_offset(x, 180), -1)
    y = freq_offset(x, 0.25)
    assert np.allclose(y[:4], [1, 1j, -1, -1j])
    assert np.allclose(np.abs(y), 1)
    assert np.allclose(apply_channel(x), x)            # fără nimic -> identic


def test_teorie_valori_din_plan():
    """Valorile din tabelul planului (pagina 12)."""
    ebn0 = np.array([0, 4, 6, 8, 10])
    qpsk = [7.9e-2, 1.25e-2, 2.4e-3, 1.9e-4, 3.9e-6]
    dbpsk = [1.8e-1, 4.1e-2, 9.3e-3, 9.1e-4, 2.3e-5]
    assert np.allclose(theory_ber("QPSK", ebn0), qpsk, rtol=0.05)
    assert np.allclose(theory_ber("OQPSK", ebn0), qpsk, rtol=0.05)
    assert np.allclose(theory_ber("DPSK", ebn0), dbpsk, rtol=0.05)
    assert ebn0_for_ber("QPSK", 1e-5) == pytest.approx(9.6, abs=0.05)
    assert ebn0_for_ber("DPSK", 1e-5) == pytest.approx(10.3, abs=0.05)
    # DQPSK (referință teoretică): ~2.3 dB penalizare față de QPSK la 1e-5
    pen = ebn0_for_ber("DQPSK", 1e-5) - ebn0_for_ber("QPSK", 1e-5)
    assert pen == pytest.approx(2.3, abs=0.2)


def test_teorie_nume_necunoscut():
    with pytest.raises(ValueError):
        theory_ber("16QAM", 5)


@pytest.mark.parametrize("ebn0_db", [2, 4, 6])
def test_motor_ber_cu_bpsk_ideal(ebn0_db):
    ber = ber_point(IdealBPSK(), ebn0_db, rng=np.random.default_rng(7), min_errors=500)
    th = theory_ber("BPSK", ebn0_db)
    assert abs(ber - th) / th < 0.15


def test_motor_ber_criteriu_de_oprire():
    m = IdealBPSK()
    e, n = ber_stats(m, 0, rng=np.random.default_rng(0), n_bits=1000, min_errors=100)
    assert e >= 100 and n % 1000 == 0                      # blocuri întregi
    e, n = ber_stats(m, 30, rng=np.random.default_rng(0), n_bits=1000, max_bits=5000)
    assert e == 0 and n == 5000                              # oprit la MAX_BITS
    e, n = ber_stats(m, None, rng=np.random.default_rng(0), n_bits=1000)
    assert e == 0 and n == 1000                              # fără zgomot: un bloc


def test_reproductibilitate_seed():
    m = IdealBPSK()
    kw = dict(n_bits=20_000, max_bits=20_000)
    a = ber_curve(m, [0, 2, 4], seed=5, **kw)
    b = ber_curve(m, [0, 2, 4], seed=5, **kw)
    c = ber_curve(m, [0, 2, 4], seed=6, **kw)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)


def test_faza_180_inverseaza_bpsk_coerent():
    ber = ber_point(IdealBPSK(), None, phase_deg=180, rng=np.random.default_rng(0))
    assert ber == 1.0


def test_awgn_la_ebn0_foarte_mare_nu_schimba_semnalul():
    x = np.exp(1j * np.linspace(0, 10, 5000))
    y = awgn(x, 200, len(x), np.random.default_rng(0))
    assert np.allclose(y, x, atol=1e-6)


def test_ber_curve_o_valoare_pe_punct():
    ber = ber_curve(IdealBPSK(), n_bits=10_000, max_bits=10_000)
    assert ber.shape == (len(config.EBN0_DB),)
    assert np.all(np.diff(ber) <= 0.01)                  # scade cu Eb/N0


def test_main_ruleaza_cap_coada(tmp_path):
    out = tmp_path / "results"
    main_module.main(["--quick", "--no-analysis", "--out", str(out)])
    assert out.is_dir()
    if not main_module.load_modems():                    # niciun modem gata încă
        pytest.skip("niciun modem implementat; main.py a rulat fără erori")
    assert (out / "ber_vs_ebn0.png").exists()
    assert (out / "tabel_ber.csv").exists()

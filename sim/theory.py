"""Curbele teoretice BER pe bit, în AWGN (Partea 4).

QPSK = OQPSK = BPSK:  Pb = Q(sqrt(2 Eb/N0)) = 1/2 erfc(sqrt(Eb/N0))
DBPSK (DPSK):         Pb = 1/2 exp(-Eb/N0)
DQPSK, Gray (bonus P3): Pb = Q1(a, b) - 1/2 I0(a b) exp(-(a^2 + b^2)/2),
    a = sqrt(2 γb (1 - 1/√2)),  b = sqrt(2 γb (1 + 1/√2))
"""
import numpy as np
from scipy.optimize import brentq
from scipy.special import erfc, i0e
from scipy.stats import ncx2

_COHERENT = {"QPSK", "OQPSK", "BPSK"}
_DBPSK = {"DPSK", "DBPSK"}
_DQPSK = {"DQPSK"}


def _gamma(ebn0_db):
    return 10.0 ** (np.asarray(ebn0_db, dtype=float) / 10.0)


def _dqpsk(g):
    g = np.atleast_1d(g)
    a = np.sqrt(2 * g * (1 - 1 / np.sqrt(2)))
    b = np.sqrt(2 * g * (1 + 1 / np.sqrt(2)))
    q1 = ncx2.sf(b ** 2, 2, a ** 2)                      # Marcum Q1(a, b)
    # I0(ab) e^{-(a²+b²)/2} = i0e(ab) e^{-(a-b)²/2}, stabil numeric
    return q1 - 0.5 * i0e(a * b) * np.exp(-((a - b) ** 2) / 2)


def theory_ber(name, ebn0_db) -> np.ndarray:
    """BER teoretic pe bit pentru modulația `name` la valorile Eb/N0 (dB)."""
    key = name.upper()
    g = _gamma(ebn0_db)
    if key in _COHERENT:
        return 0.5 * erfc(np.sqrt(g))
    if key in _DBPSK:
        return 0.5 * np.exp(-g)
    if key in _DQPSK:
        out = _dqpsk(g)
        return out if np.ndim(ebn0_db) else float(out[0])
    raise ValueError(f"Nu există formulă teoretică pentru '{name}'")


def has_theory(name) -> bool:
    return name.upper() in _COHERENT | _DBPSK | _DQPSK


def ebn0_for_ber(name, target_ber, lo=-5.0, hi=25.0) -> float:
    """Eb/N0 (dB) la care curba teoretică atinge target_ber (ex. 1e-5)."""
    f = lambda x: np.log10(float(np.squeeze(theory_ber(name, x)))) - np.log10(target_ber)
    return brentq(f, lo, hi)

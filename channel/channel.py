"""Modelul de canal (Partea 4): AWGN complex + offset de fază / frecvență.

Toate funcțiile lucrează pe semnalul complex în banda de bază, cu sps
eșantioane pe simbol, exact cum îl întoarce Modem.modulate().
"""
import numpy as np


def awgn(x, ebn0_db, n_bits, rng):
    """Adaugă zgomot alb gaussian complex pentru un Eb/N0 dat.

    Eb = sum|x|^2 / n_bits   (energia totală a semnalului împărțită la biții purtați)
    N0 = Eb / 10^(Eb/N0[dB] / 10)
    zgomot complex cu varianța N0 pe eșantion (N0/2 pe I și N0/2 pe Q).

    De ce merge pentru toate modulațiile: filtrul de formare are energie
    unitară (sum h^2 = 1), deci după filtrul adaptat un eșantion de decizie
    are amplitudinea simbolului, iar zgomotul alb de varianță N0 pe eșantion
    iese tot cu varianța N0 * sum|h|^2 = N0. Raportul se stabilește astfel
    doar din Eb, indiferent de sps, de numărul de biți pe simbol sau de
    forma pulsului (rect / RRC / offset-ul OQPSK).
    """
    x = np.asarray(x)
    if n_bits <= 0:
        raise ValueError("n_bits trebuie să fie > 0")
    eb = np.sum(np.abs(x) ** 2) / n_bits
    n0 = eb / 10.0 ** (ebn0_db / 10.0)
    sigma = np.sqrt(n0 / 2.0)
    noise = sigma * (rng.standard_normal(x.shape) + 1j * rng.standard_normal(x.shape))
    return x + noise


def phase_offset(x, deg):
    """Rotire constantă de fază: x * e^(j*phi), phi în grade."""
    return np.asarray(x) * np.exp(1j * np.deg2rad(deg))


def freq_offset(x, f_norm):
    """Offset de frecvență: x[n] * e^(j*2*pi*f_norm*n), f_norm = Δf / fs."""
    x = np.asarray(x)
    n = np.arange(len(x))
    return x * np.exp(1j * 2.0 * np.pi * f_norm * n)


def apply_channel(x, ebn0_db=None, n_bits=None, rng=None, phase_deg=0.0, f_norm=0.0):
    """Lanțul complet de canal: offset de fază, offset de frecvență, apoi AWGN.

    ebn0_db=None înseamnă canal fără zgomot (util pentru testele de loopback
    sau pentru a vedea efectul pur al unui offset).
    """
    y = np.asarray(x, dtype=complex)
    if phase_deg:
        y = phase_offset(y, phase_deg)
    if f_norm:
        y = freq_offset(y, f_norm)
    if ebn0_db is not None:
        if rng is None or n_bits is None:
            raise ValueError("pentru AWGN trebuie date n_bits și rng")
        y = awgn(y, ebn0_db, n_bits, rng)
    return y

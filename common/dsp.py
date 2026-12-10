"""Functii DSP comune (filtrare TX / filtru adaptat).

PROPRIETAR: Student 1 (Partea 1).

Filtrul de formare e ales din config.PULSE: "rrc" (root-raised-cosine) sau
"rect" (dreptunghiular). Semnaturile functiilor nu depind de alegere, deci
modemurile nu trebuie modificate cand se schimba pulsul.
"""
import numpy as np

import config


def rrc_taps(sps=config.SPS, beta=config.ROLLOFF, span=config.SPAN):
    """Coeficientii filtrului root-raised-cosine, normati la energie unitara.

    span * sps + 1 coeficienti (numar impar), simetrici in jurul lui t = 0.
    t e masurat in perioade de simbol (T = 1). Formula generala are numitorul 0
    in doua puncte, unde se folosesc limitele ei:
        t = 0:             h = 1 - beta + 4*beta/pi
        |t| = 1/(4*beta):  h = beta/sqrt(2) * ((1 + 2/pi) sin(pi/(4 beta)) + (1 - 2/pi) cos(pi/(4 beta)))
    """
    t = np.arange(-span * sps // 2, span * sps // 2 + 1) / sps
    h = np.empty_like(t)
    for i, ti in enumerate(t):
        if np.isclose(ti, 0.0):
            h[i] = 1 - beta + 4 * beta / np.pi
        elif beta > 0 and np.isclose(abs(ti), 1 / (4 * beta)):
            h[i] = beta / np.sqrt(2) * ((1 + 2 / np.pi) * np.sin(np.pi / (4 * beta))
                                        + (1 - 2 / np.pi) * np.cos(np.pi / (4 * beta)))
        else:
            h[i] = (np.sin(np.pi * ti * (1 - beta))
                    + 4 * beta * ti * np.cos(np.pi * ti * (1 + beta))) \
                   / (np.pi * ti * (1 - (4 * beta * ti) ** 2))
    return h / np.sqrt(np.sum(h ** 2))


def pulse_taps(sps=config.SPS):
    """Filtrul de formare, normat la energie unitara: sum(h**2) == 1."""
    if config.PULSE == "rrc":
        return rrc_taps(sps)
    h = np.ones(sps)
    return h / np.sqrt(np.sum(h ** 2))


def tx_filter(symbols, sps=config.SPS, offset=0):
    """Un simbol la fiecare sps esantioane (intarziat cu offset), apoi filtrare."""
    up = np.zeros(len(symbols) * sps + offset, dtype=complex)
    up[offset::sps][:len(symbols)] = symbols
    return np.convolve(up, pulse_taps(sps))


def matched_filter(rx, sps=config.SPS):
    """Filtrul adaptat la pulse_taps()."""
    h = pulse_taps(sps)
    return np.convolve(rx, np.conj(h[::-1]))


def total_delay(sps=config.SPS):
    """Dupa TX + filtrul adaptat, simbolul k se afla la indexul total_delay() + k*sps."""
    return len(pulse_taps(sps)) - 1

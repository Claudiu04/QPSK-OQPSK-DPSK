"""QPSK cu mapare Gray.

PROPRIETAR: Student 1 (Partea 1).

Fiecare pereche de biti (b_I, b_Q) devine un simbol complex:
    b_I decide semnul componentei I, b_Q decide semnul componentei Q
    0 -> +1, 1 -> -1, iar totul se imparte la sqrt(2) ca energia simbolului sa fie 1.

    b_I b_Q   simbol           faza
     0   0    (+1 + j) / sqrt2   45 grade
     1   0    (-1 + j) / sqrt2  135 grade
     1   1    (-1 - j) / sqrt2  225 grade
     0   1    (+1 - j) / sqrt2  315 grade

Mergand in jurul cercului, doua simboluri vecine difera printr-un singur bit
(mapare Gray). Cand zgomotul impinge un simbol in cadranul vecin, se strica
un singur bit, nu doi.
"""
import numpy as np

import config
from common import dsp
from common.interfaces import Modem


class QPSKModem(Modem):
    name = "QPSK"
    bits_per_symbol = 2

    def __init__(self, sps=config.SPS):
        super().__init__(sps)

    # ------------------------------------------------------------------ emisie
    def map_bits(self, bits):
        """n biti (n par) -> n/2 simboluri complexe Gray, energie medie 1."""
        b = np.asarray(bits).astype(int).reshape(-1, 2)    # uint8 -> int: altfel 1 - 2*b da 255
        i = 1 - 2 * b[:, 0]                                 # primul bit din pereche -> I
        q = 1 - 2 * b[:, 1]                                 # al doilea bit         -> Q
        return (i + 1j * q) / np.sqrt(2)

    def modulate(self, bits):
        """biti -> semnal complex in banda de baza, sps esantioane/simbol, filtrat TX."""
        return dsp.tx_filter(self.map_bits(bits), self.sps)

    # ------------------------------------------------------------------ receptie
    def rx_samples(self, rx, n_bits):
        """Esantioanele dupa filtrul adaptat, la momentele de decizie (n_bits/2 simboluri)."""
        y = dsp.matched_filter(rx, self.sps)
        k = np.arange(n_bits // 2)
        return y[dsp.total_delay(self.sps) + k * self.sps]

    def demodulate(self, rx, n_bits):
        """Decizie pe semnul lui I si al lui Q, apoi perechile de biti puse la loc in sir."""
        z = self.rx_samples(rx, n_bits)
        b_i = (z.real < 0)
        b_q = (z.imag < 0)
        return np.column_stack([b_i, b_q]).astype(np.uint8).ravel()

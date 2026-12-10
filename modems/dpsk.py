"""DPSK (DBPSK, 1 bit/simbol) cu detectie diferentiala.

PROPRIETAR: Student 3 (Partea 3).

Ideea: informatia nu sta in faza absoluta a simbolului, ci in DIFERENTA de faza
dintre doua simboluri consecutive:
    bit 0 -> faza ramane la fel  ("tine-o inainte")
    bit 1 -> faza se schimba cu 180 de grade ("intoarce-te")
Receptorul compara fiecare simbol cu cel dinainte, deci nu are nevoie sa stie
faza absoluta a purtatoarei: o rotatie constanta a canalului ii afecteaza la fel
pe amandoi si se anuleaza la comparatie.
"""
import numpy as np

import config
from common import dsp
from common.interfaces import Modem


class DPSKModem(Modem):
    name = "DPSK"
    bits_per_symbol = 1

    def __init__(self, sps=config.SPS):
        super().__init__(sps)

    # ------------------------------------------------------------------ emisie
    def map_bits(self, bits):
        """biti (n) -> n + 1 simboluri BPSK codate diferential, energie medie 1.

        d_0 = 0 este simbolul de referinta (nu poarta informatie).
        d_k = d_{k-1} XOR b_k  pentru k = 1..n
        simbol_k = 1 - 2*d_k   (0 -> +1, 1 -> -1)
        """
        b = np.asarray(bits).astype(int)          # uint8 -> int: altfel 1 - 2*d da 255
        # XOR cumulativ: d_k = b_1 ^ b_2 ^ ... ^ b_k (acelasi lucru ca bucla
        # d[k] = d[k-1] ^ b[k], dar calculat vectorizat, mult mai repede)
        d = np.concatenate(([0], np.bitwise_xor.accumulate(b)))
        return (1 - 2 * d).astype(complex)

    def modulate(self, bits):
        """biti -> semnal complex in banda de baza, sps esantioane/simbol, filtrat TX."""
        return dsp.tx_filter(self.map_bits(bits), self.sps)

    # ------------------------------------------------------------------ receptie
    def rx_samples(self, rx, n_bits):
        """Esantioanele r_k dupa filtrul adaptat, pentru toate cele n_bits + 1 simboluri."""
        y = dsp.matched_filter(rx, self.sps)
        k = np.arange(n_bits + 1)                  # +1: si simbolul de referinta
        return y[dsp.total_delay(self.sps) + k * self.sps]

    def demodulate(self, rx, n_bits):
        """Detectie diferentiala: z_k = r_k * conj(r_{k-1}).

        Daca r_k si r_{k-1} au aceeasi faza, z_k e pe semiaxa reala pozitiva -> bit 0.
        Daca difera cu 180 de grade, z_k e pe semiaxa reala negativa      -> bit 1.
        O rotatie comuna e^(j*phi) dispare: r_k*e^(j*phi) * conj(r_{k-1}*e^(j*phi)) = z_k.
        """
        r = self.rx_samples(rx, n_bits)
        z = r[1:] * np.conj(r[:-1])
        return (z.real < 0).astype(np.uint8)

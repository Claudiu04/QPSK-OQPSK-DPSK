"""OQPSK: QPSK cu componenta Q intarziata cu T/2.

Maparea e aceeasi ca la QPSK (Gray), dar componenta Q este decalata cu o
jumatate de simbol (SPS // 2 esantioane). Astfel I si Q nu se schimba niciodata
in acelasi moment: faza sare cu cel mult 90 de grade, iar anvelopa semnalului
filtrat nu mai trece prin zero. BER-ul ramane acelasi ca la QPSK.
"""

import numpy as np

import config
from common import dsp
from common.interfaces import Modem


class OQPSKModem(Modem):
    name = "OQPSK"
    bits_per_symbol = 2

    def __init__(self, sps=config.SPS):
        super().__init__(sps)

        if self.sps % 2 != 0:
            raise ValueError(
                "OQPSK necesita SPS par (offset = SPS // 2)."
            )

    def map_bits(self, bits):
        """Transforma perechile de biti in simboluri complexe cu mapare Gray."""

        bits = np.asarray(bits)

        if bits.ndim != 1:
            raise ValueError("Vectorul de biti trebuie sa fie unidimensional.")

        if np.any((bits != 0) & (bits != 1)):
            raise ValueError("Bitii trebuie sa fie 0 sau 1.")

        if len(bits) % 2 != 0:
            raise ValueError("Numarul de biti trebuie sa fie par.")

        pairs = bits.astype(int).reshape(-1, 2)

        I = 1 - 2 * pairs[:, 0]
        Q = 1 - 2 * pairs[:, 1]

        symbols = (I + 1j * Q) / np.sqrt(2)

        return symbols

    def modulate(self, bits):
        """Genereaza semnalul OQPSK prin intarzierea componentei Q cu T/2."""

        symbols = self.map_bits(bits)

        I = np.real(symbols)
        Q = np.imag(symbols)

        # Componenta I: fara intarziere
        i_signal = dsp.tx_filter(
            I,
            sps=self.sps,
            offset=0
        )

        # Componenta Q: intarziere de jumatate de simbol
        q_signal = dsp.tx_filter(
            Q,
            sps=self.sps,
            offset=self.sps // 2
        )

        # Alinierea lungimilor
        max_len = max(len(i_signal), len(q_signal))

        i_signal = np.pad(
            i_signal,
            (0, max_len - len(i_signal))
        )

        q_signal = np.pad(
            q_signal,
            (0, max_len - len(q_signal))
        )

        # Semnal complex OQPSK
        return i_signal + 1j * q_signal

    def rx_samples(self, rx, n_bits):
        """Extrage esantioanele I si Q dupa filtrul adaptat."""

        if n_bits % 2 != 0:
            raise ValueError("Numarul de biti trebuie sa fie par.")

        n_symbols = n_bits // 2

        rx = np.asarray(rx, dtype=complex)

        # Filtrul adaptat
        filtered = dsp.matched_filter(
            rx,
            sps=self.sps
        )

        # Intarzierea totala TX + RX
        D = dsp.total_delay(self.sps)

        k = np.arange(n_symbols)

        # Momentele de decizie pentru I si Q
        i_indices = D + k * self.sps
        q_indices = D + k * self.sps + self.sps // 2

        if n_symbols > 0 and q_indices[-1] >= len(filtered):
            raise ValueError("Semnalul receptionat este prea scurt.")

        # EXTRAGERE CORECTA:
        # I se extrage din partea reala
        # Q se extrage din partea imaginara
        zI = np.real(filtered[i_indices])
        zQ = np.imag(filtered[q_indices])

        return zI + 1j * zQ

    def demodulate(self, rx, n_bits):
        """Recupereaza bitii din semnalul OQPSK receptionat."""

        samples = self.rx_samples(rx, n_bits)

        bits = np.zeros(n_bits, dtype=np.uint8)

        # Decizie pe semnul componentei I
        bits[0::2] = (
            np.real(samples) < 0
        ).astype(np.uint8)

        # Decizie pe semnul componentei Q
        bits[1::2] = (
            np.imag(samples) < 0
        ).astype(np.uint8)

        return bits

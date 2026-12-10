"""Verificare rapida a QPSK, fara sa depinzi de codul colegilor (nu se pune pe git)."""
import numpy as np
from scipy.special import erfc

import config
from modems.qpsk import QPSKModem

print("puls folosit:", config.PULSE)
m = QPSKModem()
rng = np.random.default_rng(0)
n = 400_000
b = rng.integers(0, 2, n, dtype=np.uint8)
tx = m.modulate(b)

# 1. fara zgomot: trebuie 0 erori
print("erori fara zgomot:", np.sum(m.demodulate(tx, n) != b))

# 2. cu rotatie de faza de 90 de grade: QPSK coerent cade (spre deosebire de DPSK)
print("BER cu rotatie 90 grade:", np.mean(m.demodulate(tx * np.exp(1j * np.pi / 2), n) != b))

# 3. cu zgomot: BER simulat vs teorie 0.5 * erfc(sqrt(Eb/N0))
for ebn0_db in [0, 4, 6, 8]:
    eb = np.sum(np.abs(tx) ** 2) / n                 # energia pe bit
    n0 = eb / 10 ** (ebn0_db / 10)
    zgomot = np.sqrt(n0 / 2) * (rng.standard_normal(len(tx)) + 1j * rng.standard_normal(len(tx)))
    ber = np.mean(m.demodulate(tx + zgomot, n) != b)
    teorie = 0.5 * erfc(np.sqrt(10 ** (ebn0_db / 10)))
    print(f"Eb/N0 = {ebn0_db} dB   simulat {ber:.2e}   teorie {teorie:.2e}")

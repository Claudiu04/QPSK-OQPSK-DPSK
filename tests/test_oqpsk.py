
"""Testele proprii ale Partii 2. PROPRIETAR: Student 2."""

import numpy as np
import pytest

from modems.oqpsk import OQPSKModem
from common import dsp


def test_constructor_refuza_sps_impar():
    """OQPSK trebuie sa refuze un SPS impar."""

    with pytest.raises(ValueError):
        OQPSKModem(sps=7)


def test_anvelopa_nu_trece_prin_zero():
    """Anvelopa OQPSK nu trece prin zero in zona utila a semnalului."""

    modem = OQPSKModem()

    rng = np.random.default_rng(42)
    bits = rng.integers(0, 2, 2000, dtype=np.uint8)

    signal = modem.modulate(bits)

    envelope = np.abs(signal)

    # Eliminam tranzitoriile filtrului de la inceput si sfarsit.
    guard = len(dsp.pulse_taps(modem.sps))

    useful_envelope = envelope[guard:-guard]

    assert len(useful_envelope) > 0
    assert np.min(useful_envelope) > 0

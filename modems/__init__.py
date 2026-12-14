"""Registrul modemurilor. main.py si testele ruleaza automat tot ce e aici.

Un modem nou (de ex. DQPSK) se adauga aici si intra automat in testele din
tests/test_contract.py si in rularea din main.py.
"""
from .qpsk import QPSKModem
from .oqpsk import OQPSKModem
from .dpsk import DPSKModem

MODEMS = {
    "QPSK": QPSKModem,
    "OQPSK": OQPSKModem,
    "DPSK": DPSKModem,
}

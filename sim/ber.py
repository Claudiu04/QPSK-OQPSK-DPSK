"""Motorul de simulare Monte Carlo pentru BER (Partea 4).

Semnăturile din contract (ber_point, ber_curve) sunt păstrate exact;
parametrii în plus au valori implicite, deci apelurile din analizele
P1–P3 merg neschimbate.
"""
import numpy as np

import config
from channel.channel import apply_channel

MIN_RELIABLE_ERRORS = 10   # sub atâtea erori, un punct BER se marchează nesigur


def _block_size(modem, n_bits):
    """Blocul trebuie să fie multiplu de bits_per_symbol (2 la QPSK/OQPSK)."""
    k = int(getattr(modem, "bits_per_symbol", 1))
    return max(k, (int(n_bits) // k) * k)


def ber_stats(modem, ebn0_db, phase_deg=0.0, rng=None, f_norm=0.0,
              n_bits=config.N_BITS, min_errors=config.MIN_ERRORS,
              max_bits=config.MAX_BITS):
    """Numără erorile: modulate -> canal -> demodulate, în blocuri de n_bits.

    Se oprește la min_errors erori sau la max_bits biți simulați.
    ebn0_db=None -> canal fără zgomot (un singur bloc).
    Întoarce (erori, biti_simulati).
    """
    if rng is None:
        rng = np.random.default_rng(config.SEED)
    block = _block_size(modem, min(n_bits, max_bits))
    errors = total = 0
    while errors < min_errors and total < max_bits:
        bits = rng.integers(0, 2, block, dtype=np.uint8)
        tx = modem.modulate(bits)
        rx = apply_channel(tx, ebn0_db, block, rng, phase_deg=phase_deg, f_norm=f_norm)
        bits_hat = np.asarray(modem.demodulate(rx, block))
        if bits_hat.shape != bits.shape:
            raise ValueError(f"{modem.name}.demodulate a întors {bits_hat.shape[0]} biți "
                             f"în loc de {block}")
        errors += int(np.count_nonzero(bits_hat != bits))
        total += block
        if ebn0_db is None:            # fără zgomot, un bloc ajunge
            break
    return errors, total


def ber_point(modem, ebn0_db, phase_deg=0.0, rng=None, **kwargs) -> float:
    """BER la un singur Eb/N0 (dB). kwargs: f_norm, n_bits, min_errors, max_bits."""
    errors, total = ber_stats(modem, ebn0_db, phase_deg=phase_deg, rng=rng, **kwargs)
    return errors / total


def ber_curve_stats(modem, ebn0_db_list=config.EBN0_DB, phase_deg=0.0,
                    seed=config.SEED, verbose=False, **kwargs):
    """Ca ber_curve, dar întoarce și numărul de erori și de biți pe punct."""
    rng = np.random.default_rng(seed)
    errs, bits = [], []
    for ebn0 in ebn0_db_list:
        e, n = ber_stats(modem, ebn0, phase_deg=phase_deg, rng=rng, **kwargs)
        errs.append(e)
        bits.append(n)
        if verbose:
            print(f"  {modem.name:>6} {ebn0:5.1f} dB: BER = {e / n:.3e} "
                  f"({e} erori / {n} biți)", flush=True)
    errs = np.array(errs)
    bits = np.array(bits)
    return errs / bits, errs, bits


def ber_curve(modem, ebn0_db_list=config.EBN0_DB, phase_deg=0.0,
              seed=config.SEED, **kwargs) -> np.ndarray:
    """ber_point pentru fiecare Eb/N0, cu rng = default_rng(seed)."""
    ber, _, _ = ber_curve_stats(modem, ebn0_db_list, phase_deg=phase_deg,
                                seed=seed, **kwargs)
    return ber


def ber_vs_phase(modem, phases_deg, ebn0_db=8.0, seed=config.SEED, **kwargs):
    """BER în funcție de offset-ul de fază, la Eb/N0 fix (util pentru P3)."""
    rng = np.random.default_rng(seed)
    return np.array([ber_point(modem, ebn0_db, phase_deg=p, rng=rng, **kwargs)
                     for p in phases_deg])

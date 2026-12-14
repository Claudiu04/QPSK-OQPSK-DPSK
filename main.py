"""Punctul de intrare al simulatorului: rulează tot proiectul cap-coadă.

    python main.py                 # rulare completă, toate figurile în results/
    python main.py --quick         # rulare rapidă (mai puțini biți), pentru demo/verificare
    python main.py --only QPSK DPSK
    python main.py --no-analysis   # doar BER + graficele comune

Fiecare pas e pus în try/except: dacă un pas eșuează (de exemplu un modem
nou, încă neimplementat), este raportat și sărit, fără să le blocheze pe celelalte.
"""
import argparse
import csv
import importlib
import pkgutil
import time
import traceback
from pathlib import Path

import numpy as np

import analysis
import config
from modems import MODEMS
from plots import common_plots
from sim.ber import MIN_RELIABLE_ERRORS, ber_curve_stats
from sim.theory import ebn0_for_ber, has_theory, theory_ber


def _status(msg):
    print(msg, flush=True)


def _report_error(what, exc):
    if isinstance(exc, NotImplementedError):
        _status(f"  [SĂRIT] {what}: încă neimplementat")
    else:
        _status(f"  [EROARE] {what}: {type(exc).__name__}: {exc}")
        traceback.print_exc()


def load_modems(only=None):
    """Instanțiază modemurile din registru și le păstrează doar pe cele funcționale."""
    working = {}
    for name, cls in MODEMS.items():
        if only and name not in only:
            continue
        try:
            modem = cls()
            bits = np.random.default_rng(0).integers(0, 2, 400, dtype=np.uint8)
            n = len(bits) - len(bits) % modem.bits_per_symbol
            out = modem.demodulate(modem.modulate(bits[:n]), n)
            ok = np.array_equal(np.asarray(out), bits[:n])
            _status(f"  {name:>6}: {'loopback OK' if ok else 'ATENȚIE: loopback greșit'}")
            working[name] = modem
        except Exception as exc:  # noqa: BLE001
            _report_error(f"modemul {name}", exc)
    return working


def run_ber(modems, ebn0, sim_kwargs):
    results = {}
    for name, modem in modems.items():
        t0 = time.time()
        try:
            ber, errs, bits = ber_curve_stats(modem, ebn0, verbose=True, **sim_kwargs)
            results[name] = {"ber": ber, "errors": errs, "bits": bits}
            _status(f"  {name}: gata în {time.time() - t0:.1f} s")
        except Exception as exc:  # noqa: BLE001
            _report_error(f"BER {name}", exc)
    return results


def run_common_plots(modems, results, out_dir, ebn0):
    jobs = [
        ("ber_vs_ebn0.png", lambda p: common_plots.plot_ber(
            {n: (r["ber"], r["errors"]) for n, r in results.items()}, p, ebn0)),
        ("constelatii.png", lambda p: common_plots.plot_constellations(modems, p)),
        ("semnale_iq.png", lambda p: common_plots.plot_iq_time(modems, p)),
        ("psd_comparativ.png", lambda p: common_plots.plot_psd(modems, p)),
    ]
    for fname, job in jobs:
        if fname == "ber_vs_ebn0.png" and not results:
            continue
        if fname != "ber_vs_ebn0.png" and not modems:
            continue
        try:
            job(out_dir / fname)
            _status(f"  {out_dir / fname}")
        except Exception as exc:  # noqa: BLE001
            _report_error(fname, exc)


def run_analyses(out_dir):
    """Descoperă automat analysis/*_analysis.py și apelează run(out_dir)."""
    for info in sorted(pkgutil.iter_modules(analysis.__path__), key=lambda m: m.name):
        if not info.name.endswith("_analysis"):
            continue
        part = info.name[: -len("_analysis")]
        try:
            mod = importlib.import_module(f"analysis.{info.name}")
            sub = out_dir / part
            sub.mkdir(parents=True, exist_ok=True)
            t0 = time.time()
            mod.run(sub)
            _status(f"  {info.name}: gata în {time.time() - t0:.1f} s -> {sub}")
        except Exception as exc:  # noqa: BLE001
            _report_error(f"analysis/{info.name}.py", exc)


def print_table(results, ebn0, out_dir):
    if not results:
        return
    names = list(results)
    header = ["Eb/N0 [dB]"]
    for n in names:
        header += [f"{n} sim", f"{n} teorie", f"{n} erori"]
    rows = []
    for i, e in enumerate(ebn0):
        row = [f"{e:g}"]
        for n in names:
            r = results[n]
            ber = r["ber"][i]
            th = float(theory_ber(n, e)) if has_theory(n) else float("nan")
            flag = "*" if r["errors"][i] < MIN_RELIABLE_ERRORS else ""
            row += [f"{ber:.2e}{flag}", f"{th:.2e}", str(r["errors"][i])]
        rows.append(row)

    widths = [max(len(h), *(len(r[k]) for r in rows)) for k, h in enumerate(header)]
    line = "  ".join(h.rjust(w) for h, w in zip(header, widths))
    print("\n" + line)
    print("-" * len(line))
    for r in rows:
        print("  ".join(c.rjust(w) for c, w in zip(r, widths)))
    print(f"* = mai puțin de {MIN_RELIABLE_ERRORS} erori, punct nesigur\n")

    for n in names:
        if has_theory(n):
            print(f"  {n:>6}: Eb/N0 teoretic pentru BER 1e-5 = {ebn0_for_ber(n, 1e-5):.2f} dB")

    with open(out_dir / "tabel_ber.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"\nTabelul a fost salvat în {out_dir / 'tabel_ber.csv'}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Simulator CD: QPSK / OQPSK / DPSK")
    ap.add_argument("--quick", action="store_true",
                    help="mai puțini biți (MAX_BITS = 400k), pentru verificare rapidă")
    ap.add_argument("--only", nargs="+", metavar="NUME", help="doar modemurile date")
    ap.add_argument("--no-analysis", action="store_true", help="nu rula analysis/*")
    ap.add_argument("--out", default=config.RESULTS_DIR, help="folderul de rezultate")
    args = ap.parse_args(argv)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    ebn0 = config.EBN0_DB
    sim_kwargs = {}
    if args.quick:
        sim_kwargs = {"n_bits": 100_000, "max_bits": 400_000}

    t_start = time.time()
    _status("== 1. Modemuri înregistrate ==")
    modems = load_modems(args.only)

    _status("\n== 2. Curbe BER (Monte Carlo) ==")
    results = run_ber(modems, ebn0, sim_kwargs)

    _status("\n== 3. Grafice comune ==")
    run_common_plots(modems, results, out_dir, ebn0)

    if not args.no_analysis:
        _status("\n== 4. Analizele fiecărei părți ==")
        run_analyses(out_dir)

    _status("\n== 5. Tabel BER ==")
    print_table(results, ebn0, out_dir)
    _status(f"\nTotal: {time.time() - t_start:.1f} s. Figurile sunt în {out_dir.resolve()}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Smoke test for every shower in meteor_true_rate.py.

For each shower it
  1. computes the time of the primary ZHR maximum in 2026 (peak_time_near),
  2. runs meteor_true_rate.main() at that time from a dark site (Bortle 2),
     at Copenhagen for northern radiants and La Silla for southern ones,
  3. optionally (--plot) also runs a short plot (no window, no file shown),
  4. checks: no exception / SystemExit, finite numbers, ZHR at peak close to the
     table value, rate not absurdly above ZHR, no Danish text in the English
     output, the same run works with --language dansk, and prints one summary line.

This tests that the CODE PATH works for every shower and flags numerical
oddities. It does NOT validate the published parameters themselves.

Usage (put next to meteor_true_rate.py):
    python test_all_showers.py            # single-point test of all showers
    python test_all_showers.py --plot     # also a coarse plot run per shower
"""
import contextlib
import io
import math
import os
import re
import sys
import tempfile
import time as _time

os.environ.setdefault("MPLBACKEND", "Agg")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import meteor_true_rate as m
from astropy.time import Time, TimeDelta

SITES = {"N": "55.6761,12.5683", "S": "-29.2567,-70.7346"}  # Copenhagen, La Silla


def run_main(argv):
    old = sys.argv
    sys.argv = ["meteor_true_rate.py"] + argv
    buf = io.StringIO()
    err = None
    try:
        with contextlib.redirect_stdout(buf):
            m.main()
    except SystemExit as e:
        if e.code not in (None, 0):
            err = f"SystemExit: {e.code}"
    except Exception as e:  # noqa: BLE001
        err = f"{type(e).__name__}: {e}"
    finally:
        sys.argv = old
    return buf.getvalue(), err


DANISH_HINTS = re.compile(r"[æøåÆØÅ]|\b(ikke|rate pr|meteorer|forventet|sværm|lokation|vindue|ADVARSEL|tusmørke)\b", re.I)


def grab(pattern, text):
    mt = re.search(pattern, text)
    return float(mt.group(1)) if mt else float("nan")


def main():
    do_plot = "--plot" in sys.argv
    problems = []
    print(f"{'shower':26s} {'peak UTC':16s} {'site':4s} {'hR':>6s} {'ZHR':>6s} {'tabZHR':>6s} {'HR50':>6s}  status")
    for name, sh in m.SHOWERS.items():
        # peak time in 2026: start from approximate date for lambda_max
        days = ((sh["lambda_max"] - 280.0) % 360.0) / 0.9856
        anchor = Time("2026-01-01 00:00:00", scale="utc") + TimeDelta(days, format="jd")
        tpk = m.peak_time_near(sh, anchor)
        site = "N" if sh["dec"] > -10 else "S"
        status = []
        # ZHR at lambda_max straight from the curve
        zhr_curve = m.zhr_at_solar_longitude(sh, sh["lambda_max"])
        tab = sh["zhr"] + sum(e["zhr"] for e in sh.get("extra_components", []))
        if zhr_curve > 1.6 * tab or zhr_curve < 0.9 * sh["zhr"]:
            status.append(f"curve peak {zhr_curve:.1f} vs table {tab:.1f}")
        out, err = run_main(["--shower", name, "--datetime", tpk.utc.strftime("%Y-%m-%d %H:%M"),
                             "--tz", "UTC", "--location", SITES[site], "--bortle", "2",
                             "--samples", "2000", "--seed", "1"])
        if err:
            status.append(err)
        if DANISH_HINTS.search(out):
            status.append("Danish text in English output")
        # the same run in Danish must work too and must differ from the English text
        out_da, err_da = run_main(["--language", "dansk", "--shower", name, "--datetime",
                                   tpk.utc.strftime("%Y-%m-%d %H:%M"), "--tz", "UTC",
                                   "--location", SITES[site], "--bortle", "2",
                                   "--samples", "500", "--seed", "1"])
        if err_da:
            status.append("dansk: " + err_da)
        elif "Forventet" not in out_da or "Expected" in out_da:
            status.append("Danish output incomplete or mixed with English")
        hr = grab(r"Expected hourly rate:\s+([\d.]+)", out)
        zhr = grab(r"ZHR \(at this time\):\s+([\d.]+)", out)
        hal = grab(r"Radiant altitude:\s+([+-][\d.]+)", out)
        if not err:
            if not all(math.isfinite(x) for x in (hr, zhr, hal)):
                status.append("missing/NaN output")
            elif hr > 1.5 * zhr + 1e-9:
                status.append("rate > 1.5 x ZHR (expected only if Lm>6.5 and r large)")
        if do_plot and not err:
            with tempfile.TemporaryDirectory() as td:
                _, perr = run_main(["--shower", name, "--location", SITES[site], "--bortle", "2",
                                    "--plot", "--no-show", "--plot-output", os.path.join(td, "p.png"),
                                    "--plot-center", tpk.utc.strftime("%Y-%m-%d %H:%M"), "--tz", "UTC",
                                    "--plot-days", "2", "--plot-step-minutes", "120",
                                    "--plot-samples", "100", "--seed", "1"])
                if perr:
                    status.append("plot: " + perr)
        s = "OK" if not status else "; ".join(status)
        if status:
            problems.append((name, s))
        print(f"{name:26s} {tpk.utc.strftime('%m-%d %H:%M'):16s} {site:4s} {hal:6.1f} {zhr:6.1f} {tab:6.1f} {hr:6.1f}  {s}")
    print()
    print(f"{len(m.SHOWERS)} showers tested, {len(problems)} with remarks")
    for n, s in problems:
        print("  ", n, "->", s)


if __name__ == "__main__":
    t0 = _time.time()
    main()
    print(f"({_time.time() - t0:.0f} s)")

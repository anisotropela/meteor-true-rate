#!/usr/bin/env python3
"""Order-of-magnitude estimate of how many meteoroids, and how much mass,
the whole Earth sweeps up during an entire meteor shower.

Uses the activity profiles in meteor_true_rate.SHOWERS, so it works for
every shower in that table.

Method
------
1. Integrate ZHR over the whole profile in solar longitude, converting
   degrees to hours with Earth's actual angular speed at that point in the
   orbit (Earth moves faster in January than in July).
2. Convert ZHR to flux with Koschack & Rendtel (1990, WGN 18:2, 44):
       Q(<= +6.5 mag) = ZHR * (13.1 r - 16.5) (r - 1.3)^0.748 / 37200   [km^-2 h^-1]
   i.e. the number of meteoroids able to produce a meteor of magnitude
   +6.5 or brighter. For another magnitude limit M the flux scales as
   r^(M - 6.5).
3. Multiply by Earth's cross-section pi (R + h)^2 (NOT 4 pi R^2: the stream
   arrives from one direction, so only Earth's projected disc collects it),
   with gravitational focusing 1 + v_esc^2 / v_far^2.
4. Mass: a Verniani-type mass-magnitude relation
       M_v = 55.34 - 8.75 log10(v [cm/s]) - 2.25 log10(m [g])
   gives the mass at the magnitude limit (luminosity ∝ m^0.9, since
   2.25 = 2.5 * 0.9), and the cumulative power law N(>m) ∝ m^-(s-1), with
   mass index s = 1 + 2.5 * 0.9 * log10 r = 1 + 2.25 log10 r (the "2.3" of
   the literature, e.g. Ehlert & Blaauw Erskine, arXiv:2004.07951; the
   exponent follows from the same luminous efficiency as the
   mass-magnitude relation, so the two are consistent), is integrated up
   to an upper cut-off m_max. For s < 2 the total mass is dominated by the
   LARGEST particles, so the result depends on m_max, which is why several
   values are shown.

Caveats (order-of-magnitude only)
---------------------------------
- ZHR -> flux conversion: uncertain by ~2x.
- Mass-magnitude relation (luminous efficiency): uncertain by 3-10x.
- r is often poorly known and varies through the shower.
- The number of particles is dominated by the faintest ones, so a total
  without a magnitude limit is meaningless; this script always quotes
  "brighter than M_lim".
- Profiles describe a typical year; outbursts and storms are not included.

Usage
-----
    python shower_total_flux.py --shower geminids
    python shower_total_flux.py --shower perseids --r 2.2 --mag-limit 3
    python shower_total_flux.py --shower ursids --v 33
    python shower_total_flux.py --all
"""
import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meteor_true_rate as m  # noqa: E402

# Atmospheric entry velocity V_inf (km/s). Values from the IMO Meteor Shower
# Calendar / Working List of Visual Meteor Showers; check before quoting.
# Showers not listed here need --v.
VELOCITY = {
    "quadrantids": 41, "lyrids": 49, "eta-aquariids": 66,
    "alpha-capricornids": 23, "southern-delta-aquariids": 41,
    "northern-delta-aquariids": 42, "perseids": 59, "orionids": 66,
    "southern-taurids": 27, "northern-taurids": 29, "leonids": 70,
    "geminids": 35, "ursids": 33, "daytime-arietids": 38,
    "monocerotids": 41, "sigma-hydrids": 58, "phoenicids": 18,
    "aurigids": 66, "kappa-cygnids": 25, "leo-minorids": 62,
    "epsilon-geminids": 70, "piscis-austrinids": 35, "pisces-australids": 35,
    "alpha-centaurids": 58, "gamma-normids": 56,
}

R_EARTH = 6371.0     # km
H_METEOR = 100.0     # km, typical meteor height
V_ESC = 11.1         # km/s, escape velocity at ~100 km
LAMBDA_PERIHELION = 283.0  # deg, solar longitude at perihelion (early January)
ECC = 0.0167


def hours_per_degree(lam_deg):
    """Hours Earth needs to advance 1 degree in solar longitude at lam_deg."""
    n = 360.0 / 365.256  # mean motion, deg/day
    nu = math.radians(lam_deg - LAMBDA_PERIHELION)  # true anomaly (approx.)
    rate = n * (1 + ECC * math.cos(nu)) ** 2 / (1 - ECC ** 2) ** 1.5
    return 24.0 / rate


def zhr_hours(shower, step=0.01):
    """Integral of ZHR dt over the full profile, in ZHR*hours."""
    lam = np.arange(0.0, 360.0, step)
    zhr = np.array([m.zhr_at_solar_longitude(shower, x) for x in lam])
    hpd = np.array([hours_per_degree(x) for x in lam])
    return float(np.sum(zhr * hpd) * step), lam, zhr


def kr_flux_per_zhr(r):
    """Koschack & Rendtel (1990): flux (km^-2 h^-1, <= +6.5 mag) per unit ZHR."""
    if r <= 1.3:
        raise ValueError("Koschack & Rendtel conversion needs r > 1.3")
    return (13.1 * r - 16.5) * (r - 1.3) ** 0.748 / 37200.0


# Luminosity ∝ m^LUM_EXP; the mass-magnitude relation's slope is 2.5 * LUM_EXP = 2.25.
LUM_EXP = 0.9


def mass_at_magnitude(mag, v_kms):
    """Verniani-type mass (g) of a meteoroid producing magnitude `mag`."""
    log_v = math.log10(v_kms * 1e5)
    return 10 ** ((55.34 - 8.75 * log_v - mag) / (2.5 * LUM_EXP))


def total_mass(n_above, m_min, s, m_max):
    """Mass (g) in a power law N(>m) = n_above (m/m_min)^-(s-1) from m_min to m_max."""
    if abs(s - 2.0) < 1e-6:
        return n_above * m_min * (s - 1) * math.log(m_max / m_min)
    return n_above * m_min * (s - 1) / (2 - s) * ((m_max / m_min) ** (2 - s) - 1)


def fwhm_hours(lam, zhr):
    """Width (hours) of the region where ZHR > half its maximum."""
    above = zhr >= 0.5 * zhr.max()
    step = lam[1] - lam[0]
    return float(sum(hours_per_degree(x) for x in lam[above]) * step)


def estimate(name, r=None, v=None, mag_limit=6.5, m_max_list=(1.0, 100.0, 1e4)):
    shower = m.SHOWERS[name]
    r = shower["r"] if r is None else r
    v = VELOCITY.get(name) if v is None else v
    if v is None:
        raise SystemExit(f"No velocity known for '{name}'; give it with --v (km/s).")

    zh, lam, zhr = zhr_hours(shower)
    flux_per_zhr = kr_flux_per_zhr(r) * r ** (mag_limit - 6.5)
    v_far2 = max(v ** 2 - V_ESC ** 2, 1e-6)
    area = math.pi * (R_EARTH + H_METEOR) ** 2 * (1 + V_ESC ** 2 / v_far2)
    n_total = flux_per_zhr * zh * area

    s = 1 + 2.5 * LUM_EXP * math.log10(r)   # = 1 + 2.25 log10 r
    m_lim = mass_at_magnitude(mag_limit, v)
    masses = {mm: total_mass(n_total, m_lim, s, mm) for mm in m_max_list if mm > m_lim}

    return {
        "name": name, "r": r, "s": s, "v": v, "mag_limit": mag_limit,
        "zhr_peak": float(zhr.max()), "zhr_hours": zh, "fwhm_h": fwhm_hours(lam, zhr),
        "peak_flux": flux_per_zhr * zhr.max(), "area": area,
        "n_total": n_total, "n_per_km2": n_total / area,
        "m_lim_g": m_lim, "mass_kg": {k: val / 1e3 for k, val in masses.items()},
    }


def report(res):
    print(f"\n{res['name']}  (r = {res['r']:.2f}, s = {res['s']:.2f}, V = {res['v']} km/s)")
    print(f"  Peak ZHR (profile)            : {res['zhr_peak']:.1f}")
    print(f"  Width above half maximum      : {res['fwhm_h']:.0f} h")
    print(f"  Integral of ZHR dt            : {res['zhr_hours']:.0f} ZHR*h")
    print(f"  Effective Earth cross-section : {res['area']:.3g} km^2")
    print(f"  Peak flux (<= {res['mag_limit']:+.1f} mag)       : {res['peak_flux']:.3g} km^-2 h^-1")
    print(f"  Meteoroids per km^2, whole shower: {res['n_per_km2']:.2g}")
    print(f"  TOTAL brighter than {res['mag_limit']:+.1f} mag   : {res['n_total']:.2g}")
    print(f"  Mass at the magnitude limit   : {res['m_lim_g']:.2g} g")
    for mm, kg in res["mass_kg"].items():
        print(f"  Total mass, largest {mm:>7g} g  : {kg:.2g} kg")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--shower", choices=sorted(m.SHOWERS))
    g.add_argument("--all", action="store_true",
                   help="all showers with a known velocity, sorted by total number")
    p.add_argument("--r", type=float, help="population index (default: from table)")
    p.add_argument("--v", type=float, help="entry velocity, km/s (default: built-in list)")
    p.add_argument("--mag-limit", type=float, default=6.5,
                   help="count meteors brighter than this magnitude (default 6.5)")
    p.add_argument("--m-max", type=float, nargs="+", default=[1.0, 100.0, 1e4],
                   help="upper mass cut-offs in grams (default 1 100 10000)")
    a = p.parse_args()

    if a.all:
        results = [estimate(n, mag_limit=a.mag_limit, m_max_list=a.m_max)
                   for n in m.SHOWERS if n in VELOCITY]
        results.sort(key=lambda x: -x["n_total"])
        print(f"{'shower':26s} {'ZHRpk':>6s} {'r':>4s} {'N(<=%+.1f)' % a.mag_limit:>11s}"
              f" {'per km2':>8s}  mass [kg] for m_max = " + ", ".join(f"{x:g} g" for x in a.m_max))
        for x in results:
            ms = ", ".join(f"{x['mass_kg'].get(mm, float('nan')):.2g}" for mm in a.m_max)
            print(f"{x['name']:26s} {x['zhr_peak']:6.1f} {x['r']:4.1f} {x['n_total']:11.2g}"
                  f" {x['n_per_km2']:8.2g}  {ms}")
    else:
        report(estimate(a.shower, r=a.r, v=a.v, mag_limit=a.mag_limit, m_max_list=a.m_max))


if __name__ == "__main__":
    main()

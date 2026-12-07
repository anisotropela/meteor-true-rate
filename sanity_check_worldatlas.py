#!/usr/bin/env python3
"""
sanity_check_worldatlas.py

Frittstående test af World Atlas (Falchi et al. 2016) SQM/NELM/Bortle-
opslag, FOER det limes ind i meteor_true_rate.py. Kør fra
~/Coding/Python/ (eller ret RASTER_PATH nedenfor).
"""
import math

import rasterio

RASTER_PATH = "World_Atlas_2015/World_Atlas_2015.tif"

NATURAL_SKY_BRIGHTNESS_MCD_M2 = 0.171168465  # 22.00 mag/arcsec^2, naturlig himmel
BORTLE_SQM_UPPER = {1: 22.00, 2: 21.99, 3: 21.89, 4: 21.69, 5: 20.49, 6: 19.50, 7: 18.94, 8: 18.38}


def sqm_from_artificial_brightness(artificial_mcd_m2: float) -> float:
    total = artificial_mcd_m2 + NATURAL_SKY_BRIGHTNESS_MCD_M2
    return math.log10(total / 108_000_000.0) / -0.4


def nelm_from_sqm(sqm: float) -> float:
    return 7.93 - 5.0 * math.log10(10.0 ** (4.316 - sqm / 5.0) + 1.0)


def bortle_from_sqm(sqm: float) -> float:
    if sqm >= BORTLE_SQM_UPPER[1]:
        return 1.0
    if sqm < BORTLE_SQM_UPPER[8]:
        span = BORTLE_SQM_UPPER[7] - BORTLE_SQM_UPPER[8]
        return 8.0 + (BORTLE_SQM_UPPER[8] - sqm) / span
    for cls in range(1, 8):
        hi, lo = BORTLE_SQM_UPPER[cls], BORTLE_SQM_UPPER[cls + 1]
        if lo <= sqm <= hi:
            frac = (hi - sqm) / (hi - lo)
            return cls + frac
    return 9.0


def report(name: str, lat: float, lon: float, ds) -> None:
    row, col = ds.index(lon, lat)
    band = ds.read(1, window=((row, row + 1), (col, col + 1)))
    artificial = float(band[0, 0])
    sqm = sqm_from_artificial_brightness(artificial)
    nelm = nelm_from_sqm(sqm)
    bortle = bortle_from_sqm(sqm)
    print(f"{name:35s}  artificial={artificial:10.4f} mcd/m^2  SQM={sqm:5.2f}  "
          f"NELM={nelm:4.2f}  Bortle~{bortle:.1f}")


if __name__ == "__main__":
    with rasterio.open(RASTER_PATH) as ds:
        print(f"Raster: {ds.width}x{ds.height} px, CRS={ds.crs}, bounds={ds.bounds}")
        print()
        report("Koebenhavn (Radhuspladsen)", 55.6761, 12.5683, ds)
        report("Vestamager",                 55.6200, 12.4800, ds)
        report("Roenne (Bornholm, reference)", 55.1004, 14.7052, ds)
        report("La Herradura", 36.7346, -3.7379, ds)
        report("Brorfelde", 55.6202, 11.6681, ds)
        report("Amager Strand", 55.6673, 12.6298, ds)
        report("Saltholm", 55.6392, 12.7586, ds)
        report("Nyord", 55.0472, 12.2065, ds)
        report("Nyord check", 54.966973, 12.155342, ds)
        report("Point Nemo", -48.8767, -123.3933, ds)
        report("La Silla", -29.255837426104993, -70.73886662939292, ds)

#!/usr/bin/env python3
"""
meteor_true_rate.py

Estimate the "true" meteor hourly rate an observer will actually see, given a
shower's Zenithal Hourly Rate (ZHR) and real observing conditions
(radiant altitude, sky brightness, moonlight, cloud cover, obstructed
horizon).

Core physics (standard IMO visual-observing relation, e.g. Rendtel &
Arlt, "Handbook for Visual Meteor Observers"):

    ZHR = HR * F * r**(6.5 - Lm) / sin(h_R)

    =>  HR = ZHR * sin(h_R) / (F * r**(6.5 - Lm))

Two modes:
  --shower <name>   Classic single-shower mode (as before): rate, Monte
                     Carlo uncertainty, optional --plot over time.
  (no --shower)     "What's up tonight" mode: sums the contribution of
                     EVERY shower in SHOWERS over a fixed 3-night window
                     (local noon yesterday -> local noon the day after
                     tomorrow), at an auto-detected (or given) location.
                     Also includes the sporadic (non-shower) meteors from
                     the apex, antihelion and helion sources (see
                     SPORADIC_SOURCES); toroidal sources are left out.

Location defaults to IP-based geolocation (sends your public IP to the
free ip-api.com service) if --location is not given; --location also
accepts free-text place names (looked up via OpenStreetMap Nominatim) in
addition to 'lat,lon[,height_m]' and the built-in named locations.

Sky brightness defaults to a local Falchi et al. 2016 World Atlas GeoTIFF
at a fixed expected path (see DEFAULT_WORLDATLAS_PATH) if --worldatlas and
--bortle are both omitted; if that file isn't found, you're prompted for a
Bortle value (or a descriptive keyword) interactively, or a default of 4.0
is used in non-interactive contexts.

Requires: numpy, astropy. Optional: rasterio (only if World Atlas lookup
is used), internet access (only for auto-location / auto-sky-brightness;
everything still works fully offline if you pass --location/--bortle
explicitly).

----------------------------------------------------------------------
EXAMPLES
----------------------------------------------------------------------
Notes that apply to all examples:
  * Messages, prompts and plot labels are in English by default. Add
    --language dansk for Danish (--help text stays English).
  * Times given with --datetime / --datetime1 / --datetime2 / --plot-center
    are UTC. --tz only changes how times are DISPLAYED.
  * Numbers below are real output from the script (rounded); the Monte
    Carlo makes the percentiles wobble by a few percent between runs
    unless you fix --seed. --plot opens a window; add --no-show
    --plot-output FILE.png to just save the figure.
  * Add --location and --bortle (or --worldatlas) to run fully offline.
  * Without --bortle/--worldatlas the script looks for the World Atlas
    GeoTIFF at DEFAULT_WORLDATLAS_PATH; if it is missing you are asked
    for a Bortle value (or 4.0 is used if not interactive).

1) Standard run: "what is up tonight?"
     python meteor_true_rate.py
   Auto-detects your location (IP lookup) and sky brightness, and prints
   every shower active in a 3-night window (local noon yesterday -> local
   noon the day after tomorrow) with its expected peak rate in meteors
   per hour, plus sporadic sources (apex, antihelion). It also draws a
   stacked plot: expected rate per shower and in total, versus the
   theoretical maximum ("ZHR") as a dashed line. Offline version:
     python meteor_true_rate.py --location koebenhavn --bortle 4

2) Minimal run for one shower at a future time ("what will I see when
   the Geminids peak next week?"):
     python meteor_true_rate.py --shower geminids \\
         --datetime 2026-12-14T01:00 --tz Europe/Copenhagen \\
         --location koebenhavn --bortle 5 --seed 1
   Prints radiant altitude (+67 deg), sun/moon state, limiting magnitude
   (5.8), and the expected rate: about 66 meteors/hour (16th-84th
   percentile 53-82), i.e. about 66 meteors counted in 60 minutes
   (51-84, includes Poisson counting noise). The ZHR at that moment is
   about 114.

3) The same, plus a plot centred on the shower peak (+/- 3 days by
   default), saved to a file:
     python meteor_true_rate.py --shower geminids --location koebenhavn \\
         --bortle 4 --plot --no-show --plot-output geminids.png
   One curve (median) with a shaded 16-84 percent band for your
   conditions, and the dashed theoretical ZHR curve. Rate drops to 0
   when the sun is up or the radiant is below the horizon.

4) Extended use: a specific place, clouds, trees, moon and observing time:
     python meteor_true_rate.py --shower perseids \\
         --datetime 2026-08-12T22:00 --tz Europe/Copenhagen \\
         --location esbjerg --bortle 3 --cloud-cover 30 \\
         --horizon-obstruction 15 --obs-minutes 30 \\
         --moon-illum 0.2 --moon-alt 20 --seed 1
   --cloud-cover is percent; --horizon-obstruction is the altitude (deg)
   below which your view is blocked; --moon-illum/--moon-alt/--sun-alt
   override the computed sky state. Expected: limiting magnitude 6.57,
   visible sky fraction 0.52 (F = 1.93), about 23 meteors/hour
   (18-28), and about 11 meteors (7-16) in a 30-minute session.
   --location accepts 'lat,lon[,height_m]', a built-in name (koebenhavn,
   kbh, esbjerg, roenne) or a free-text place name (needs internet).

5) Compare conditions side by side (scenarios; single-shower mode).
   Syntax 'Name:key=val;key=val' with keys location, tz, bortle, cloud-cover,
   horizon-obstruction, moon-alt, moon-illum, sun-alt, zhr; anything not
   given is taken from the main options. Repeat --scenario as needed:
     python meteor_true_rate.py --shower geminids \\
         --datetime 2026-12-14T01:00 --location koebenhavn --bortle 4 \\
         --plot --plot-days 2 --no-show --plot-output scenarios.png \\
         --scenario "Midtby:location=55.68,12.57;bortle=7" \\
         --scenario "Land, skyet:location=esbjerg;bortle=3;cloud-cover=60" \\
         --scenario "Land, trae:bortle=3;horizon-obstruction=20"
   One curve per scenario on a common time axis. With the World Atlas
   active, bortle= in a scenario is ignored (a warning is printed): use
   location= to change the sky brightness instead.
   Scenarios in DIFFERENT time zones: the primary x axis becomes UTC, and
   each local time gets its own axis underneath, in the curve's colour, with
   a tick at every local midnight labelled with its night ("3/4 Jan"). The
   zone is tz=<IANA name> in the scenario (e.g. tz=Asia/Shanghai), else looked
   up from location= (package 'timezonefinder'), else --tz is used. Times
   are civil time (clock time incl. summer time).

6) Explicit plot window (here the whole Perseid season), or a window of
   several days around a given time:
     python meteor_true_rate.py --shower perseids --location koebenhavn \\
         --bortle 4 --datetime1 2026-07-15T00:00:00 \\
         --datetime2 2026-08-25T00:00:00 --plot --plot-step-minutes 180
     python meteor_true_rate.py --shower perseids --plot --plot-days 5 \\
         --plot-center 2026-08-12T22:00 --location koebenhavn --bortle 4
   Lower --plot-step-minutes / --plot-samples for speed (a few seconds to
   a minute), raise them for smooth curves.

7) Full-year overview (all showers + sporadic sources, tonight mode with
   a symmetric window around the given date):
     python meteor_true_rate.py --datetime 2026-07-01T12:00 \\
         --location koebenhavn --bortle 4 --plot-days 183 \\
         --plot-step-minutes 360 --plot-samples 200
   Takes about a minute. Shows nightly rate bars through the year, with
   the big peaks (Quadrantids, Lyrids, Perseids, Orionids, Geminids) and
   the dashed theoretical maximum on top. From Copenhagen the Geminids
   (about 90/hour) and Perseids (about 50/hour) stand out; short summer
   nights and moonlight keep the observed rates well below the ZHR.

8) A shower that is not in the built-in list (give all four numbers):
     python meteor_true_rate.py --shower myshower --ra 100 --dec 20 \\
         --zhr 30 --r 2.3 --datetime 2026-12-20T22:00 \\
         --location koebenhavn --bortle 4 --deterministic
   --deterministic skips the Monte Carlo and prints only the central
   value (fast; good for scripting). This example gives about 6.6
   meteors/hour because the bright moon (86 percent, high) costs 1.3 mag.
   --zhr gives a FLAT ZHR; use --zhr-peak instead to rescale a built-in
   shower's peak while keeping its activity curve, e.g.
     python meteor_true_rate.py --shower perseids --zhr-peak 60 \\
         --datetime 2026-08-12T22:00 --location koebenhavn --bortle 4

9) Sky brightness from the World Atlas raster instead of a Bortle number
   (needs rasterio and the Falchi et al. 2016 GeoTIFF):
     python meteor_true_rate.py --shower geminids --worldatlas \\
         World_Atlas_2015/World_Atlas_2015.tif --location 55.68,12.57
   The limiting magnitude is derived from the raster at the location
   (brightness -> SQM -> NELM). --bortle is then ignored, and the Bortle
   figure printed is only a display label.

10) "What if" runs: --moon-alt/--moon-illum/--sun-alt force the sky state
    so you can see what the moon or twilight would cost you:
      python meteor_true_rate.py --shower geminids \\
          --datetime 2026-12-14T01:00 --location koebenhavn --bortle 4 \\
          --moon-alt 60 --moon-illum 1 --seed 1
    A high full moon cuts the limiting magnitude by 2.2 (to 4.1) and the
    rate from about 92 to about 22 meteors/hour, compared with the same
    command without the two moon options (the real moon is below the
    horizon then).

Caveats worth knowing (see the comments in the code for sources):
  * Rates for radiant altitudes below 10 deg are flagged as unreliable
    (sin h_R correction; the IMO Handbook recommends >= 20 deg).
  * Bortle-table limiting magnitudes (--bortle) and World Atlas ones
    are not on exactly the same scale at the dark end; do not compare
    a Bortle run with a World Atlas run quantitatively.
  * The World Atlas gives no sky darker than the natural floor
    (SQM 22.00, NELM about 6.62).
"""

from __future__ import annotations

import argparse
import copy
import functools
import math
import os
import sys
from dataclasses import dataclass
from datetime import timezone as dt_timezone, datetime as dt_datetime, timedelta as dt_timedelta, time as dt_time
from zoneinfo import ZoneInfo

import numpy as np
from astropy.coordinates import EarthLocation, AltAz, SkyCoord, get_body, get_sun, GeocentricTrueEcliptic
from astropy.time import Time, TimeDelta
import astropy.units as u
from astropy.utils import iers as _iers

# Earth-orientation data (UT1-UTC, polar motion). By default astropy downloads
# finals2000A.all from IERS whenever its cached copy is older than 30 days.
# The table bundled with astropy (package 'astropy-iers-data') is plenty:
# UT1-UTC is always < 0.9 s, i.e. < 0.004 deg on the sky, irrelevant for
# meteor rates. Update the bundled copy with: pip install -U astropy-iers-data
_iers.conf.auto_download = False
_iers.conf.auto_max_age = None      # never refuse an old bundled table (no download needed)
_iers.conf.iers_degraded_accuracy = "ignore"   # dates beyond the table: extrapolate silently
import warnings as _warnings
from erfa import ErfaWarning as _ErfaWarning
# far-future dates: leap seconds unknown ("dubious year") and polar motion
# extrapolated -- both far below anything that matters here
_warnings.filterwarnings("ignore", category=_ErfaWarning, message=".*dubious year.*")
_warnings.filterwarnings("ignore", message="Tried to get polar motions for times after IERS data is valid.*")


# ---------------------------------------------------------------------------
# Language support (--language english|dansk). All runtime messages, prompts
# and plot labels go through tr(); English is the default. The --help text is
# English only. To add a language, add a third entry to each tuple.
# ---------------------------------------------------------------------------
_LANG_INDEX = {"en": 0, "da": 1}
_LANG = "en"

_LANGUAGE_ALIASES = {
    "en": "en", "english": "en", "engelsk": "en",
    "da": "da", "dansk": "da", "danish": "da",
}

_MESSAGES: dict[str, tuple[str, str]] = {
    # --- sky brightness / World Atlas -----------------------------------
    "err_rasterio": (
        "--worldatlas requires the 'rasterio' package: conda install -c conda-forge rasterio",
        "--worldatlas kræver pakken 'rasterio': conda install -c conda-forge rasterio"),
    "err_outside_raster": (
        "--worldatlas: coordinates ({lat:.4f}, {lon:.4f}) lie outside the raster "
        "(bounds: {bounds}). Use a location inside the raster, or drop --worldatlas.",
        "--worldatlas: koordinaterne ({lat:.4f}, {lon:.4f}) ligger uden for rasteret "
        "(grænser: {bounds}). Brug en lokation inde i rasteret, eller udelad --worldatlas."),
    "err_nodata": (
        "--worldatlas: no valid data at ({lat:.4f}, {lon:.4f}) "
        "(raster value {val}, nodata={nodata}). Use a nearby location, or drop --worldatlas.",
        "--worldatlas: ingen gyldige data ved ({lat:.4f}, {lon:.4f}) "
        "(rasterværdi {val}, nodata={nodata}). Brug en lokation i nærheden, eller udelad --worldatlas."),
    "bortle_prompt_intro": (
        "Enter either an exact Bortle value (1-9), or one of the following keywords:",
        "Angiv enten en præcis Bortle-værdi (1-9), eller et af følgende stikord:"),
    "bortle_prompt_input": (
        "Bortle value or keyword (or 'q' for the default 4.0): ",
        "Bortle-værdi eller stikord (eller 'q' for standard 4.0): "),
    "bortle_not_understood": (
        "Not understood -- try again.",
        "Ikke forstået -- prøv igen."),
    "warn_no_atlas": (
        "WARNING: --worldatlas not given, and the default path '{path}' does not exist.",
        "ADVARSEL: --worldatlas er ikke angivet, og standardstien '{path}' findes ikke."),
    "atlas_download": (
        "Download the Falchi et al. 2016 World Atlas GeoTIFF from https://doi.org/10.5880/GFZ.1.4.2016.001",
        "Hent Falchi et al. 2016 World Atlas GeoTIFF fra https://doi.org/10.5880/GFZ.1.4.2016.001"),
    "atlas_unzip": (
        "(unzip World_Atlas_2015.zip so that the file ends up at '{path}') for automatic lookup.",
        "(pak World_Atlas_2015.zip ud, så filen ligger på '{path}') for automatisk opslag."),
    "noninteractive_bortle": (
        "Non-interactive run -- falling back to Bortle 4.0 (average suburb).",
        "Ikke-interaktiv kørsel -- falder tilbage til Bortle 4.0 (gennemsnitlig forstad)."),
    # --- location ---------------------------------------------------------
    "err_loc_not_understood": (
        "--location {loc!r} not understood, and Nominatim geocoding found nothing. "
        "Use 'lat,lon[,height_m]', or one of: {names}",
        "--location {loc!r} er ikke forstået, og Nominatim fandt intet. "
        "Brug 'lat,lon[,højde_m]', eller en af: {names}"),
    "nominatim_single": (
        "--location {loc!r} resolved via Nominatim -> {name}",
        "--location {loc!r} slået op via Nominatim -> {name}"),
    "nominatim_multi_auto": (
        "Multiple matches for {loc!r} via Nominatim -- non-interactive run, "
        "using the first (highest 'importance'): {name}",
        "Flere match for {loc!r} via Nominatim -- ikke-interaktiv kørsel, "
        "bruger første (højeste 'importance'): {name}"),
    "nominatim_multi": (
        "Multiple matches for {loc!r} via Nominatim:",
        "Flere match for {loc!r} via Nominatim:"),
    "nominatim_choose": (
        "Choose 1-{n} (Enter = 1): ",
        "Vælg 1-{n} (Enter = 1): "),
    "warn_ip_failed": (
        "WARNING: could not geolocate by IP (no internet connection, or ip-api.com "
        "unavailable) -- falling back to the default location (Copenhagen). "
        "Use --location to give a location manually.",
        "ADVARSEL: kunne ikke IP-geolokalisere (ingen internetforbindelse, eller "
        "ip-api.com utilgængelig) -- falder tilbage til standardlokation (København). "
        "Brug --location for at angive en lokation manuelt."),
    "loc_from_scenario": (
        "All scenarios give their own location; using the first ('{name}') as the main "
        "location instead of guessing yours from your IP address.",
        "Alle scenarier har deres egen lokation; bruger den første ('{name}') som "
        "hovedlokation i stedet for at gætte din ud fra din IP-adresse."),
    "ip_guess": (
        "Location guessed from IP: {name} ({lat:.4f}, {lon:.4f}).",
        "Lokation gættet ud fra IP: {name} ({lat:.4f}, {lon:.4f})."),
    "ip_accept": (
        "Press Enter to accept, or enter a location manually: ",
        "Tryk Enter for at acceptere, eller angiv lokation manuelt: "),
    "ip_noninteractive": (
        "(Non-interactive run -- use --location to override.)",
        "(Ikke-interaktiv kørsel -- brug --location for at overstyre.)"),
    # --- plots --------------------------------------------------------------
    "plot_zhr_label": (
        "Theoretical maximum (\"ZHR\")",
        "Teoretisk maksimum (\"ZHR\")"),
    "plot_median_label": ("Observed number", "Observeret antal"),
    "plot_xlabel": (
        "Local time at {lat:.2f}°N, {lon:.2f}°E ({off})",
        "Lokal tid ved {lat:.2f}°N, {lon:.2f}°E ({off})"),
    "plot_xlabel_multi": (
        "Local time at {lat:.2f}°N, {lon:.2f}°E ({offs})",
        "Lokal tid ved {lat:.2f}°N, {lon:.2f}°E ({offs})"),
    "warn_tz_unknown": (
        "WARNING: could not determine the time zone of scenario(s) {names}; showing "
        "them in {tz}. Add tz=<IANA name> to the scenario (e.g. tz=Asia/Shanghai) or "
        "install the package 'timezonefinder' (pip install timezonefinder) to get each "
        "place's own local time.",
        "ADVARSEL: kunne ikke bestemme tidszonen for scenarie(rne) {names}; viser dem i "
        "{tz}. Tilføj tz=<IANA-navn> til scenariet (fx tz=Asia/Shanghai) eller installér "
        "pakken 'timezonefinder' (pip install timezonefinder) for at få hvert steds egen "
        "lokale tid."),
    "err_scn_tz": (
        "Unknown time zone tz={tz!r} in scenario '{name}' (expected an IANA name such as "
        "Europe/Copenhagen).",
        "Ukendt tidszone tz={tz!r} i scenarie '{name}' (forventede et IANA-navn som "
        "Europe/Copenhagen)."),
    "plot_saved": ("\nPlot saved to {path}", "\nPlot gemt i {path}"),
    "plot_zhr_band_label": (
        "ZHR uncertainty: height/width",
        "ZHR-usikkerhed: højde/bredde"),
    "plot_zhr_peak_label": (
        "ZHR peak time uncertainty",
        "ZHR peak tids-usikkerhed"),
    "zhr_unc_note": (
        "Note: the rate is computed for the most likely ZHR curve (dashed). The peak's height and time are uncertain (orange, 16th-84th pct):\n"
        "the peak may come a few hours earlier or later, so the rate can be noticeably higher or lower than shown.",
        "Bemærk: Raten er beregnet for den mest sandsynlige ZHR-kurve (stiplet). Toppens højde og tidspunkt er usikre (orange, 16.-84. percentil):\n"
        "toppen kan komme et par timer før eller efter, og raten kan derfor blive en del højere eller lavere end vist."),
    "rep_zhr_unc_peak": ("Peak time:", "Toppens tidspunkt:"),
    "rep_zhr_unc_peak_line": (
        "{t}  (16th-84th pct: {a} - {b})",
        "{t}  (16.-84. percentil: {a} - {b})"),
    "rep_zhr_unc_height": ("Peak ZHR:", "Top-ZHR:"),
    "rep_zhr_unc_height_line": (
        "{z:.0f}  (16th-84th pct: {lo:.0f} - {hi:.0f})",
        "{z:.0f}  (16.-84. percentil: {lo:.0f} - {hi:.0f})"),
    "rep_zhr_unc_warn": (
        "  The rates below are for the most likely ZHR curve; the curve itself is uncertain\n"
        "  (see above), so the real rate can be noticeably higher or lower.",
        "  Raterne nedenfor gælder den mest sandsynlige ZHR-kurve; selve kurven er usikker\n"
        "  (se ovenfor), så den faktiske rate kan blive en del højere eller lavere."),
    "rep_prediction": ("Prediction:", "Prognose:"),
    "tn_unc_warn": (
        "  The rates above are for the most likely ZHR curves; the curves themselves are\n"
        "  uncertain, so the real rates can be noticeably higher or lower.",
        "  Raterne ovenfor gælder de mest sandsynlige ZHR-kurver; selve kurverne er\n"
        "  usikre, så de faktiske rater kan blive en del højere eller lavere."),
    "tn_unc_header": (
        "Uncertainty of the ZHR peaks in the window (16th-84th pct):",
        "Usikkerhed på ZHR-toppene i perioden (16.-84. percentil):"),
    "tn_unc_line": (
        "  {name:<24} peak {t} ({a} - {b}),  peak ZHR {z:.0f} ({lo:.0f} - {hi:.0f})",
        "  {name:<24} top {t} ({a} - {b}),  top-ZHR {z:.0f} ({lo:.0f} - {hi:.0f})"),
    "rep_prediction_line": (
        "{src} (lambda_max={lam:.2f}{zhr})  [{path}]",
        "{src} (lambda_max={lam:.2f}{zhr})  [{path}]"),
    "warn_predictions_bad": (
        "WARNING: could not read prediction file {path}: {err}. Using built-in values.",
        "ADVARSEL: kunne ikke læse prognosefilen {path}: {err}. Bruger indbyggede værdier."),
    "plot_start": (
        "\nPlotting from {a} to {b} ({n} steps)...",
        "\nPlotter fra {a} til {b} ({n} trin)..."),
    "ylabel_count": (
        "Number of meteors per {m:g} min",
        "Antal meteorer pr. {m:g} min"),
    "ylabel_rate": ("Rate (meteors / hour)", "Rate (meteorer / time)"),
    "ylabel_rate_all": ("Rate (meteors / hour, all showers)", "Rate (meteorer / time, alle sværme)"),
    "title_single": (
        "{shower} - expected number of meteors seen per {m:g} min",
        "{shower} - forventet antal meteorer set pr. {m:g} min"),
    "title_tonight": ("What is up? ({desc})", "Hvad er der at se? ({desc})"),
    "label_all_showers": ("All showers (sum)", "Alle sværme (sum)"),
    # --- tonight mode ---------------------------------------------------------
    "tn_location": ("Location: ", "Lokation: "),
    "tn_window": ("Window:   ", "Vindue:   "),
    "tn_header": (
        "Active showers + sporadic sources in the window (median rate, meteors/hour):",
        "Aktive sværme + sporadiske kilder i vinduet (median-rate, meteorer/time):"),
    "tn_peak": (
        "  {name:28s} peak ~{hr:5.1f}/hour at {when}",
        "  {name:28s} top ~{hr:5.1f}/time ved {when}"),
    "tn_none": (
        "  (none of the implemented showers contribute noticeably in this window)",
        "  (ingen af de implementerede sværme bidrager mærkbart i dette vindue)"),
    "tn_note": (
        "NOTE: now also includes the sporadic background (apex, antihelion, helion -- see "
        "SPORADIC_SOURCES), but WITHOUT the toroidal sources (not properly modelled in the "
        "literature yet) and WITHOUT the sporadic background's own seasonal variation (held "
        "constant here). The real count is therefore still somewhat larger than shown, but "
        "the gap is now much smaller than before.",
        "NOTE: inkluderer nu også sporadisk baggrund (apex, antihelion, helion -- se "
        "SPORADIC_SOURCES), men UDEN toroidal-kilderne (ikke ordentligt modelleret i "
        "litteraturen endnu) og UDEN sporadikkens egen sæsonvariation (holdt konstant "
        "her). Det reelle antal er derfor stadig lidt større end vist, men gabet er nu "
        "meget mindre end før."),
    # --- single-shower report ----------------------------------------------------
    "rep_shower": ("Shower:", "Sværm:"),
    "rep_time": ("Time:", "Tid:"),
    "rep_location": ("Location:", "Lokation:"),
    "rep_zhr": ("ZHR (at this time):", "ZHR (nu):"),
    "rep_zhr_curve": (
        "  (activity curve, peak ZHR={peak:g} at solar longitude {lam:.1f})",
        "  (aktivitetskurve, top-ZHR={peak:g} ved sollængde {lam:.1f})"),
    "rep_perseid_note": (
        "  NOTE: IMO's 2026 calendar (Maslov modelling) expects the normal annual Perseid\n"
        "  activity (outside dust-trail encounters) to be notably lower than the traditional ZHR=100 used above -- no replacement\n"
        "  figure given. Consider an explicit --zhr-peak override for 2026-specific work.",
        "  NOTE: IMO's 2026-kalender (Maslovs modellering) forventer, at Perseidernes normale\n"
        "  årlige aktivitet (uden for støvspor) bliver tydeligt lavere end den traditionelle ZHR=100 brugt ovenfor -- der\n"
        "  gives ingen erstatningsværdi. Overvej en eksplicit --zhr-peak for 2026-specifikt arbejde."),
    "rep_radiant": ("Radiant altitude:", "Radianthøjde:"),
    "rep_radiant_below": (
        "  (below horizon -> 0 meteors)",
        "  (under horisonten -> 0 meteorer)"),
    "rep_radiant_deg": ("{v:+.1f} deg", "{v:+.1f} grader"),
    "warn_radiant_low": (
        "  WARNING: radiant altitude < 10 deg. The sin(h_R) correction (IMO Handbook, valid 10-90 deg)\n"
        "  is unreliable here, so the rate is uncertain. IMO recommends radiant altitude >= 20 deg.",
        "  ADVARSEL: radianthøjde < 10 grader. sin(h_R)-korrektionen (IMO Handbook, gyldig 10-90 grader)\n"
        "  er upålidelig her, så raten er usikker. IMO anbefaler radianthøjde >= 20 grader."),
    "rep_sun": ("Sun:", "Sol:"),
    "rep_sun_alt": ("alt {v:+.1f} deg", "højde {v:+.1f} grader"),
    "rep_sun_dark": ("  (fully dark)", "  (helt mørkt)"),
    "rep_sun_twilight": (
        "  (twilight/daylight, -{loss:.1f} mag)",
        "  (tusmørke/dagslys, -{loss:.1f} mag)"),
    "rep_moon": ("Moon:", "Måne:"),
    "rep_moon_line": (
        "alt {alt:+.1f} deg, {pct:.0f}% illuminated",
        "højde {alt:+.1f} grader, {pct:.0f}% belyst"),
    "rep_moon_below": (
        "  (below horizon, no effect)",
        "  (under horisonten, ingen effekt)"),
    "rep_lm": ("Limiting magnitude:", "Grænsemagnitude:"),
    "bortle_note_atlas": ("World Atlas -> Bortle~{b:.1f}", "World Atlas -> Bortle~{b:.1f}"),
    "bortle_note_table": ("Bortle {b:g}", "Bortle {b:g}"),
    "rep_lm_detail": (
        "({note}, moon loss {moon:.2f} mag, sun loss {sun:.2f} mag)",
        "({note}, tab fra måne {moon:.2f} mag, tab fra sol {sun:.2f} mag)"),
    "rep_vis": ("Visible sky fraction:", "Synlig himmel:"),
    "rep_hr": ("Expected hourly rate:", "Forventet timerate:"),
    "rep_hr_unit": ("{v:.1f} meteors/hour", "{v:.1f} meteorer/time"),
    "rep_pct_label": ("  16th - 84th pct:", "  16.-84. percentil:"),
    "rep_meanstd_label": ("  mean +/- std:", "  middel +/- std:"),
    "rep_meanstd": (
        "{m:.1f} +/- {s:.1f}  (for reference; distribution is skewed)",
        "{m:.1f} +/- {s:.1f}  (til reference; fordelingen er skæv)"),
    "rep_count_det": (
        "Expected count in {m:g} min: {lam:.1f}  "
        "(Poisson std ~= {sd:.1f}; no rate-uncertainty MC in --deterministic mode)",
        "Forventet antal på {m:g} min: {lam:.1f}  "
        "(Poisson-std ~= {sd:.1f}; ingen Monte Carlo af rate-usikkerhed i --deterministic-tilstand)"),
    "rep_count": (
        "Expected COUNT in a {m:g}-minute session: {c:.0f}  (16th-84th pct: {lo:.0f} - {hi:.0f})",
        "Forventet ANTAL i en session på {m:g} minutter: {c:.0f}  (16.-84. percentil: {lo:.0f} - {hi:.0f})"),
    "rep_count_note": (
        "  includes both rate uncertainty AND Poisson counting noise.",
        "  inkluderer både usikkerhed på raten OG Poisson-tællestøj."),
    # --- argument checking ------------------------------------------------------------
    "err_dt_pair": (
        "--datetime1 and --datetime2 must be given together (or not at all).",
        "--datetime1 og --datetime2 skal angives sammen (eller slet ikke)."),
    "err_unknown_shower": (
        "Unknown shower '{shower}'. Known showers: {names}\n"
        "(Or supply --ra, --dec, --zhr and --r manually for a shower not in the list.)",
        "Ukendt sværm '{shower}'. Kendte sværme: {names}\n"
        "(Eller angiv --ra, --dec, --zhr og --r manuelt for en sværm, der ikke er på listen.)"),
    "err_zhr_exclusive": (
        "--zhr-peak and --zhr are mutually exclusive.",
        "--zhr-peak og --zhr kan ikke bruges samtidig."),
    "err_zhrpeak_nocurve": (
        "--zhr-peak requires a shower with a fitted activity curve; '{shower}' has none.",
        "--zhr-peak kræver en sværm med en tilpasset aktivitetskurve; '{shower}' har ingen."),
    "err_scn_syntax": (
        "--scenario must look like 'Name:key=val;key=val;...', got: {s!r}",
        "--scenario skal se ud som 'Navn:nøgle=værdi;nøgle=værdi;...', fik: {s!r}"),
    "err_scn_pair": (
        "--scenario field must be key=value, got: {pair!r} (in {s!r})",
        "--scenario-felt skal være nøgle=værdi, fik: {pair!r} (i {s!r})"),
    "err_scn_unknown": (
        "--scenario field '{k}' not recognized. Allowed: location, tz, {allowed}",
        "--scenario-feltet '{k}' er ikke genkendt. Tilladt: location, tz, {allowed}"),
    "warn_scn_bortle": (
        "WARNING: scenario '{name}' sets bortle=, but World Atlas is active and "
        "takes precedence -- bortle is ignored. Use location= to change the sky brightness.",
        "ADVARSEL: scenarie '{name}' angiver bortle=, men World Atlas er aktiv og "
        "har forrang -- bortle ignoreres. Brug location= for at ændre himlens lysstyrke."),
}


def set_language(name: str) -> None:
    global _LANG
    _LANG = _LANGUAGE_ALIASES[name.strip().lower()]


def language_arg(value: str) -> str:
    """argparse type for --language: accepts english/dansk and common synonyms."""
    key = value.strip().lower()
    if key not in _LANGUAGE_ALIASES:
        raise argparse.ArgumentTypeError(
            f"unknown language {value!r}; use one of: english, dansk (also en, da, danish, engelsk)")
    return _LANGUAGE_ALIASES[key]


def tr(key: str, **kw) -> str:
    text = _MESSAGES[key][_LANG_INDEX[_LANG]]
    return text.format(**kw) if kw else text


# ---------------------------------------------------------------------------
# Uncertainty of the ZHR curve itself (only drawn/reported, never folded into
# the rate, which is always computed for the most likely curve)
# ---------------------------------------------------------------------------
# sigma_lambda:  1-sigma uncertainty of the solar longitude of the peak, deg
# sigma_b_rel:   relative 1-sigma uncertainty of the primary component's slopes B
# sigma_ln_zhr:  1-sigma of ln(total activity) (log-normal; height follows B so
#                that height/width, i.e. the total activity, is what varies)
# All three DEFAULTS are the AUTHOR'S OWN ROUND ESTIMATES, not derived from data:
#   sigma_lambda 0.10: the IMO 2027 calendar's stated timing uncertainty for the
#                      Quadrantids (~2.5 h), used as a generic default;
#   sigma_b_rel  0.20: Jenniskens (1994) B = 2.5 +/- 0.5 for the Quadrantids,
#                      used as a generic relative value;
#   sigma_ln_zhr 0.30: chosen so that IMO's "60-200 around 80" for the
#                      Quadrantids puts 60 at -1 sigma (200 then is +3 sigma).
# A shower entry in SHOWERS, or in a predictions file (see below), may set any
# of these keys to override the default for that shower.
DEFAULT_ZHR_UNCERTAINTY: dict[str, float] = {"sigma_lambda": 0.10, "sigma_b_rel": 0.20, "sigma_ln_zhr": 0.30}

# Yearly predictions (e.g. from the IMO Meteor Shower Calendar) live in
# predictions/<year>.json next to this script, or in a file given with
# --predictions. Format:
#   {"source": "IMO Meteor Shower Calendar 2027",
#    "showers": {"quadrantids": {"lambda_max": 283.15, "zhr_peak": 80,
#                                "sigma_lambda": 0.10, "note": "..."}}}
# Recognised keys per shower: lambda_max (J2000, deg; moves the primary
# component's peak), zhr_peak (TOTAL peak ZHR, like --zhr-peak), b_rise,
# b_decline, r, and the sigma_* keys above. Anything not given keeps its
# built-in value. The year is that of the shower's peak nearest the chosen time.
PREDICTIONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "predictions")


def load_predictions(path: str) -> dict | None:
    import json
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data.get("showers"), dict):
            raise ValueError("no 'showers' object")
        return data
    except (OSError, ValueError) as err:
        print(tr("warn_predictions_bad", path=path, err=err))
        return None

# ---------------------------------------------------------------------------
# Shower database
# ---------------------------------------------------------------------------
# ra/dec:        radiant position at peak, J2000, degrees
# zhr:           peak ZHR of the PRIMARY/sharp component ONLY. The shower's
#                total peak ZHR (the number IMO and others quote) is this plus
#                the extra_components at lambda_max; use --zhr-peak to set the
#                total.
# r:             population index at peak
# lambda_max:    solar longitude (deg, equinox of date, J2000 REFERENCE
#                FRAME) of the primary component's ZHR maximum
# b_rise/b_decl: slope of the double-exponential activity profile
#                (Jenniskens 1994): ZHR(lambda) = zhr * 10**(-b*|lambda-lambda_max|)
# extra_components: optional list of additional components (same form),
#                summed with the primary. Typically a BROAD component: part
#                of the shower itself (older, more dispersed meteoroids of the
#                same stream), which Jenniskens (1994) calls "background". It
#                is NOT the sporadic background (meteors from no shower at
#                all), which is modelled separately in SPORADIC_SOURCES.
#
# GENERAL SOURCING NOTE: several showers below were updated by fitting or
# adapting Jenniskens, P. (1994), "Meteor stream activity I. The annual
# streams", A&A 287, 990-1013 (Tables 3a/3b/3c). That paper's Table 3b
# caption states its lambda_max values are for EQUINOX B1950.0 -- +0.70 deg
# has been added throughout to convert to J2000 (general precession
# ~0.0140 deg/year * 50 years).
SHOWERS: dict[str, dict[str, float]] = {
    "quadrantids":              {"ra": 232.0, "dec":  45.0, "zhr": 110.0, "r": 2.1,
                                  "lambda_max": 283.00, "b_rise": 2.5, "b_decline": 2.5,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "QUA" (Quadrantids), sol_max=283.00 (J2000, no epoch
                                  # correction needed -- already modern), r=2.1. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=283.32, r=2.1). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Table 3c. Jenniskens' "Boo"
                                  # (Bootids) IS the Quadrantids -- the radiant sits in the
                                  # now-defunct constellation Quadrans Muralis, on the Bootes
                                  # border. lambda_max: 282.62 (B1950.0) + 0.70 -> 283.32
                                  # (J2000). Peak: ZHRmax=110+/-20, B=2.5+/-0.5 (symmetric).
                                  # Broad component (Jenniskens: "background"): ZHRmax=20+/-4, B+=0.37+/-0.10, B-=~0.45.
                                  "extra_components": [
                                      {"zhr": 20.0, "lambda_max": 283.32, "b_rise": 0.37, "b_decline": 0.45},
                                  ]},
    "lyrids":                   {"ra": 272.0, "dec":  33.0, "zhr": 18.0, "r": 2.1,
                                  "lambda_max": 32.40, "b_rise": 0.22, "b_decline": 0.22,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "LYR" (April Lyrids), sol_max=32.40 (J2000, no epoch
                                  # correction needed -- already modern), r=2.1. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=32.40, r=2.1). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Table 3b (symmetric).
                                  # lambda_max: 31.7 (B1950.0) + 0.70 -> 32.40 (J2000).
                                  # zhr kept at 18 (modern typical peak, e.g. IMO calendar)
                                  # rather than the table's stale 12.8.
                                  },
    "eta-aquariids":            {"ra": 338.0, "dec":  -1.0, "zhr": 70.0, "r": 2.1,
                                  "lambda_max": 46.00, "b_rise": 0.104, "b_decline": 0.065,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "ETA" (eta Aquariids), sol_max=46.00 (J2000, no epoch
                                  # correction needed -- already modern), r=2.1. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=45.50, r=2.46). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Egal, Brown, Rendtel, Campbell-Brown & Wiegert
                                  # (2020), A&A 640, A58 (arXiv:2006.08576), Table 2, VMDB row.
                                  # ZHRm=70 matches the paper's own "typical maximum ZHRv rates
                                  # vary around an average of 65 to 70". lambda_max=45.5 kept
                                  # at the long-established consensus peak location. r=2.46 is
                                  # the paper's assumed mass index.
                                  # NOTE: the source paper prefers a two-boundary "plateau"
                                  # model near the peak, not implemented here (would need a
                                  # new shower "type") -- this is a deliberate simplification
                                  # to the plain double-exponential using the paper's non-
                                  # plateau Bp/Bm fit instead.
                                  },
    "alpha-capricornids":       {"ra": 305.0, "dec":  -9.0, "zhr":   5, "r": 2.5,
                                  "lambda_max": 127.10, "b_rise": 0.05, "b_decline": 0.05,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "CAP" (alpha Capricornids), sol_max=127.10 (J2000, no epoch
                                  # correction needed -- already modern), r=2.5. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=122.40, r=2.5). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # lambda_max corrected: was erroneously identical to
                                  # southern-delta-aquariids' value (copy-paste bug). Correct
                                  # value from Jenniskens (1994) Table 3b ("Cap"): 121.7
                                  # (B1950.0) + 0.70 -> 122.40 (J2000).
                                  },
    "southern-delta-aquariids": {"ra": 340.0, "dec": -16.4, "zhr":  25, "r": 2.3,
                                  "lambda_max": 125.50, "b_rise": 0.10, "b_decline": 0.10,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "SDA" (Southern delta Aquariids), sol_max=125.50 (J2000, no epoch
                                  # correction needed -- already modern), r=2.3. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=125.60, r=2.5). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # lambda_max corrected (same copy-paste bug as above).
                                  # Jenniskens (1994) Table 3b ("dAZ"): 124.9 (B1950.0) + 0.70
                                  # -> 125.60 (J2000).
                                  },
    "perseids":                 {"ra":  48.0, "dec":  58.0, "zhr": 86.3, "r": 2,
                                  "lambda_max": 140.40, "b_rise": 0.33, "b_decline": 0.29,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "PER" (Perseids), sol_max=140.40 (J2000, no epoch
                                  # correction needed -- already modern), r=2. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=139.59, r=2.2). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: nonlinear least-squares fit (log-space) of a
                                  # double-exponential to the 10-year (2009-2019) average ZHR
                                  # curve from Stellar Discovery, itself sourced from IMO's
                                  # observer-submitted rate database. Fit RMS ~0.12 (log10).
                                  # AMPLITUDE RESCALED by k=100/96.1 (from the ACTUAL combined-
                                  # curve peak of the raw fit, not the primary amplitude alone)
                                  # to match ~100-106 typical peak-ZHR (Wikipedia). Both
                                  # components scaled by the same k, so FWHM is preserved
                                  # exactly. Cross-check: Moorhead et al. (2019,
                                  # arXiv:1910.10729), B=0.35 at lambda_max=140.05 -- close.
                                  # NOT the "Perseid Filament"/"Nodal Blanket" of Jenniskens
                                  # et al. (1998, MNRAS 301, 941) -- those were a transient
                                  # 1988-1996 episode, far sharper (B~15, B~6) than either
                                  # component here.
                                  # 2026-specific caveats (IMO 2026 Meteor Shower Calendar):
                                  # Maslov's dust-trail modelling expects the normal annual activity
                                  # "notably lower than the usually quoted ZHR of 100"; a
                                  # Jenniskens (2006) filament encounter near lambda=139.97
                                  # (~2026-08-13 01:00 UT +/-5h) with ZHR<=43 is also possible.
                                  # Use --zhr-peak to rescale just the primary component for a
                                  # specific-year forecast.
                                  "extra_components": [
                                      {"zhr": 18.0, "lambda_max": 135.11, "b_rise": 0.027, "b_decline": 0.025},
                                  ]},
    "orionids":                 {"ra":  95.0, "dec":  15.8, "zhr": 34.0, "r": 2.2,
                                  "lambda_max": 209.00, "b_rise": 0.075, "b_decline": 0.092,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "ORI" (Orionids), sol_max=209.00 (J2000, no epoch
                                  # correction needed -- already modern), r=2.2. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=209.38, r=2.59). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: nonlinear least-squares fit (log-space) to data
                                  # points digitized from Egal et al. (2020), A&A 640, A58,
                                  # Fig. 5 (the VMDB 2002-2019 average activity curve; points
                                  # eyeballed across four overlaid datasets, so approximate).
                                  # Fit RMS ~0.12 (log-space) -- a good fit, and closely
                                  # confirms the paper's own Table 2 VMDB row (lambda_max and
                                  # b_rise match almost exactly). r=2.59 (paper's mass index)
                                  # unchanged.
                                  },
    "southern-taurids":         {"ra":  56.0, "dec":  13.0, "zhr":   5, "r": 2.3,
                                  "lambda_max": 216.00, "b_rise": 0.026, "b_decline": 0.026},
    "northern-taurids":         {"ra":  58.0, "dec":  22.2, "zhr":   5, "r": 2.3,
                                  "lambda_max": 224.50, "b_rise": 0.026, "b_decline": 0.026,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "NTA" (Northern Taurids), sol_max=224.50 (J2000, no epoch
                                  # correction needed -- already modern), r=2.3. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=230.00, r=2.3). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "STA" (Southern Taurids), sol_max=216.00 (J2000, no epoch
                                  # correction needed -- already modern), r=2.3. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=219.70, r=2.3). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Southern/Northern Taurids b=0.026 CONFIRMED against
                                  # Jenniskens (1994) Table 3b ("Tau", combined N+S): exact
                                  # match. RA/Dec here reflect the modern N/S split.
                                  },
    "leonids":                  {"ra": 153.0, "dec":  22.0, "zhr": 23.0, "r": 2.9,
                                  "lambda_max": 235.00, "b_rise": 0.39, "b_decline": 0.39,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "LEO" (Leonids), sol_max=235.00 (J2000, no epoch
                                  # correction needed -- already modern), r=2.9. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=235.10, r=2.5). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Table 3c. lambda_max: 234.4
                                  # (B1950.0) + 0.70 -> 235.10 (J2000). Peak: ZHRmax=23+/-6,
                                  # B=0.39+/-0.08 (symmetric). Broad component (Jenniskens:
                                  # "background"): ZHRmax=4+/-1,
                                  # B+=0.025, B-=">0.15" (lower bound only, poorly constrained).
                                  # Models ordinary annual activity only -- NOT storm years
                                  # (1966, 1999, 2001); use --zhr for a specific storm forecast.
                                  "extra_components": [
                                      {"zhr": 4.0, "lambda_max": 235.10, "b_rise": 0.025, "b_decline": 0.15},
                                  ]},
    "geminids":                 {"ra": 112.0, "dec":  33.0, "zhr": 114.5, "r": 1.9,
                                  "lambda_max": 262.00, "b_rise": 0.32, "b_decline": 0.81,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "GEM" (Geminids), sol_max=262.00 (J2000, no epoch
                                  # correction needed -- already modern), r=1.9. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=262.20, r=2.6). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Table 3c for the overall
                                  # structure (peak + broad component, both centered at the same
                                  # lambda_max). AMPLITUDE RESCALED by k=142.4/92 to match the
                                  # average peak ZHR from Wikipedia's Geminids timeline
                                  # 2006-2025 (mean=142.4) -- the stream's core has been
                                  # measurably moving closer to Earth for decades (Ryabova &
                                  # Rendtel 2018, arXiv:1712.01516).
                                  # PEAK b_rise CORRECTED from Jenniskens' 0.59 to 0.32, based
                                  # on two independent confirmations: a direct fit to 2015 VMDB
                                  # data (Miskotte 2016, eMeteorNews) gives b_rise=0.32; and
                                  # Uchiyama (2010, WGN 38:1), fitting a Lorentz profile to
                                  # 1993-2007 VMDB data (72421 Geminids), gives an equivalent
                                  # b_rise~0.315 at magnitude 0 -- both independently land near
                                  # 0.32 against different datasets/decades/methods, versus
                                  # Jenniskens' much steeper 0.59. b_decline=0.81 is bracketed
                                  # by both newer estimates (0.77-1.01) and left unchanged.
                                  # Broad component (b_rise=0.09/b_decline=0.31) is
                                  # independently confirmed by the same 2015 refit (0.096/0.41)
                                  # and left unchanged.
                                  "extra_components": [
                                      {"zhr": 27.9, "lambda_max": 262.20, "b_rise": 0.09, "b_decline": 0.31},
                                  ]},
    "gamma-velids":                {"ra": 125.0, "dec": -47.0, "zhr": 2.4, "r": 3,
                                  "lambda_max": 285.70, "b_rise": 0.12, "b_decline": 0.12,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "gVe". lambda_max: 285
                                  # (B1950.0) + 0.70 -> 285.70 (J2000). B=0.12 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "alpha-crucids":               {"ra": 192.0, "dec": -63.0, "zhr": 3, "r": 2.9,
                                  "lambda_max": 295.40, "b_rise": 0.11, "b_decline": 0.11,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "aCu". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 294.7
                                  # (B1950.0) + 0.70 -> 295.40 (J2000). ZHRmax (3) is PARENTHETICAL in the
                                  # source (less well constrained). B (0.11) is PARENTHETICAL in the source
                                  # (less well constrained), symmetric (single value given -- no separate
                                  # rise/decline in the source). r=2.9 taken from Table 3a's magnitude
                                  # distribution index (chi) -- Jenniskens' own Table 2 treats chi as directly
                                  # comparable to r for this purpose.
                                  },
    "alpha-hydrusids":             {"ra": 133.0, "dec": -11.0, "zhr": 0.5, "r": 2.8,
                                  "lambda_max": 299.70, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "aHy". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 299
                                  # (B1950.0) + 0.70 -> 299.70 (J2000). ZHRmax upper limit is <2; zhr used
                                  # here is 1/4 of that (0.5), a deliberately conservative working estimate
                                  # (see pi-eridanids below for why: using the bare upper limit as-is caused
                                  # a visibly overstated peak for at least one other shower in this group) --
                                  # the source could not fit a real profile; true activity may be much lower,
                                  # or spurious. No B (rise/decline slope) could be fit in the source at all
                                  # (listed as '-', alongside the ZHRmax upper limit) -- b_rise/b_decline below
                                  # (0.15) is a GENERIC PLACEHOLDER (roughly the median across the other, well-
                                  # fit minor showers here), not a sourced value for this specific stream.
                                  # Treat this shower's timing/width with real skepticism. r=2.8 taken from
                                  # Table 3a's magnitude distribution index (chi) -- Jenniskens' own Table 2
                                  # treats chi as directly comparable to r for this purpose.
                                  },
    "alpha-carinids":              {"ra": 95.0, "dec": -54.0, "zhr": 2.3, "r": 2.5,
                                  "lambda_max": 311.20, "b_rise": 0.16, "b_decline": 0.16,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "aCa". lambda_max: 310.5
                                  # (B1950.0) + 0.70 -> 311.20 (J2000). B=0.16 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.5 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "delta-velids":                {"ra": 131.0, "dec": -52.0, "zhr": 0.33, "r": 3,
                                  "lambda_max": 317.70, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "dVe". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 317
                                  # (B1950.0) + 0.70 -> 317.70 (J2000). ZHRmax upper limit is <1.3; zhr used
                                  # here is 1/4 of that (0.33), a deliberately conservative working
                                  # estimate (see pi-eridanids below for why the bare upper limit is not
                                  # used directly) --
                                  # the source could not fit a real profile; true activity may be much lower,
                                  # or spurious. No B (rise/decline slope) could be fit in the source at all
                                  # (listed as '-', alongside the ZHRmax upper limit) -- b_rise/b_decline below
                                  # (0.15) is a GENERIC PLACEHOLDER (roughly the median across the other, well-
                                  # fit minor showers here), not a sourced value for this specific stream.
                                  # Treat this shower's timing/width with real skepticism. r=3 taken from Table
                                  # 3a's magnitude distribution index (chi) -- Jenniskens' own Table 2 treats
                                  # chi as directly comparable to r for this purpose.
                                  },
    "alpha-centaurids":            {"ra": 209.0, "dec": -58.0, "zhr": 7.3, "r": 2.3,
                                  "lambda_max": 319.40, "b_rise": 0.18, "b_decline": 0.18,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "aCe". lambda_max: 318.7
                                  # (B1950.0) + 0.70 -> 319.40 (J2000). B=0.18 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "omicron-centaurids":          {"ra": 177.0, "dec": -56.0, "zhr": 2.2, "r": 2.8,
                                  "lambda_max": 323.40, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "oCe". lambda_max: 322.7
                                  # (B1950.0) + 0.70 -> 323.40 (J2000). B=0.15 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.8 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "theta-centaurids":            {"ra": 210.0, "dec": -41.0, "zhr": 1.13, "r": 2.6,
                                  "lambda_max": 333.70, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "tCe". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 333
                                  # (B1950.0) + 0.70 -> 333.70 (J2000). ZHRmax upper limit is <4.5; zhr used
                                  # here is 1/4 of that (1.13), a deliberately conservative working
                                  # estimate (see pi-eridanids below for why the bare upper limit is not
                                  # used directly) --
                                  # the source could not fit a real profile; true activity may be much lower,
                                  # or spurious. No B (rise/decline slope) could be fit in the source at all
                                  # (listed as '-', alongside the ZHRmax upper limit) -- b_rise/b_decline below
                                  # (0.15) is a GENERIC PLACEHOLDER (roughly the median across the other, well-
                                  # fit minor showers here), not a sourced value for this specific stream.
                                  # Treat this shower's timing/width with real skepticism. r=2.6 taken from
                                  # Table 3a's magnitude distribution index (chi) -- Jenniskens' own Table 2
                                  # treats chi as directly comparable to r for this purpose.
                                  },
    "delta-leonids":               {"ra": 160.0, "dec": +19.0, "zhr": 1.1, "r": 3,
                                  "lambda_max": 334.70, "b_rise": 0.049, "b_decline": 0.049,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "dLe". lambda_max: 334
                                  # (B1950.0) + 0.70 -> 334.70 (J2000). B=0.049 (symmetric -- single value
                                  # given in the source, no separate rise/decline). r=3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "virginids":                   {"ra": 177.0, "dec": +6.0, "zhr": 0.38, "r": 3,
                                  "lambda_max": 339.70, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Vir". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 339
                                  # (B1950.0) + 0.70 -> 339.70 (J2000). ZHRmax upper limit is <1.5; zhr used
                                  # here is 1/4 of that (0.38), a deliberately conservative working
                                  # estimate (see pi-eridanids below for why the bare upper limit is not
                                  # used directly) --
                                  # the source could not fit a real profile; true activity may be much lower,
                                  # or spurious. No B (rise/decline slope) could be fit in the source at all
                                  # (listed as '-', alongside the ZHRmax upper limit) -- b_rise/b_decline below
                                  # (0.15) is a GENERIC PLACEHOLDER (roughly the median across the other, well-
                                  # fit minor showers here), not a sourced value for this specific stream.
                                  # Treat this shower's timing/width with real skepticism. r=3 taken from Table
                                  # 3a's magnitude distribution index (chi) -- Jenniskens' own Table 2 treats
                                  # chi as directly comparable to r for this purpose.
                                  },
    "gamma-normids":               {"ra": 249.0, "dec": -51.0, "zhr": 5.8, "r": 2.4,
                                  "lambda_max": 353.00, "b_rise": 0.19, "b_decline": 0.19,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "gNo". lambda_max: 352.3
                                  # (B1950.0) + 0.70 -> 353.00 (J2000). B=0.19 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.4 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "delta-pavonids":              {"ra": 308.0, "dec": -63.0, "zhr": 5.3, "r": 2.6,
                                  "lambda_max": 11.10, "b_rise": 0.075, "b_decline": 0.075,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "dPa". lambda_max: 370.4
                                  # (B1950.0) + 0.70 -> 11.10 (J2000). B=0.075 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.6 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "mu-virginids":                {"ra": 227.0, "dec": -7.0, "zhr": 2.2, "r": 3,
                                  "lambda_max": 39.70, "b_rise": 0.045, "b_decline": 0.045,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "mVi". lambda_max: 39
                                  # (B1950.0) + 0.70 -> 39.70 (J2000). B=0.045 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "beta-corona-australids":      {"ra": 284.0, "dec": -40.0, "zhr": 0.75, "r": 3.1,
                                  "lambda_max": 55.70, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "CAu". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 55
                                  # (B1950.0) + 0.70 -> 55.70 (J2000). ZHRmax upper limit is <3; zhr used
                                  # here is 1/4 of that (0.75), a deliberately conservative working
                                  # estimate (see pi-eridanids below for why the bare upper limit is not
                                  # used directly) --
                                  # the source could not fit a real profile; true activity may be much lower,
                                  # or spurious. No B (rise/decline slope) could be fit in the source at all
                                  # (listed as '-', alongside the ZHRmax upper limit) -- b_rise/b_decline below
                                  # (0.15) is a GENERIC PLACEHOLDER (roughly the median across the other, well-
                                  # fit minor showers here), not a sourced value for this specific stream.
                                  # Treat this shower's timing/width with real skepticism. r=3.1 taken from
                                  # Table 3a's magnitude distribution index (chi) -- Jenniskens' own Table 2
                                  # treats chi as directly comparable to r for this purpose.
                                  },
    "alpha-scorpiids":             {"ra": 240.0, "dec": -25.0, "zhr": 3.2, "r": 2.5,
                                  "lambda_max": 55.90, "b_rise": 0.13, "b_decline": 0.13,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Sco". lambda_max: 55.2
                                  # (B1950.0) + 0.70 -> 55.90 (J2000). B=0.13 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.5 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "omega-scorpiids":             {"ra": 239.0, "dec": -20.0, "zhr": 5.2, "r": 3,
                                  "lambda_max": 72.60, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "oSc". lambda_max: 71.9
                                  # (B1950.0) + 0.70 -> 72.60 (J2000). B=0.15 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "daytime-arietids":            {"ra": 45.0, "dec": +23.0, "zhr": 54, "r": 1.9,
                                  "lambda_max": 78.50, "b_rise": 0.1, "b_decline": 0.1,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "ARI" (Daytime Arietids), sol_max=78.50 (J2000, no epoch
                                  # correction needed -- already modern), r=1.9. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=76.70, r=2.7). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Ari". lambda_max: 76
                                  # (B1950.0) + 0.70 -> 76.70 (J2000). B=0.1 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.7 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  # NOTE: despite the high ZHRmax=54 (one of the strongest annual streams,
                                  # normally only detected by radar), this radiant sits very close to the Sun
                                  # -- it's a genuine DAYTIME shower. This visual model will correctly predict
                                  # near-zero observed rates almost always: whenever the Sun is far enough
                                  # below the horizon for dark-sky observing, this radiant is typically also
                                  # below (or very near) the horizon, since it shares the Sun's approximate
                                  # sky position. That is expected, physically correct behaviour, not a bug.
                                  },
    "gamma-sagittarids":           {"ra": 271.0, "dec": -26.0, "zhr": 2.4, "r": 2.9,
                                  "lambda_max": 89.20, "b_rise": 0.037, "b_decline": 0.037,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Sag". lambda_max: 88.5
                                  # (B1950.0) + 0.70 -> 89.20 (J2000). B=0.037 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.9 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "tau-cetids":                  {"ra": 24.0, "dec": -12.0, "zhr": 3.6, "r": 2.5,
                                  "lambda_max": 95.70, "b_rise": 0.18, "b_decline": 0.18,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Cet". lambda_max: 95
                                  # (B1950.0) + 0.70 -> 95.70 (J2000). B=0.18 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.5 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "theta-ophiuchids":            {"ra": 249.0, "dec": -15.0, "zhr": 2.3, "r": 2.8,
                                  "lambda_max": 97.70, "b_rise": 0.037, "b_decline": 0.037,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Oph". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 97
                                  # (B1950.0) + 0.70 -> 97.70 (J2000). ZHRmax (2.3) is PARENTHETICAL in the
                                  # source (less well constrained). B (0.037) is PARENTHETICAL in the source
                                  # (less well constrained), symmetric (single value given -- no separate
                                  # rise/decline in the source). r=2.8 taken from Table 3a's magnitude
                                  # distribution index (chi) -- Jenniskens' own Table 2 treats chi as directly
                                  # comparable to r for this purpose.
                                  },
    "tau-aquariids":               {"ra": 342.0, "dec": -12.0, "zhr": 7.1, "r": 2.5,
                                  "lambda_max": 98.00, "b_rise": 0.24, "b_decline": 0.24,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "tAq". lambda_max: 97.3
                                  # (B1950.0) + 0.70 -> 98.00 (J2000). B=0.24 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.5 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "upsilon-phoenicids":          {"ra": 21.0, "dec": -43.0, "zhr": 5, "r": 3,
                                  "lambda_max": 111.20, "b_rise": 0.25, "b_decline": 0.25,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "uPh". lambda_max: 110.5
                                  # (B1950.0) + 0.70 -> 111.20 (J2000). B=0.25 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "omicron-cygnids":             {"ra": 305.0, "dec": +47.0, "zhr": 2.5, "r": 2.7,
                                  "lambda_max": 116.70, "b_rise": 0.13, "b_decline": 0.13,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "oCy". lambda_max: 116
                                  # (B1950.0) + 0.70 -> 116.70 (J2000). B=0.13 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.7 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "northern-delta-aquariids":    {"ra": 339.0, "dec": -5.0, "zhr": 1, "r": 3.3,
                                  "lambda_max": 124.10, "b_rise": 0.063, "b_decline": 0.063,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "dAN". lambda_max: 123.4
                                  # (B1950.0) + 0.70 -> 124.10 (J2000). B=0.063 (symmetric -- single value
                                  # given in the source, no separate rise/decline). r=3.3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "pisces-australids":           {"ra": 337.0, "dec": -33.0, "zhr": 2.9, "r": 3.2,
                                  "lambda_max": 136.00, "b_rise": 0.26, "b_decline": 0.26,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "PAU" (Piscis Austrinids), sol_max=136.00 (J2000, no epoch
                                  # correction needed -- already modern), r=3.2. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=124.40, r=3.2). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "PAu". lambda_max: 123.7
                                  # (B1950.0) + 0.70 -> 124.40 (J2000). ZHRmax (2.9) is PARENTHETICAL in the
                                  # source (less well constrained). B (0.26) is PARENTHETICAL in the source
                                  # (less well constrained), symmetric (single value given -- no separate
                                  # rise/decline in the source). r=3.2 taken from Table 3a's magnitude
                                  # distribution index (chi) -- Jenniskens' own Table 2 treats chi as directly
                                  # comparable to r for this purpose.
                                  },
    "southern-iota-aquariids":     {"ra": 338.0, "dec": -14.0, "zhr": 1.5, "r": 3.3,
                                  "lambda_max": 131.70, "b_rise": 0.07, "b_decline": 0.07,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "iAZ". lambda_max: 131
                                  # (B1950.0) + 0.70 -> 131.70 (J2000). B=0.07 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=3.3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "kappa-cygnids":               {"ra": 289.0, "dec": +52.0, "zhr": 2.3, "r": 2.1,
                                  "lambda_max": 145.00, "b_rise": 0.069, "b_decline": 0.069,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "KCG" (kappa Cygnids), sol_max=145.00 (J2000, no epoch
                                  # correction needed -- already modern), r=2.1. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=146.70, r=2.2). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "kCy". lambda_max: 146
                                  # (B1950.0) + 0.70 -> 146.70 (J2000). B=0.069 (symmetric -- single value
                                  # given in the source, no separate rise/decline). r=2.2 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "pi-eridanids":                {"ra": 52.0, "dec": -15.0, "zhr": 10, "r": 2.8,
                                  "lambda_max": 152.70, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "eEr". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 152
                                  # (B1950.0) + 0.70 -> 152.70 (J2000). ZHRmax upper limit is <40 (yes,
                                  # genuinely -- an unusually high, weakly-constrained ceiling for a stream
                                  # with no fitted profile at all); zhr used here is 1/4 of that (10), a
                                  # deliberately conservative working estimate. USING THE BARE UPPER LIMIT
                                  # DIRECTLY WAS TRIED FIRST and produced a clearly spurious, visible peak
                                  # (~26 August) in the combined "theoretical max" curve of tonight-mode that
                                  # doesn't appear in independent overviews (e.g. the Global Meteor Network's
                                  # yearly ZHR plot) -- a good illustration of why "at most X" must not be
                                  # read as "typically X" for an unconfirmed stream --
                                  # the source could not fit a real profile; true activity may be much lower,
                                  # or spurious. No B (rise/decline slope) could be fit in the source at all
                                  # (listed as '-', alongside the ZHRmax upper limit) -- b_rise/b_decline below
                                  # (0.15) is a GENERIC PLACEHOLDER (roughly the median across the other, well-
                                  # fit minor showers here), not a sourced value for this specific stream.
                                  # Treat this shower's timing/width with real skepticism. r=2.8 taken from
                                  # Table 3a's magnitude distribution index (chi) -- Jenniskens' own Table 2
                                  # treats chi as directly comparable to r for this purpose.
                                  },
    "gamma-doradids":              {"ra": 61.0, "dec": -50.0, "zhr": 4.8, "r": 2.8,
                                  "lambda_max": 155.70, "b_rise": 0.18, "b_decline": 0.18,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "gDo". lambda_max: 155
                                  # (B1950.0) + 0.70 -> 155.70 (J2000). B=0.18 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.8 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "aurigids":                    {"ra": 72.0, "dec": +43.0, "zhr": 9, "r": 2.6,
                                  "lambda_max": 158.60, "b_rise": 0.19, "b_decline": 0.19,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "AUR" (Aurigids), sol_max=158.60 (J2000, no epoch
                                  # correction needed -- already modern), r=2.6. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=158.20, r=2.7). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Aur". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 157.5
                                  # (B1950.0) + 0.70 -> 158.20 (J2000). ZHRmax (9) is PARENTHETICAL in the
                                  # source (less well constrained). B=0.19 (symmetric -- single value given in
                                  # the source, no separate rise/decline). r=2.7 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "kappa-aquariids":             {"ra": 338.0, "dec": -5.0, "zhr": 2.7, "r": 2.8,
                                  "lambda_max": 177.20, "b_rise": 0.11, "b_decline": 0.11,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "kAq". lambda_max: 176.5
                                  # (B1950.0) + 0.70 -> 177.20 (J2000). B=0.11 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.8 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "epsilon-geminids":            {"ra": 103.0, "dec": +28.0, "zhr": 2.9, "r": 3,
                                  "lambda_max": 206.70, "b_rise": 0.082, "b_decline": 0.082,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Eps". lambda_max: 206
                                  # (B1950.0) + 0.70 -> 206.70 (J2000). B=0.082 (symmetric -- single value
                                  # given in the source, no separate rise/decline). r=3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "leo-minorids":                {"ra": 162.0, "dec": +37.0, "zhr": 1.9, "r": 2,
                                  "lambda_max": 208.70, "b_rise": 0.14, "b_decline": 0.14,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "LMI" (Leonis Minorids), sol_max=208.70 (J2000, no epoch
                                  # correction needed -- already modern), r=2. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=209.70, r=2.7). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "LMi". lambda_max: 209
                                  # (B1950.0) + 0.70 -> 209.70 (J2000). B=0.14 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.7 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "delta-eridanids":             {"ra": 55.0, "dec": -2.0, "zhr": 0.23, "r": 2.8,
                                  "lambda_max": 228.70, "b_rise": 0.15, "b_decline": 0.15,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "dEr". lambda_max is
                                  # PARENTHETICAL in the source (less well constrained). lambda_max: 228
                                  # (B1950.0) + 0.70 -> 228.70 (J2000). ZHRmax upper limit is <0.9; zhr used
                                  # here is 1/4 of that (0.23), a deliberately conservative working
                                  # estimate (see pi-eridanids above for why the bare upper limit is not
                                  # used directly) --
                                  # the source could not fit a real profile; true activity may be much lower,
                                  # or spurious. No B (rise/decline slope) could be fit in the source at all
                                  # (listed as '-', alongside the ZHRmax upper limit) -- b_rise/b_decline below
                                  # (0.15) is a GENERIC PLACEHOLDER (roughly the median across the other, well-
                                  # fit minor showers here), not a sourced value for this specific stream.
                                  # Treat this shower's timing/width with real skepticism. r=2.8 taken from
                                  # Table 3a's magnitude distribution index (chi) -- Jenniskens' own Table 2
                                  # treats chi as directly comparable to r for this purpose.
                                  },
    "zeta-puppids":                {"ra": 117.0, "dec": -42.0, "zhr": 3.2, "r": 3.4,
                                  "lambda_max": 232.20, "b_rise": 0.13, "b_decline": 0.13,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "zPu". lambda_max: 231.5
                                  # (B1950.0) + 0.70 -> 232.20 (J2000). B=0.13 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=3.4 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "puppids-velids":              {"ra": 135.0, "dec": -46.0, "zhr": 4.5, "r": 2.9,
                                  "lambda_max": 251.70, "b_rise": 0.034, "b_decline": 0.034,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "PuV". lambda_max: 251
                                  # (B1950.0) + 0.70 -> 251.70 (J2000). B=0.034 (symmetric -- single value
                                  # given in the source, no separate rise/decline). r=2.9 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "phoenicids":                  {"ra": 18.0, "dec": -58.0, "zhr": 2.8, "r": 2.8,
                                  "lambda_max": 252.40, "b_rise": 0.3, "b_decline": 0.3,
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Pho". lambda_max: 251.7
                                  # (B1950.0) + 0.70 -> 252.40 (J2000). B=0.3 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=2.8 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "monocerotids":                {"ra": 100.0, "dec": +14.0, "zhr": 2, "r": 3,
                                  "lambda_max": 261.00, "b_rise": 0.25, "b_decline": 0.25,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "MON" (December Monocerotids), sol_max=261.00 (J2000, no epoch
                                  # correction needed -- already modern), r=3. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=260.90, r=3.5). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "Mon". lambda_max: 260.2
                                  # (B1950.0) + 0.70 -> 260.90 (J2000). B=0.25 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=3.5 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },
    "sigma-hydrids":               {"ra": 127.0, "dec": +2.0, "zhr": 2.5, "r": 3,
                                  "lambda_max": 256.00, "b_rise": 0.1, "b_decline": 0.1,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "HYD" (sigma Hydrids), sol_max=256.00 (J2000, no epoch
                                  # correction needed -- already modern), r=3. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=265.50, r=3). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  #
                                  # NAME RESOLVED (was flagged as a caution here previously): Jenniskens
                                  # (1994) prints this stream's name as "sigma Hydrusids" ("sHy"), which
                                  # would suggest the southern constellation Hydrus -- but its OWN radiant
                                  # (RA=127, DEC=+2) sits nowhere near Hydrus (a deep-southern constellation,
                                  # dec roughly -58 to -82). RA=127/DEC=+2 sits squarely in Hydra instead (the
                                  # much larger constellation straddling the celestial equator) -- so
                                  # Jenniskens' own printed name was very likely a transliteration slip for
                                  # "sigma Hydrids" (Hydra), which is exactly GMN's name for this same code.
                                  # Renamed from "sigma-hydrusids" to "sigma-hydrids" accordingly; the
                                  # earlier ~9 deg sol_max gap (256.00 vs Jenniskens' 264.80) is now read as
                                  # ordinary 1994-vs-modern measurement drift for the SAME stream, not
                                  # evidence of two different showers.
                                  # Source: Jenniskens (1994) Tables 3a/3b, code "sHy". lambda_max: 264.8
                                  # (B1950.0) + 0.70 -> 265.50 (J2000). B=0.1 (symmetric -- single value given
                                  # in the source, no separate rise/decline). r=3 taken from Table 3a's
                                  # magnitude distribution index (chi) -- Jenniskens' own Table 2 treats chi as
                                  # directly comparable to r for this purpose.
                                  },

    "ursids":                   {"ra": 223.0, "dec":  78.0, "zhr": 10.0, "r": 1.7,
                                  "lambda_max": 270.40, "b_rise": 0.9, "b_decline": 0.9,
                                  # UPDATED from the Global Meteor Network / NASA MEO
                                  # operational shower table (https://globalmeteornetwork.org/flux/,
                                  # Vida et al. 2021 MNRAS 506, 5046 & 2022 MNRAS 515, 2322; CC BY 4.0):
                                  # code "URS" (Ursids), sol_max=270.40 (J2000, no epoch
                                  # correction needed -- already modern), r=1.7. This SUPERSEDES the
                                  # Jenniskens (1994) lambda_max/r above for this stream specifically,
                                  # as a more recent, actively-maintained, larger-baseline measurement
                                  # (was: lambda_max=271.00, r=3.0). Jenniskens' B-slopes (shape/
                                  # width) are KEPT as-is -- GMN's table gives no equivalent shape fit.
                                  # Source: Jenniskens (1994) Table 3c. lambda_max: 270.3
                                  # (B1950.0) + 0.70 -> 271.00 (J2000). Peak: ZHRmax=10+/-3,
                                  # B=0.9+/-0.4 (symmetric, narrow, fairly uncertain).
                                  # Broad component (Jenniskens: "background"): ZHRmax=2.0+/-0.5, B+=0.08, B-=0.2.
                                  "extra_components": [
                                      {"zhr": 2.0, "lambda_max": 271.00, "b_rise": 0.08, "b_decline": 0.2},
                                  ]},
}

# Copenhagen
DEFAULT_LOCATION = "koebenhavn"

NAMED_LOCATIONS: dict[str, tuple[float, float, float]] = {
    "koebenhavn": (55.6761, 12.5683, 0.0),
    "kbh":        (55.6761, 12.5683, 0.0),
    "esbjerg":    (55.4765,  8.4594, 0.0),
    "roenne":     (55.1004, 14.7052, 0.0),
}

# Falchi et al. 2016 World Atlas GeoTIFF: expected default path (relative to
# the working directory) used when neither --worldatlas nor --bortle is
# given. Download from https://doi.org/10.5880/GFZ.1.4.2016.001.
DEFAULT_WORLDATLAS_PATH = "World_Atlas_2015/World_Atlas_2015.tif"

BORTLE_KEYWORDS = {"1": 1.0, "2-3": 2.5, "4-5": 4.5, "6-7": 6.5, "8-9": 8.5}
BORTLE_KEYWORD_HELP = (
    "  1    Excellent, pristine dark-sky site (ideal darkness, Milky Way casts shadows)\n"
    "  2-3  Truly dark to rural sky\n"
    "  4-5  Rural/suburban transition to average suburban sky\n"
    "  6-7  Bright suburban to urban transition sky\n"
    "  8-9  City sky to heavily light-polluted inner-city sky\n"
)

# Bortle scale -> naked-eye limiting magnitude (NELM), commonly used table.
BORTLE_TO_NELM = {1: 7.8, 2: 7.3, 3: 6.8, 4: 6.3, 5: 5.8, 6: 5.2, 7: 4.7, 8: 4.2, 9: 4.0}

# Moonlight (Krisciunas & Schaefer 1991, PASP 103, 1033): the moon's sky
# brightness is computed for an observer looking VIEW_ALT_DEG up, in the
# direction opposite to the moon (the usual advice), and added to the
# moonless sky brightness. The NELM loss is the difference between the
# limiting magnitude of the moonless and the moonlit sky.
MOON_EXTINCTION_K = 0.20   # V-band extinction coefficient (mag/airmass), typical low-altitude site
VIEW_ALT_DEG = 50.0        # altitude of the part of the sky the observer watches


def nelm_from_bortle(bortle: float) -> float:
    """Linearly interpolate naked-eye limiting magnitude from Bortle class (1-9)."""
    bortle = min(max(bortle, 1.0), 9.0)
    lo, hi = int(math.floor(bortle)), int(math.ceil(bortle))
    if lo == hi:
        return BORTLE_TO_NELM[lo]
    frac = bortle - lo
    return BORTLE_TO_NELM[lo] + frac * (BORTLE_TO_NELM[hi] - BORTLE_TO_NELM[lo])


# ---------------------------------------------------------------------------
# World Atlas 2015 (Falchi et al.) sky-brightness lookup
# ---------------------------------------------------------------------------
NATURAL_SKY_BRIGHTNESS_MCD_M2 = 0.171168465  # 22.00 mag/arcsec^2, moonless natural sky
BORTLE_SQM_UPPER = {1: 22.00, 2: 21.99, 3: 21.89, 4: 21.69, 5: 20.49, 6: 19.50, 7: 18.94, 8: 18.38}


def sqm_from_artificial_brightness(artificial_mcd_m2: float) -> float:
    total = artificial_mcd_m2 + NATURAL_SKY_BRIGHTNESS_MCD_M2
    return math.log10(total / 108_000_000.0) / -0.4


def nelm_from_sqm(sqm: float) -> float:
    return 7.93 - 5.0 * math.log10(10.0 ** (4.316 - sqm / 5.0) + 1.0)


def sqm_from_bortle(bortle: float) -> float:
    """Inverse of bortle_from_sqm: moonless zenith sky brightness (mag/arcsec^2)
    for a (fractional) Bortle class. Used as the baseline the moonlight is
    added to when no World Atlas value is available."""
    bortle = min(max(bortle, 1.0), 9.0)
    if bortle >= 8.0:
        span = BORTLE_SQM_UPPER[7] - BORTLE_SQM_UPPER[8]
        return BORTLE_SQM_UPPER[8] - (bortle - 8.0) * span
    cls = int(math.floor(bortle))
    hi, lo = BORTLE_SQM_UPPER[cls], BORTLE_SQM_UPPER[cls + 1]
    return hi - (bortle - cls) * (hi - lo)


def bortle_from_sqm(sqm: float) -> float:
    if sqm >= BORTLE_SQM_UPPER[1]:
        return 1.0
    if sqm < BORTLE_SQM_UPPER[8]:
        span = BORTLE_SQM_UPPER[7] - BORTLE_SQM_UPPER[8]
        return 8.0 + (BORTLE_SQM_UPPER[8] - sqm) / span
    for cls in range(1, 8):
        hi, lo = BORTLE_SQM_UPPER[cls], BORTLE_SQM_UPPER[cls + 1]
        if lo <= sqm <= hi:
            return cls + (hi - sqm) / (hi - lo)
    return 9.0


_worldatlas_raster = None


@functools.lru_cache(maxsize=None)  # same (lat, lon) is looked up at every timestep -> read the raster only once
def sqm_at_location(lat_deg: float, lon_deg: float, raster_path: str) -> float:
    global _worldatlas_raster
    try:
        import rasterio
    except ImportError:
        sys.exit(tr("err_rasterio"))
    if _worldatlas_raster is None:
        _worldatlas_raster = rasterio.open(raster_path)
    ds = _worldatlas_raster
    row, col = ds.index(lon_deg, lat_deg)
    if not (0 <= row < ds.height and 0 <= col < ds.width):
        sys.exit(tr("err_outside_raster", lat=lat_deg, lon=lon_deg, bounds=ds.bounds))
    band = ds.read(1, window=((row, row + 1), (col, col + 1)))
    val = float(band[0, 0])
    if (not math.isfinite(val)) or val < 0 or (ds.nodata is not None and val == ds.nodata):
        sys.exit(tr("err_nodata", lat=lat_deg, lon=lon_deg, val=val, nodata=ds.nodata))
    return sqm_from_artificial_brightness(val)


def prompt_for_bortle() -> float:
    """Interactively ask for a Bortle value or descriptive keyword. Only
    called when stdin is a real terminal (see resolve_sky_brightness)."""
    print(tr("bortle_prompt_intro"))
    print(BORTLE_KEYWORD_HELP)
    while True:
        raw = input(tr("bortle_prompt_input")).strip().lower()
        if raw == "q":
            return 4.0
        if raw in BORTLE_KEYWORDS:
            return BORTLE_KEYWORDS[raw]
        try:
            val = float(raw)
            if 1.0 <= val <= 9.0:
                return val
        except ValueError:
            pass
        print(tr("bortle_not_understood"))


def resolve_sky_brightness(args: argparse.Namespace) -> None:
    """Mutates args in-place. If --worldatlas was given explicitly, or
    --bortle was given explicitly, respects that choice untouched. If
    NEITHER was given, tries the default World Atlas path; if that file
    isn't there, warns with download instructions and prompts for a
    Bortle value (interactively) or falls back to 4.0 (non-interactive)."""
    if args.worldatlas is not None:
        return
    if args.bortle is not None:
        return
    if os.path.exists(DEFAULT_WORLDATLAS_PATH):
        args.worldatlas = DEFAULT_WORLDATLAS_PATH
        return
    print(tr("warn_no_atlas", path=DEFAULT_WORLDATLAS_PATH))
    print(tr("atlas_download"))
    print(tr("atlas_unzip", path=DEFAULT_WORLDATLAS_PATH))
    if sys.stdin.isatty():
        args.bortle = prompt_for_bortle()
    else:
        print(tr("noninteractive_bortle"))
        args.bortle = 4.0


def _airmass_ks(zenith_deg: float) -> float:
    """Airmass formula used by Krisciunas & Schaefer (1991), eq. 3."""
    z = math.radians(min(max(zenith_deg, 0.0), 89.9))
    return (1.0 - 0.96 * math.sin(z) ** 2) ** -0.5


def _airmass_kasten_young(zenith_deg: float) -> float:
    """Kasten & Young (1989) airmass; finite (~38) at the horizon. Used for the
    moon's own line of sight so its light fades smoothly to zero at moonset
    (the K&S formula saturates at airmass 5 there, which would make the moon's
    effect vanish abruptly when it sets)."""
    z = min(max(zenith_deg, 0.0), 90.0)
    return 1.0 / (math.cos(math.radians(z)) + 0.50572 * (96.07995 - z) ** -1.6364)


def moon_sky_brightness_nl(illum_fraction: float, moon_alt_deg: float,
                           view_alt_deg: float = VIEW_ALT_DEG,
                           k: float = MOON_EXTINCTION_K) -> float:
    """Sky brightness (nanoLamberts) added by the moon at a point VIEW_ALT_DEG
    up, opposite in azimuth to the moon (Krisciunas & Schaefer 1991, eqs. 9,
    20, 21). The phase function includes the opposition surge, so a half moon
    is about 2.6 mag (~11x) fainter than a full moon, not 2x."""
    if moon_alt_deg <= 0 or illum_fraction <= 0:
        return 0.0
    # phase angle alpha (0 = full, 90 = quarter, 180 = new)
    alpha = math.degrees(math.acos(min(max(2.0 * illum_fraction - 1.0, -1.0), 1.0)))
    m_moon = -12.73 + 0.026 * alpha + 4e-9 * alpha ** 4          # eq. 9
    i_star = 10.0 ** (-0.4 * (m_moon + 16.57))                   # foot-candles
    # moon-to-sky separation when looking away from the moon in azimuth
    rho = 180.0 - (moon_alt_deg + view_alt_deg)
    f_rho = (10.0 ** 5.36 * (1.06 + math.cos(math.radians(rho)) ** 2)
             + 10.0 ** (6.15 - rho / 40.0))                       # eq. 21
    x_moon = _airmass_kasten_young(90.0 - moon_alt_deg)
    x_sky = _airmass_ks(90.0 - view_alt_deg)
    return (f_rho * i_star * 10.0 ** (-0.4 * k * x_moon)
            * (1.0 - 10.0 ** (-0.4 * k * x_sky)))                # eq. 15


def _nl_from_sqm(sqm: float) -> float:
    return 34.08 * math.exp(20.7233 - 0.92104 * sqm)


def _sqm_from_nl(b_nl: float) -> float:
    return (20.7233 - math.log(b_nl / 34.08)) / 0.92104


def moon_mag_loss(illum_fraction: float, moon_alt_deg: float, sqm_moonless: float) -> float:
    """Loss in naked-eye limiting magnitude caused by moonlight, for a sky that
    without the moon has brightness sqm_moonless (mag/arcsec^2). The darker the
    site, the more the moon costs."""
    added = moon_sky_brightness_nl(illum_fraction, moon_alt_deg)
    if added <= 0:
        return 0.0
    sqm_moonlit = _sqm_from_nl(_nl_from_sqm(sqm_moonless) + added)
    return nelm_from_sqm(sqm_moonless) - nelm_from_sqm(sqm_moonlit)


def sun_mag_loss(sun_alt_deg: float) -> float:
    if sun_alt_deg <= -18.0:
        return 0.0
    x = sun_alt_deg + 18.0
    return 0.04 * x ** 2


def limiting_magnitude(bortle: float, moon_illum_fraction: float, moon_alt_deg: float,
                        sun_alt_deg: float, nelm_override: float | None = None,
                        sqm_override: float | None = None) -> float:
    nelm = nelm_override if nelm_override is not None else nelm_from_bortle(bortle)
    sqm0 = sqm_override if sqm_override is not None else sqm_from_bortle(bortle)
    return (nelm - moon_mag_loss(moon_illum_fraction, moon_alt_deg, sqm0)
            - sun_mag_loss(sun_alt_deg))


def horizon_visible_fraction(obstruction_deg: float) -> float:
    frac = 1.0 - math.sin(math.radians(obstruction_deg))
    return max(frac, 0.0)


def obstruction_factor(horizon_obstruction_deg: float, cloud_cover_pct: float) -> float:
    f_horizon = horizon_visible_fraction(horizon_obstruction_deg)
    f_cloud = max(1.0 - cloud_cover_pct / 100.0, 0.0)
    f_visible = max(f_horizon * f_cloud, 1e-6)
    return 1.0 / f_visible


def hourly_rate(zhr: float, radiant_alt_deg: float, F: float, r: float, lm: float) -> float:
    sin_h = max(math.sin(math.radians(radiant_alt_deg)), 0.0)
    if sin_h == 0.0:
        return 0.0
    return zhr * sin_h / (F * (r ** (6.5 - lm)))


# ---------------------------------------------------------------------------
# Location resolution: manual, named, geocoded, or IP-based auto-detection
# ---------------------------------------------------------------------------
def normalize_place_name(s: str) -> str:
    s = s.strip().lower()
    return s.replace("æ", "ae").replace("ø", "oe").replace("å", "aa")


def geolocate_by_ip() -> tuple[float, float, str, str | None] | None:
    """Best-effort IP-based geolocation via ip-api.com (free, no key,
    city-level accuracy -- plenty here, since radiant altitude/moon phase
    don't meaningfully change over tens of km). Sends your public IP to
    that third-party service. Returns (lat, lon, display_name,
    iana_timezone_or_None), or None on any failure (offline, API down,
    rate-limited, etc.) -- callers must have a fallback."""
    try:
        import urllib.request
        import json
        with urllib.request.urlopen("http://ip-api.com/json/", timeout=5) as resp:
            data = json.load(resp)
        if data.get("status") != "success":
            return None
        lat, lon = float(data["lat"]), float(data["lon"])
        name = f"{data.get('city', '?')}, {data.get('country', '?')}"
        return lat, lon, name, data.get("timezone")
    except Exception:
        return None


def geocode_place_name(query: str, limit: int = 5) -> list[dict]:
    """Free-text geocoding via OpenStreetMap's Nominatim
    (https://nominatim.org/, free, no key, rate-limited, requires a
    descriptive User-Agent per their usage policy). Returns up to `limit`
    candidates, each {"lat", "lon", "display_name"}, ranked by Nominatim's
    own "importance" score (roughly: how prominent/well-known the place is
    -- population, administrative level, Wikipedia presence -- combined
    with how well it matches the query text), or an empty list on
    failure/no match. Callers should disambiguate when more than one
    candidate comes back, rather than silently taking the top hit."""
    try:
        import urllib.request
        import json
        import urllib.parse
        url = (f"https://nominatim.openstreetmap.org/search?format=json&limit={limit}&q="
               + urllib.parse.quote(query))
        req = urllib.request.Request(
            url, headers={"User-Agent": "meteor_true_rate.py/1.0 (personal astronomy script)"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            results = json.load(resp)
        return [{"lat": float(r["lat"]), "lon": float(r["lon"]), "display_name": r.get("display_name", "?")}
                for r in results]
    except Exception:
        return []


def parse_location(loc_str: str) -> EarthLocation:
    parts = [p.strip() for p in loc_str.split(",")]
    if len(parts) in (2, 3):
        try:
            lat, lon = float(parts[0]), float(parts[1])
            height = float(parts[2]) if len(parts) == 3 else 0.0
            return EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=height * u.m)
        except ValueError:
            pass  # not numeric -- fall through

    key = normalize_place_name(loc_str)
    if key in NAMED_LOCATIONS:
        lat, lon, height = NAMED_LOCATIONS[key]
        return EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=height * u.m)

    candidates = geocode_place_name(loc_str)
    if not candidates:
        sys.exit(tr("err_loc_not_understood", loc=loc_str, names=", ".join(sorted(NAMED_LOCATIONS))))

    if len(candidates) == 1:
        chosen = candidates[0]
        print(tr("nominatim_single", loc=loc_str, name=chosen['display_name']))
    elif not sys.stdin.isatty():
        chosen = candidates[0]
        print(tr("nominatim_multi_auto", loc=loc_str, name=chosen['display_name']))
    else:
        print(tr("nominatim_multi", loc=loc_str))
        for i, cand in enumerate(candidates, 1):
            print(f"  {i}. {cand['display_name']}  ({cand['lat']:.4f}, {cand['lon']:.4f})")
        chosen = candidates[0]
        raw = input(tr("nominatim_choose", n=len(candidates))).strip()
        if raw:
            try:
                idx = int(raw)
                if 1 <= idx <= len(candidates):
                    chosen = candidates[idx - 1]
            except ValueError:
                pass
    return EarthLocation(lat=chosen["lat"] * u.deg, lon=chosen["lon"] * u.deg, height=0.0 * u.m)


def resolve_location_and_tz(args: argparse.Namespace) -> tuple[EarthLocation, str, str]:
    """Resolve --location (IP-geolocating if not given) and --tz
    (auto-set from IP geolocation's own timezone if --tz wasn't given and
    IP geolocation succeeded). Returns (EarthLocation, tz_name,
    human-readable description)."""
    if args.location is not None:
        loc = parse_location(args.location)
        tz_name = args.tz if args.tz is not None else (guess_timezone(loc) or "Europe/Copenhagen")
        return loc, tz_name, args.location

    geo = geolocate_by_ip()
    if geo is None:
        print(tr("warn_ip_failed"))
        loc = parse_location(DEFAULT_LOCATION)
        tz_name = args.tz if args.tz is not None else (guess_timezone(loc) or "Europe/Copenhagen")
        return loc, tz_name, DEFAULT_LOCATION

    lat, lon, name, tz = geo
    print(tr("ip_guess", name=name, lat=lat, lon=lon))
    if sys.stdin.isatty():
        # IP-based geolocation reflects your ISP's registered address block,
        # not your actual device -- in Denmark this can easily land a city
        # or more away from your real position (e.g. centralized/CGNAT IP
        # allocation). Give a cheap chance to correct it here rather than
        # silently running with a wrong location.
        raw = input(tr("ip_accept")).strip()
        if raw:
            loc = parse_location(raw)
            tz_name = args.tz if args.tz is not None else (guess_timezone(loc) or "Europe/Copenhagen")
            return loc, tz_name, raw
    else:
        print(tr("ip_noninteractive"))
    tz_name = args.tz if args.tz is not None else (tz or "Europe/Copenhagen")
    return EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=0.0 * u.m), tz_name, name


def to_local(t: Time, tz_name: str):
    """Convert an astropy Time (assumed UTC) to a timezone-aware datetime
    for display purposes. All internal computation stays in UTC."""
    return t.datetime.replace(tzinfo=dt_timezone.utc).astimezone(ZoneInfo(tz_name))


def fmt_utc_offset(hours: float) -> str:
    """'UTC+1', 'UTC-7', 'UTC+5:30' (offsets need not be whole hours)."""
    minutes = int(round(abs(hours) * 60))
    hh, mm = divmod(minutes, 60)
    return f"UTC{'-' if hours < 0 else '+'}{hh}" + (f":{mm:02d}" if mm else "")


_TZ_FINDER = None


def guess_timezone(loc: EarthLocation) -> str | None:
    """IANA time-zone name for a location, via the optional package
    'timezonefinder' (offline lookup). None if the package is missing or
    has no answer."""
    global _TZ_FINDER
    try:
        if _TZ_FINDER is None:
            from timezonefinder import TimezoneFinder
            _TZ_FINDER = TimezoneFinder()
        lon = ((loc.lon.deg + 180.0) % 360.0) - 180.0
        return _TZ_FINDER.timezone_at(lat=float(loc.lat.deg), lng=float(lon))
    except Exception:
        return None


def radiant_altitude(ra_deg: float, dec_deg: float, loc: EarthLocation, t: Time) -> float:
    radiant = SkyCoord(ra=ra_deg * u.deg, dec=dec_deg * u.deg, frame="icrs")
    altaz = radiant.transform_to(AltAz(obstime=t, location=loc))
    return altaz.alt.deg


def solar_longitude(t: Time) -> float:
    """Geocentric ecliptic longitude of the Sun, FIXED J2000.0 equinox
    (degrees, 0-360)."""
    sun_ecl = get_sun(t).transform_to(GeocentricTrueEcliptic(equinox="J2000"))
    return float(sun_ecl.lon.deg) % 360.0


def angle_diff(a_deg: float, b_deg: float) -> float:
    return (a_deg - b_deg + 180.0) % 360.0 - 180.0


def zhr_at_solar_longitude(shower: dict, lam_deg: float) -> float:
    def component(comp: dict) -> float:
        diff = angle_diff(lam_deg, comp["lambda_max"])
        b = comp["b_rise"] if diff <= 0 else comp["b_decline"]
        return comp["zhr"] * 10.0 ** (-b * abs(diff))

    total = component(shower)
    for extra in shower.get("extra_components", []):
        total += component(extra)
    return total


def solve_primary_amplitude(shower: dict, target_peak: float) -> float:
    """Solve for the primary component's amplitude such that the combined
    curve peaks at target_peak, holding every other component fixed."""
    lam1 = shower["lambda_max"]
    other = 0.0
    for extra in shower.get("extra_components", []):
        diff = angle_diff(lam1, extra["lambda_max"])
        b = extra["b_rise"] if diff <= 0 else extra["b_decline"]
        other += extra["zhr"] * 10.0 ** (-b * abs(diff))
    return max(target_peak - other, 0.0)


def apply_predictions(shower_key: str, shower: dict, t: Time, path_arg: str | None) -> tuple[dict, dict | None, str | None]:
    """Overlay the yearly prediction (if any) on a copy of the shower."""
    if path_arg is not None and path_arg.lower() == "none":
        return shower, None, None
    if path_arg:
        path = path_arg
    else:
        year = peak_time_near(shower, t).datetime.year
        path = os.path.join(PREDICTIONS_DIR, f"{year}.json")
        if not os.path.exists(path):
            return shower, None, None
    data = load_predictions(path)
    if data is None:
        return shower, None, None
    pred = data["showers"].get(shower_key)
    if not pred:
        return shower, None, None
    shower = copy.deepcopy(shower)
    for k in ("lambda_max", "b_rise", "b_decline", "r", "sigma_lambda", "sigma_b_rel", "sigma_ln_zhr"):
        if k in pred:
            shower[k] = float(pred[k])
    if "zhr_peak" in pred:
        shower["zhr"] = solve_primary_amplitude(shower, float(pred["zhr_peak"]))
    info = {"source": data.get("source", "?"), "path": path, **pred}
    return shower, info, path


def zhr_uncertainty(shower: dict, lams: np.ndarray, n: int, rng: np.random.Generator) -> dict:
    """Uncertainty of the ZHR curve itself.

    Height/width band: the primary component's slopes B are scaled by a factor
    N(1, sigma_b_rel) and its total activity by a log-normal factor
    exp(N(0, sigma_ln_zhr)), with the peak's solar longitude held FIXED; the
    height follows B (amplitude ~ B * activity), so a narrower peak is also
    higher. Extra (broad) components are kept fixed. Percentiles are taken at
    each solar longitude.

    Peak time: lambda_max +/- sigma_lambda (16th-84th pct of a normal = +/-1 sigma),
    returned as solar longitudes; it is drawn separately because a pointwise
    band over a moving peak never reaches the peak height (it smears out).
    """
    sig = {k: float(shower.get(k, v)) for k, v in DEFAULT_ZHR_UNCERTAINTY.items()}
    bfac = np.clip(rng.normal(1.0, sig["sigma_b_rel"], n), 0.3, None)
    afac = np.exp(rng.normal(0.0, sig["sigma_ln_zhr"], n))
    lams = np.asarray(lams, dtype=float)
    diff = (lams[None, :] - shower["lambda_max"] + 180.0) % 360.0 - 180.0
    b = np.where(diff <= 0, shower["b_rise"], shower["b_decline"]) * bfac[:, None]
    z = shower["zhr"] * (bfac * afac)[:, None] * 10.0 ** (-b * np.abs(diff))
    for extra in shower.get("extra_components", []):
        z = z + np.array([zhr_at_solar_longitude({**extra}, l) for l in lams])[None, :]
    lo, hi = np.percentile(z, [16, 84], axis=0)
    peak_z = np.array([zhr_at_solar_longitude({**shower, "zhr": shower["zhr"] * bf * af,
                                               "b_rise": shower["b_rise"] * bf, "b_decline": shower["b_decline"] * bf},
                                              shower["lambda_max"]) for bf, af in zip(bfac[:2000], afac[:2000])])
    return {"lo": lo, "hi": hi, "sigma_lambda": sig["sigma_lambda"],
            "peak_lo": float(np.percentile(peak_z, 16)), "peak_hi": float(np.percentile(peak_z, 84))}


def zhr_curve_draws(shower: dict, lams: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """n draws (rows) of the shower's ZHR curve at solar longitudes lams, with
    the peak's solar longitude held fixed; see zhr_uncertainty()."""
    sig = {k: float(shower.get(k, v)) for k, v in DEFAULT_ZHR_UNCERTAINTY.items()}
    bfac = np.clip(rng.normal(1.0, sig["sigma_b_rel"], n), 0.3, None)
    afac = np.exp(rng.normal(0.0, sig["sigma_ln_zhr"], n))
    lams = np.asarray(lams, dtype=float)
    diff = (lams[None, :] - shower["lambda_max"] + 180.0) % 360.0 - 180.0
    b = np.where(diff <= 0, shower["b_rise"], shower["b_decline"]) * bfac[:, None]
    z = shower["zhr"] * (bfac * afac)[:, None] * 10.0 ** (-b * np.abs(diff))
    for extra in shower.get("extra_components", []):
        d2 = (lams - extra["lambda_max"] + 180.0) % 360.0 - 180.0
        z = z + (extra["zhr"] * 10.0 ** (-np.where(d2 <= 0, extra["b_rise"], extra["b_decline"]) * np.abs(d2)))[None, :]
    return z


def peak_time_near(shower: dict, anchor: Time) -> Time:
    t = anchor
    for _ in range(4):
        diff = angle_diff(shower["lambda_max"], solar_longitude(t))
        t = t + (diff / 0.9856) * u.day
    return t


def sky_bodies_state(loc: EarthLocation, t: Time) -> tuple[float, float, float]:
    moon = get_body("moon", t, loc)
    sun = get_body("sun", t, loc)
    elongation = moon.separation(sun)
    moon_illum_fraction = (1 - math.cos(elongation.rad)) / 2
    moon_alt = moon.transform_to(AltAz(obstime=t, location=loc)).alt.deg
    sun_alt = sun.transform_to(AltAz(obstime=t, location=loc)).alt.deg
    return moon_alt, moon_illum_fraction, sun_alt


# ---------------------------------------------------------------------------
# Sporadic (non-shower) background sources
# ---------------------------------------------------------------------------
# Unlike named showers, sporadic sources don't have a fixed RA/Dec -- they
# are defined by a fixed position in a SUN-CENTERED ecliptic frame (Jones &
# Brown 1993; see also the NASA Meteoroid Environment Office's summary,
# https://www.nasa.gov/meteoroid-environment-office/sporadic-meteoroid-environment/):
# delta_lambda is the source's ecliptic longitude AHEAD of the Sun's own
# ecliptic longitude (i.e. the radiant's sky position drifts with the Sun
# over the year, tracing out the same shape every year), and beta is a
# fixed ecliptic latitude. Their ZHR is treated as CONSTANT year-round here
# (a known simplification -- see caveat below), unlike showers.
#
# Sourcing per component:
# - Apex (split north/south): the strongest source. Rendtel, "Visual
#   Sporadic Meteor Rates" (IMO/VMDB analysis) gives an annual-average ZHR
#   of about 22 for the apex region (peaking near ~25 in late Aug/early
#   Sep and end-Jan) and population index r=2.95+/-0.15. Standard geometry
#   places north/south apex at delta_lambda~90 deg, beta~+/-15-16 deg. The
#   22 is a COMBINED north+south figure (visual studies don't usually
#   resolve the two separately); split 50/50 here for lack of a better
#   breakdown -- an assumption, not a sourced split.
# - Antihelion: opposite the Sun. Sky & Telescope (skyandtelescope.org,
#   "Is There Such a Thing as a Random Meteor?") gives a typical rate of
#   about 3/hour, and notes the apparent radiant sits about 15 deg EAST of
#   the exact anti-solar point (elongation 180) because of Earth's own
#   orbital velocity vector adding to the meteoroid's relative velocity --
#   hence delta_lambda=165 (180-15) rather than a plain 180. r=3.0 (Rendtel,
#   for the ecliptical/antihelion-region background outside Taurid
#   activity -- the Taurid showers themselves are already modeled
#   separately in SHOWERS, so this baseline is deliberately NOT inflated
#   with Taurid-era numbers to avoid double-counting).
# - Helion: near the Sun (low elongation) -- often not usable for visual
#   observation at all outside twilight. An "artificial meteors database"
#   study (arXiv:astro-ph/0201023) explicitly excluded it from their
#   sample because at their latitude in July it was "always either very
#   close to the Sun or below the horizon". Included here with a low,
#   fairly uncertain ZHR mainly for completeness -- treat this one
#   component with the most skepticism of the four.
# - Toroidal (north/south) sources are DELIBERATELY OMITTED: Younger et
#   al. (2011, MNRAS 412, 2033) state plainly that "proper modeling of the
#   toroidal sources has not to date been accomplished" -- there isn't yet
#   a widely-agreed, simple ZHR/r figure to build on, unlike the other
#   three. This makes the "all sources" total a slight further
#   underestimate on top of the seasonal-variation caveat below.
#
# CAVEAT: real sporadic ZHR (especially the apex source) varies smoothly
# with solar longitude by roughly a factor of ~1.5-2 over the year
# (Rendtel finds a broad seasonal cycle, minimum near solar longitude ~80,
# maxima near ~150 and ~290-300). That seasonal modulation is NOT
# implemented here -- each source's ZHR is held constant year-round -- so
# treat the sporadic contribution as a rough, order-of-magnitude "floor"
# rather than a precise seasonal forecast.
SPORADIC_SOURCES: dict[str, dict[str, float]] = {
    "antihelion":  {"delta_lambda": 165.0, "beta":   0.0, "zhr":  3.0, "r": 3.0},
    "helion":      {"delta_lambda":  15.0, "beta":   0.0, "zhr":  2.0, "r": 3.0},
    "north-apex":  {"delta_lambda":  90.0, "beta":  16.0, "zhr": 11.0, "r": 2.9},
    "south-apex":  {"delta_lambda":  90.0, "beta": -16.0, "zhr": 11.0, "r": 2.9},
}


def sporadic_radiant_altitude(delta_lambda_deg: float, beta_deg: float,
                               loc: EarthLocation, t: Time) -> float:
    """Altitude of a sporadic source whose radiant is defined by a fixed
    ecliptic-longitude offset AHEAD of the Sun and a fixed ecliptic
    latitude (the standard Sun-centered description of sporadic sources),
    at time t and location loc."""
    lam_sun = solar_longitude(t)
    radiant_lon = (lam_sun + delta_lambda_deg) % 360.0
    coord = SkyCoord(lon=radiant_lon * u.deg, lat=beta_deg * u.deg,
                      frame=GeocentricTrueEcliptic(equinox="J2000"))
    altaz = coord.transform_to(AltAz(obstime=t, location=loc))
    return altaz.alt.deg


# ---------------------------------------------------------------------------
# Monte Carlo
# ---------------------------------------------------------------------------
@dataclass
class Inputs:
    zhr: float
    r: float
    lm_central: float
    radiant_alt: float
    F: float
    sigma_zhr_rel: float
    sigma_r: float
    sigma_lm: float


def simulate(inp: Inputs, n_samples: int, rng: np.random.Generator,
             shocks: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None) -> np.ndarray:
    if shocks is None:
        z_zhr = rng.standard_normal(n_samples)
        z_r = rng.standard_normal(n_samples)
        z_lm = rng.standard_normal(n_samples)
    else:
        z_zhr, z_r, z_lm = shocks

    zhr_s = np.clip(inp.zhr + z_zhr * inp.zhr * inp.sigma_zhr_rel, 0, None)
    r_s = np.clip(inp.r + z_r * inp.sigma_r, 1.01, None)
    lm_s = inp.lm_central + z_lm * inp.sigma_lm

    sin_h = max(math.sin(math.radians(inp.radiant_alt)), 0.0)
    hr_s = zhr_s * sin_h / (inp.F * (r_s ** (6.5 - lm_s)))
    return hr_s


def simulate_counts(hr_s: np.ndarray, obs_minutes: float, rng: np.random.Generator) -> np.ndarray:
    """Actual integer Poisson draws -- use for single-point text summaries
    where a whole number of meteors is the meaningful, reportable quantity."""
    lam = np.clip(hr_s * (obs_minutes / 60.0), 0.0, None)
    return rng.poisson(lam)


def simulate_counts_continuous(hr_s: np.ndarray, obs_minutes: float, rng: np.random.Generator) -> np.ndarray:
    """Continuous surrogate for simulate_counts(), matching Poisson's mean
    AND variance (both = lambda) via Gamma(shape=lambda, scale=1), without
    the integer quantization that makes percentile-of-discrete-samples
    plots look artificially stair-stepped. Use for smooth time-series
    plots."""
    lam = np.clip(hr_s * (obs_minutes / 60.0), 0.0, None)
    out = np.zeros_like(lam)
    mask = lam > 0
    out[mask] = rng.gamma(shape=lam[mask], scale=1.0)
    return out


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
@dataclass
class Conditions:
    zhr: float
    radiant_alt: float
    F: float
    lm: float
    moon_alt: float
    moon_illum: float
    sun_alt: float
    bortle_display: float
    sqm0: float


def conditions_at(args: argparse.Namespace, shower: dict, ra: float, dec: float,
                   loc: EarthLocation, t: Time) -> Conditions:
    radiant_alt = radiant_altitude(ra, dec, loc, t)

    need_auto = (args.moon_alt is None or args.moon_illum is None or args.sun_alt is None)
    if need_auto:
        auto_moon_alt, auto_moon_illum, auto_sun_alt = sky_bodies_state(loc, t)
    moon_alt = args.moon_alt if args.moon_alt is not None else auto_moon_alt
    moon_illum = args.moon_illum if args.moon_illum is not None else auto_moon_illum
    sun_alt = args.sun_alt if args.sun_alt is not None else auto_sun_alt

    if args.worldatlas:
        sqm = sqm_at_location(loc.lat.deg, loc.lon.deg, args.worldatlas)
        nelm_override = nelm_from_sqm(sqm)
        bortle_display = bortle_from_sqm(sqm)
    else:
        sqm = sqm_from_bortle(args.bortle)
        nelm_override = None
        bortle_display = args.bortle

    lm = limiting_magnitude(args.bortle, moon_illum, moon_alt, sun_alt,
                            nelm_override=nelm_override, sqm_override=sqm)
    F = obstruction_factor(args.horizon_obstruction, args.cloud_cover)

    if args.zhr is not None:
        zhr = args.zhr
    elif "lambda_max" in shower:
        zhr = zhr_at_solar_longitude(shower, solar_longitude(t))
    else:
        zhr = shower["zhr"]

    return Conditions(zhr=zhr, radiant_alt=radiant_alt, F=F, lm=lm,
                       moon_alt=moon_alt, moon_illum=moon_illum, sun_alt=sun_alt,
                       bortle_display=bortle_display, sqm0=sqm)


def _night_label(d_prev, d_next) -> str:
    """'3/4 Jan' for the night that starts on d_prev's evening and ends on
    d_next's morning (the local midnight between them); '31 Dec/1 Jan' (or
    Danish '31. dec/1. jan') across a month boundary."""
    mon_prev, mon_next = d_prev.strftime("%b"), d_next.strftime("%b")
    dot = "" if _LANG == "en" else "."
    first = f"{d_prev.day}{dot}" + (f" {mon_prev}" if d_prev.month != d_next.month else "")
    return f"{first}/{d_next.day}{dot} {mon_next}"


def _draw_utc_with_local_midnight_axes(fig, ax, utc_times, tz_groups, palette) -> None:
    """Primary x axis = UTC. One extra axis under it per distinct local time
    (tz_groups: dicts with "idx" = scenario indices, "offs" = local-minus-UTC
    hours at each point), coloured like its curve (black if several curves
    share the time zone), with a tick at each local midnight."""
    import matplotlib.dates as mdates

    utc_num = np.asarray(mdates.date2num(utc_times), dtype=float)
    ax.set_xlim(utc_num[0], utc_num[-1])
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=9))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d\n%H:%M" if _LANG == "en" else "%d. %b\n%H:%M"))
    ax.tick_params(axis="x", labelsize=8)
    row0, row_step = -0.12, -0.095
    ax.text(-0.025, -0.05, "UTC", transform=ax.transAxes, ha="right", va="center", fontsize=8)

    for k, g in enumerate(tz_groups):
        color = palette[g["idx"][0] % len(palette)] if len(g["idx"]) == 1 else "black"
        off_days = np.asarray(g["offs"], dtype=float) / 24.0
        loc_num = np.maximum.accumulate(utc_num + off_days)   # monotonic across a DST step back

        def to_local(x, loc_num=loc_num, off_days=off_days):
            x = np.asarray(x, dtype=float)
            return np.where(x < utc_num[0], x + off_days[0],
                            np.where(x > utc_num[-1], x + off_days[-1], np.interp(x, utc_num, loc_num)))

        def to_utc(y, loc_num=loc_num, off_days=off_days):
            y = np.asarray(y, dtype=float)
            return np.where(y < loc_num[0], y - off_days[0],
                            np.where(y > loc_num[-1], y - off_days[-1], np.interp(y, loc_num, utc_num)))

        y_row = row0 + k * row_step
        axk = ax.secondary_xaxis(y_row, functions=(to_local, to_utc))
        lo, hi = (float(v) for v in to_local(np.asarray(ax.get_xlim())))
        midnights = np.arange(np.ceil(lo), np.floor(hi) + 1.0)
        labels = []
        for m in midnights:
            d = mdates.num2date(m)
            labels.append(_night_label(d - dt_timedelta(days=1), d))
        axk.set_xticks(midnights)
        axk.set_xticklabels(labels, fontsize=8, color=color)
        axk.tick_params(axis="x", colors=color)
        for sp in axk.spines.values():
            sp.set_color(color)
        ax.text(-0.025, y_row - 0.03, "/".join(fmt_utc_offset(o) for o in sorted(set(g["offs"]), key=g["offs"].index)),
                transform=ax.transAxes, ha="right", va="center", fontsize=8, color=color)


def make_plot(local_times, offset_hours: float, scenario_curves: list[dict], zhr_curve,
              title: str, output_path: str | None, show: bool, tz_name: str,
              lat: float, lon: float, y_label: str, utc_offsets_h=None,
              utc_times=None, zhr_band=None, zhr_peak_bar=None) -> None:
    """utc_offsets_h: the local-minus-UTC offset (hours) at each point. If it
    changes within the window (daylight-saving switch), the UTC axis and the
    axis label follow it instead of using one fixed offset_hours.

    Scenarios in different time zones: if the curves carry their own
    "utc_offsets_h" and these differ, the primary x axis becomes UTC
    (utc_times, naive UTC datetimes) and each distinct time zone gets its own
    extra axis underneath, in the colour of its curve, with one tick per
    local midnight labelled with the night it sits in ("3/4 Jan")."""
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates

    # 24 distinct colours (no orange: reserved for the ZHR curve), so a full
    # year in tonight-mode does not reuse a colour for two different curves
    palette = ["tab:blue", "tab:green", "tab:red", "tab:purple", "tab:brown",
               "tab:pink", "tab:gray", "tab:olive", "tab:cyan", "gold", "navy", "maroon",
               "lime", "teal", "magenta", "black", "darkkhaki", "slateblue", "chocolate",
               "deepskyblue", "crimson", "darkgreen", "orchid", "sienna"]

    # Distinct local-time axes among the scenarios (same offset series = same axis)
    tz_groups: list[dict] = []
    if utc_times is not None and scenario_curves and all(sc.get("utc_offsets_h") for sc in scenario_curves):
        for i, sc in enumerate(scenario_curves):
            key = tuple(round(o, 4) for o in sc["utc_offsets_h"])
            for g in tz_groups:
                if g["key"] == key:
                    g["idx"].append(i)
                    break
            else:
                tz_groups.append({"key": key, "idx": [i], "offs": list(sc["utc_offsets_h"])})
    multi_tz = len(tz_groups) > 1
    xs = utc_times if multi_tz else local_times

    fig, ax = plt.subplots(figsize=(10, 5.8 + (0.32 * len(tz_groups) if multi_tz else 0.0)))
    for i, sc in enumerate(scenario_curves):
        color = palette[i % len(palette)]
        label = sc["name"] or tr("plot_median_label")
        ax.plot(xs, sc["medians"], color=color, label=label)
        ax.fill_between(xs, sc["p16s"], sc["p84s"], color=color, alpha=0.2)
    if zhr_curve is not None:
        ax.plot(xs, zhr_curve, color="tab:orange", linestyle="--",
                label=tr("plot_zhr_label"))
    if zhr_band is not None:
        ax.fill_between(xs, zhr_band[0], zhr_band[1], color="tab:orange", alpha=0.08, lw=0)
    if zhr_peak_bar:
        # list of (x_peak, x_lo, x_hi, y), each x given as (local, utc) naive datetimes
        k = 1 if multi_tz else 0
        labelled = False
        for bar in zhr_peak_bar:
            xp, xl, xh, yp = bar[0][k], bar[1][k], bar[2][k], bar[3]
            if xs[0] <= xp <= xs[-1]:
                ax.errorbar([xp], [yp], xerr=[[xp - xl], [xh - xp]], fmt="none", ecolor="tab:orange",
                            elinewidth=1.2, capsize=3,
                            label=None if labelled else tr("plot_zhr_peak_label"))
                labelled = True
    ax.set_ylabel(y_label)
    n_entries = len(scenario_curves) + (zhr_curve is not None) + (1 if zhr_peak_bar else 0)
    if n_entries <= 6:
        ax.set_ylim(bottom=0)
        if zhr_band is not None:
            # headroom so the legend clears the peak bar and the band
            top = max([max(sc["p84s"], default=0) for sc in scenario_curves] + [max(zhr_band[1], default=0)] + [1e-9])
            ax.set_ylim(0, top * (1.0 + 0.06 * n_entries + 0.08))
        ax.legend(loc="upper left", fontsize="small")
    else:
        # Many entries (e.g. a whole year in tonight-mode): a wide, flat legend
        # across the top of the plot instead of a tall column, with headroom
        # added above the curves so it does not hide them.
        ncol = 4 if zhr_band is not None else 5
        nrows = math.ceil(n_entries / ncol)
        ymax = max([max(sc["p84s"], default=0) for sc in scenario_curves]
                   + ([max(zhr_curve, default=0)] if zhr_curve is not None else [])
                   + ([max(zhr_band[1], default=0)] if zhr_band is not None else []) + [1e-9])
        frac = 0.05 + 0.042 * nrows          # fraction of the axes height taken by the legend
        ax.set_ylim(0, ymax * 1.03 / (1.0 - frac))
        ax.legend(loc="upper center", ncol=ncol, fontsize="x-small", framealpha=0.85,
                  columnspacing=1.2, handlelength=1.6, borderaxespad=0.4)
    ax.set_title(title)
    note_rect = [0, 0, 1, 1]
    if zhr_band is not None:
        fig.text(0.01, 0.01, tr("zhr_unc_note"), fontsize="x-small", color="0.4", ha="left", va="bottom")
        note_rect = [0, 0.06, 1, 1]

    if multi_tz:
        _draw_utc_with_local_midnight_axes(fig, ax, utc_times, tz_groups, palette)
        fig.tight_layout(rect=note_rect)
        if output_path:
            fig.savefig(output_path, dpi=150)
            print(tr("plot_saved", path=output_path))
        if show:
            plt.show()
        else:
            plt.close(fig)
        return

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d %H:%M" if _LANG == "en" else "%d. %b %H:%M"))

    offs = list(utc_offsets_h) if utc_offsets_h is not None else []
    if len(set(offs)) > 1:
        # Offset changes inside the window (DST): map local <-> UTC point by
        # point. Local time can step back an hour at the autumn switch, so the
        # mapping table is made monotonic; outside the data the end offsets
        # are used.
        loc_num = np.maximum.accumulate(np.asarray(mdates.date2num(local_times), dtype=float))
        off_days = np.asarray(offs, dtype=float) / 24.0
        utc_num = loc_num - off_days

        def to_utc(x):
            x = np.asarray(x, dtype=float)
            return np.where(x < loc_num[0], x - off_days[0],
                            np.where(x > loc_num[-1], x - off_days[-1],
                                     np.interp(x, loc_num, utc_num)))

        def to_local_num(y):
            y = np.asarray(y, dtype=float)
            return np.where(y < utc_num[0], y + off_days[0],
                            np.where(y > utc_num[-1], y + off_days[-1],
                                     np.interp(y, utc_num, loc_num)))

        uniq = sorted(set(offs), key=offs.index)
        ax.set_xlabel(tr("plot_xlabel_multi", lat=lat, lon=lon,
                         offs="/".join(fmt_utc_offset(o) for o in uniq)))
        ax2 = ax.secondary_xaxis("top", functions=(to_utc, to_local_num))
    else:
        if offs:
            offset_hours = offs[0]
        ax.set_xlabel(tr("plot_xlabel", lat=lat, lon=lon, off=fmt_utc_offset(offset_hours)))
        offset_days = offset_hours / 24.0
        ax2 = ax.secondary_xaxis("top", functions=(lambda x: x - offset_days, lambda x: x + offset_days))
    ax2.set_xlabel("UTC")
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b %d %H:%M" if _LANG == "en" else "%d. %b %H:%M"))

    fig.autofmt_xdate()
    fig.tight_layout(rect=note_rect)

    if output_path:
        fig.savefig(output_path, dpi=150)
        print(tr("plot_saved", path=output_path))

    if show:
        plt.show()
    else:
        plt.close(fig)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Estimate the actually-observable meteor hourly rate. If --shower is "
                     "omitted, shows a combined 'what's up tonight' view across all known "
                     "showers instead of a single one.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--shower", default=None,
                    help=f"Shower name. Known: {', '.join(sorted(SHOWERS))}. If omitted: "
                         f"'what's up tonight' mode (sums all known showers over a fixed "
                         f"3-night window, plus sporadic meteors).")
    p.add_argument("--zhr", type=float, default=None,
                    help="Override ZHR with a FLAT constant at all times (discards the "
                         "built-in activity curve entirely). See --zhr-peak for a "
                         "shape-preserving alternative. Ignored in 'tonight' mode.")
    p.add_argument("--zhr-peak", type=float, default=None,
                    help="Override the shower's PEAK ZHR for a specific year by rescaling "
                         "only the primary/sharp component's amplitude; the broad "
                         "component and the full time-varying shape/timing are untouched. "
                         "Mutually exclusive with --zhr. Ignored in 'tonight' mode.")
    p.add_argument("--r", type=float, default=None, help="Override the shower's population index")
    p.add_argument("--ra", type=float, default=None, help="Override radiant RA (deg, J2000)")
    p.add_argument("--dec", type=float, default=None, help="Override radiant Dec (deg, J2000)")

    p.add_argument("--location", default=None,
                    help="Observer location as 'lat,lon[,height_m]' (deg), one of: "
                         f"{', '.join(sorted(NAMED_LOCATIONS))}, or a free-text place name "
                         "(looked up via OpenStreetMap Nominatim). Default: auto-detected via "
                         "IP geolocation (ip-api.com); falls back to Copenhagen if that fails.")
    p.add_argument("--datetime", default=None,
                    help="Observation time (single-shower mode) or window anchor ('today') "
                         "for tonight-mode, ISO 8601 UTC. Default: now (UTC)")
    p.add_argument("--datetime1", default=None,
                    help="Explicit plot window START, ISO 8601 UTC. Must be given together with "
                         "--datetime2; when both are set, they override --datetime/--plot-days "
                         "entirely for the plotted window (works in both single-shower and "
                         "tonight-mode). Example: --datetime1 2026-08-01T00:00:00 --datetime2 "
                         "2026-08-31T00:00:00 for exactly the month of August.")
    p.add_argument("--datetime2", default=None,
                    help="Explicit plot window END, ISO 8601 UTC. Must be paired with --datetime1 "
                         "-- see its help text.")
    p.add_argument("--language", type=language_arg, default="en", metavar="{english,dansk}",
                    help="Language of messages, prompts and plot labels: english (default) or "
                         "dansk. (This --help text is always English.)")
    p.add_argument("--tz", default=None,
                    help="IANA timezone for display only. Default: looked up from --location "
                         "(package 'timezonefinder'), or taken from IP geolocation if no "
                         "location is given; else Europe/Copenhagen.")

    p.add_argument("--bortle", type=float, default=None,
                    help="Bortle scale (1=darkest, 9=inner city). Default: looked up "
                         f"automatically from a local World Atlas GeoTIFF at "
                         f"'{DEFAULT_WORLDATLAS_PATH}' if present (see --worldatlas); "
                         f"otherwise you'll be prompted, or 4.0 is used non-interactively.")
    p.add_argument("--cloud-cover", type=float, default=0.0, help="Cloud cover, percent (0-100)")
    p.add_argument("--horizon-obstruction", type=float, default=0.0,
                    help="Altitude (deg) below which your view is blocked by trees/buildings/etc.")
    p.add_argument("--worldatlas", default=None,
                    help="Path to a Falchi et al. 2016 World Atlas GeoTIFF "
                         "(https://doi.org/10.5880/GFZ.1.4.2016.001). When set (or found at "
                         f"the default path '{DEFAULT_WORLDATLAS_PATH}'), --bortle is ignored "
                         "and NELM is derived directly from the raster. Requires 'rasterio'.")

    p.add_argument("--moon-illum", type=float, default=None, help="Override moon illuminated fraction (0-1)")
    p.add_argument("--moon-alt", type=float, default=None, help="Override moon altitude (deg)")
    p.add_argument("--sun-alt", type=float, default=None, help="Override sun altitude (deg)")

    p.add_argument("--obs-minutes", type=float, default=60.0,
                    help="Length of your actual observing window, in minutes. Used to report "
                         "an expected COUNT (with Poisson counting noise) alongside the rate.")

    p.add_argument("--samples", type=int, default=20000, help="Monte Carlo sample count")
    p.add_argument("--sigma-zhr-rel", type=float, default=0.15, help="Relative 1-sigma uncertainty on ZHR")
    p.add_argument("--show-zhr-uncertainty", action=argparse.BooleanOptionalAction, default=True,
                   help="Show the uncertainty of the ZHR curve itself (height/width band and a bar for the "
                        "time of the peak) in the plot and report (default: on; --no-show-zhr-uncertainty "
                        "turns it off). The rate is always computed for the most likely curve.")
    p.add_argument("--predictions", default=None,
                   help="JSON file with this year's shower predictions (default: predictions/<year>.json "
                        "next to the script, if it exists). 'none' disables it.")
    p.add_argument("--sigma-r", type=float, default=0.05, help="1-sigma uncertainty on r")
    p.add_argument("--sigma-lm", type=float, default=0.25, help="1-sigma uncertainty on limiting magnitude")
    p.add_argument("--seed", type=int, default=None, help="Random seed, for reproducibility")
    p.add_argument("--deterministic", action="store_true",
                    help="Skip Monte Carlo, just print the single central-value estimate "
                         "(fast, useful for scripting/verification; ignored in tonight-mode)")

    p.add_argument("--plot", action="store_true",
                    help="Also produce a plot over time (ignored/always-on in tonight-mode)")
    p.add_argument("--plot-center", default=None,
                    help="Center time of the plot, ISO 8601 UTC. Default: the shower's peak.")
    p.add_argument("--plot-days", type=float, default=None,
                    help="Single-shower mode: window is [center - plot_days, center + plot_days] "
                         "(default 3.0). Tonight-mode: with this UNSET, uses the fixed 'yesterday "
                         "noon -> day after tomorrow noon' 3-night view; if you SET it, the window "
                         "instead becomes symmetric, [anchor - plot_days, anchor + plot_days], "
                         "matching single-shower mode's convention (e.g. --plot-days 365 for a "
                         "full-year overview centered on --datetime/now).")
    p.add_argument("--plot-step-minutes", type=float, default=60.0, help="Time resolution of the plot")
    p.add_argument("--plot-samples", type=int, default=5000, help="Monte Carlo samples per time step in the plot")
    p.add_argument("--plot-output", default=None, help="Also save the plot to this PNG path")
    p.add_argument("--no-show", action="store_true", help="Don't open an interactive window, only save")
    p.add_argument("--scenario", action="append", default=[],
                    help="Compare observing conditions in the plot instead of a single curve "
                         "(single-shower mode only). Repeatable. Syntax: "
                         "'Name:key=val;key=val;...' with keys from {location, tz, bortle, "
                         "cloud-cover, horizon-obstruction, moon-alt, moon-illum, sun-alt, zhr}. "
                         "tz= is an IANA time-zone name (e.g. Asia/Shanghai) for the scenario's "
                         "own local-time axis; if omitted it is looked up from the location "
                         "(needs the 'timezonefinder' package).")
    p.add_argument("--observed", type=int, default=None, help="Random seed, for reproducibility")
    return p


def resolve_shower(args: argparse.Namespace) -> tuple[dict, float, float, float]:
    shower = SHOWERS.get(args.shower.lower())
    if shower is None and (args.ra is None or args.dec is None or args.zhr is None or args.r is None):
        sys.exit(tr("err_unknown_shower", shower=args.shower, names=", ".join(sorted(SHOWERS))))
    shower = shower or {}
    ra = args.ra if args.ra is not None else shower["ra"]
    dec = args.dec if args.dec is not None else shower["dec"]
    r = args.r if args.r is not None else shower["r"]

    if args.zhr_peak is not None:
        if args.zhr is not None:
            sys.exit(tr("err_zhr_exclusive"))
        if "lambda_max" not in shower:
            sys.exit(tr("err_zhrpeak_nocurve", shower=args.shower))
        shower = copy.deepcopy(shower)
        shower["zhr"] = solve_primary_amplitude(shower, args.zhr_peak)

    return shower, ra, dec, r


SCENARIO_FIELD_MAP = {
    "bortle": "bortle",
    "cloud-cover": "cloud_cover",
    "horizon-obstruction": "horizon_obstruction",
    "moon-alt": "moon_alt",
    "moon-illum": "moon_illum",
    "sun-alt": "sun_alt",
    "zhr": "zhr",
}


def parse_scenario_arg(s: str) -> dict:
    if ":" not in s:
        sys.exit(tr("err_scn_syntax", s=s))
    name, rest = s.split(":", 1)
    fields: dict[str, str] = {}
    rest = rest.strip()
    if rest:
        for pair in rest.split(";"):
            if "=" not in pair:
                sys.exit(tr("err_scn_pair", pair=pair, s=s))
            k, v = pair.split("=", 1)
            k = k.strip()
            if k not in ("location", "tz") and k not in SCENARIO_FIELD_MAP:
                sys.exit(tr("err_scn_unknown", k=k, allowed=", ".join(SCENARIO_FIELD_MAP)))
            fields[k] = v.strip()
    return {"name": name.strip(), **fields}


def build_scenario(spec: dict, base_args: argparse.Namespace) -> tuple[argparse.Namespace, EarthLocation, str]:
    sargs = copy.copy(base_args)
    loc = parse_location(spec.get("location", base_args.location))
    for key, attr in SCENARIO_FIELD_MAP.items():
        if key in spec:
            setattr(sargs, attr, float(spec[key]))
    if "bortle" in spec and getattr(base_args, "worldatlas", None):
        print(tr("warn_scn_bortle", name=spec['name']))
    # Display time zone of this scenario (plot axes only; all computation is UTC).
    tz = spec.get("tz")
    sargs.tz_unknown = False
    if tz is not None:
        try:
            ZoneInfo(tz)
        except Exception:
            sys.exit(tr("err_scn_tz", tz=tz, name=spec["name"]))
    elif "location" in spec and not getattr(base_args, "tz_given", True):
        tz = guess_timezone(loc)
        sargs.tz_unknown = tz is None
    sargs.tz = tz or base_args.tz
    return sargs, loc, spec["name"]


# ---------------------------------------------------------------------------
# "What's up tonight" mode (no --shower given)
# ---------------------------------------------------------------------------
def run_tonight_mode(args: argparse.Namespace, loc: EarthLocation, loc_desc: str) -> None:
    """Sums the contribution of every shower in SHOWERS, plus the sporadic
    background sources in SPORADIC_SOURCES, over a fixed 3-night window:
    local noon yesterday -> local noon the day after tomorrow (relative to
    --datetime, or now). Toroidal sporadic sources and shower-specific
    seasonal sporadic variation are not modeled (see SPORADIC_SOURCES'
    own docstring/comments) -- the printed/plotted numbers are still a
    (now smaller) LOWER BOUND on what you'll actually see."""
    anchor = Time(args.datetime) if args.datetime else Time.now()
    anchor_local = to_local(anchor, args.tz)
    tzinfo = anchor_local.tzinfo
    today = anchor_local.date()
    if args.datetime1 and args.datetime2:
        # Explicit window: takes priority over --datetime/--plot-days entirely.
        start = Time(args.datetime1)
        end = Time(args.datetime2)
        start_local = to_local(start, args.tz)
        end_local = to_local(end, args.tz)
    elif args.plot_days is None:
        # Default: fixed "yesterday noon -> day after tomorrow noon" 3-night
        # view, anchored to local "today" (not symmetric -- deliberately
        # weighted towards the coming night(s), the practical "should I go
        # out tonight/tomorrow" use case).
        start_local = dt_datetime.combine(today - dt_timedelta(days=1), dt_time(12, 0), tzinfo=tzinfo)
        end_local = dt_datetime.combine(today + dt_timedelta(days=2), dt_time(12, 0), tzinfo=tzinfo)
    else:
        # Explicit --plot-days: SYMMETRIC window around the anchor instant
        # itself (not noon-anchored), matching single-shower mode's own
        # convention -- e.g. --plot-days 365 for a full-year overview
        # centered on --datetime/now. For long windows, raise
        # --plot-step-minutes (e.g. 360 or 720) to keep the run fast --
        # hourly resolution is unnecessary over many months and multiplies
        # runtime roughly linearly with step count.
        start_local = anchor_local - dt_timedelta(days=args.plot_days)
        end_local = anchor_local + dt_timedelta(days=args.plot_days)
    start = Time(start_local.astimezone(dt_timezone.utc))
    end = Time(end_local.astimezone(dt_timezone.utc))

    step_seconds = args.plot_step_minutes * 60
    n_steps = max(int(round((end - start).sec / step_seconds)), 1) + 1
    step = TimeDelta(step_seconds, format="sec")
    times = [start + i * step for i in range(n_steps)]

    print(f"{tr('tn_location')}{loc_desc}  ({loc.lat.deg:.4f}, {loc.lon.deg:.4f})")
    print(f"{tr('tn_window')}{start_local.strftime('%Y-%m-%d %H:%M %Z')} -> {end_local.strftime('%Y-%m-%d %H:%M %Z')}")
    print()

    rng = np.random.default_rng(args.seed)
    # Yearly predictions (predictions/<year>.json), applied per shower; the
    # year is that of each shower's peak nearest the window's middle.
    mid_t = start + (end - start) / 2
    showers_used: dict[str, dict] = {}
    pred_sources: set[str] = set()
    for name, sh0 in SHOWERS.items():
        sh1, info, _ = apply_predictions(name, sh0, mid_t, args.predictions) if "lambda_max" in sh0 else (sh0, None, None)
        showers_used[name] = sh1
        if info is not None:
            pred_sources.add(f"{info['source']} [{os.path.relpath(info['path'])}]")
    for src in sorted(pred_sources):
        print(f"{tr('rep_prediction'):<21}{src}")
    if pred_sources:
        print()
    shower_names = sorted(SHOWERS)
    sporadic_names = sorted(SPORADIC_SOURCES)
    all_names = shower_names + sporadic_names

    # Precompute static per-source arrays ONCE, outside the time loop, so
    # each timestep can do a single BATCHED astropy coordinate transform
    # instead of one transform_to() call per source. The fixed per-call
    # overhead of an AltAz transform (precession/nutation/aberration setup)
    # dominates once there are dozens of showers, so batching is by far
    # the biggest available speedup -- this produces IDENTICAL altitudes
    # to calling radiant_altitude()/sporadic_radiant_altitude() once per
    # source, just far fewer transform calls.
    shower_ra = np.array([SHOWERS[n]["ra"] for n in shower_names])
    shower_dec = np.array([SHOWERS[n]["dec"] for n in shower_names])
    shower_coords = SkyCoord(ra=shower_ra * u.deg, dec=shower_dec * u.deg, frame="icrs")

    sporadic_delta_lambda = np.array([SPORADIC_SOURCES[n]["delta_lambda"] for n in sporadic_names])
    sporadic_beta = np.array([SPORADIC_SOURCES[n]["beta"] for n in sporadic_names])

    per_shower_hr: dict[str, list[float]] = {name: [] for name in all_names}
    total_samples_over_time: list[np.ndarray] = []
    total_zhr_curve: list[float] = []
    lams_all: list[float] = []

    for t in times:
        need_auto = (args.moon_alt is None or args.moon_illum is None or args.sun_alt is None)
        if need_auto:
            auto_moon_alt, auto_moon_illum, auto_sun_alt = sky_bodies_state(loc, t)
        moon_alt = args.moon_alt if args.moon_alt is not None else auto_moon_alt
        moon_illum = args.moon_illum if args.moon_illum is not None else auto_moon_illum
        sun_alt = args.sun_alt if args.sun_alt is not None else auto_sun_alt
        if args.worldatlas:
            sqm = sqm_at_location(loc.lat.deg, loc.lon.deg, args.worldatlas)
            nelm_override = nelm_from_sqm(sqm)
        else:
            sqm = sqm_from_bortle(args.bortle)
            nelm_override = None
        lm = limiting_magnitude(args.bortle, moon_illum, moon_alt, sun_alt,
                                nelm_override=nelm_override, sqm_override=sqm)
        F = obstruction_factor(args.horizon_obstruction, args.cloud_cover)
        lam = solar_longitude(t)
        lams_all.append(lam)

        # One transform for ALL shower radiants at this instant (instead of
        # shower_names-many separate calls).
        shower_alts = shower_coords.transform_to(AltAz(obstime=t, location=loc)).alt.deg

        # One transform for ALL sporadic-source radiants at this instant.
        # Their sky position is time-dependent (Sun-centered definition),
        # so their coordinates must be rebuilt each timestep -- but still
        # as a single batched SkyCoord/transform, not one per source.
        sporadic_lon = (lam + sporadic_delta_lambda) % 360.0
        sporadic_coords = SkyCoord(lon=sporadic_lon * u.deg, lat=sporadic_beta * u.deg,
                                    frame=GeocentricTrueEcliptic(equinox="J2000"))
        sporadic_alts = sporadic_coords.transform_to(AltAz(obstime=t, location=loc)).alt.deg

        total_hr_sample = np.zeros(args.plot_samples)
        zhr_sum = 0.0
        for name, radiant_alt in zip(shower_names, shower_alts):
            sh = showers_used[name]
            zhr = zhr_at_solar_longitude(sh, lam)
            zhr_sum += zhr
            inp = Inputs(zhr=zhr, r=sh["r"], lm_central=lm, radiant_alt=radiant_alt, F=F,
                         sigma_zhr_rel=args.sigma_zhr_rel, sigma_r=args.sigma_r, sigma_lm=args.sigma_lm)
            # NOTE: each shower draws INDEPENDENT Monte Carlo shocks here --
            # their rate/population-index uncertainties are genuinely
            # independent processes, though this does ignore the fact that
            # limiting-magnitude uncertainty is really shared (same
            # observer, same night) across all of them; the total spread
            # is therefore a slight overestimate rather than an underestimate.
            hr_s = simulate(inp, args.plot_samples, rng)
            total_hr_sample += hr_s
            per_shower_hr[name].append(float(np.median(hr_s)))

        for name, radiant_alt in zip(sporadic_names, sporadic_alts):
            src = SPORADIC_SOURCES[name]
            zhr_sum += src["zhr"]
            inp = Inputs(zhr=src["zhr"], r=src["r"], lm_central=lm, radiant_alt=radiant_alt, F=F,
                         sigma_zhr_rel=args.sigma_zhr_rel, sigma_r=args.sigma_r, sigma_lm=args.sigma_lm)
            hr_s = simulate(inp, args.plot_samples, rng)
            total_hr_sample += hr_s
            per_shower_hr[name].append(float(np.median(hr_s)))

        total_samples_over_time.append(total_hr_sample)
        # "Theoretical max" reference curve: the SUM of every source's own
        # ZHR (its idealized rate under a perfectly dark zenith sky) at
        # this instant. This is meaningful to sum, unlike the observed
        # rate itself: ZHR is BY DEFINITION a common, radiant-altitude-
        # and sky-brightness-normalized reference value, precisely so
        # that different showers/sources can be compared and combined on
        # equal footing. Scaled to the same obs_minutes window as the
        # main curve for a fair visual comparison.
        total_zhr_curve.append(zhr_sum * (args.obs_minutes / 60.0))

    print(tr("tn_header"))
    active_names = []
    # (active_names is filled below; the ZHR-uncertainty part comes after it)
    for name in all_names:
        peak_hr = max(per_shower_hr[name])
        if peak_hr >= 1.0:
            active_names.append(name)
            peak_idx = per_shower_hr[name].index(peak_hr)
            peak_t_local = to_local(times[peak_idx], args.tz)
            print(tr("tn_peak", name=name, hr=peak_hr,
                     when=peak_t_local.strftime('%d. %b %H:%M')))
    if not active_names:
        print(tr("tn_none"))
    print()
    print(tr("tn_note"))

    zhr_band = None
    zhr_peak_bars = []
    if args.show_zhr_uncertainty:
        # Band: sum over all showers of independent draws of each shower's
        # curve (height/width, peak time fixed), plus the constant sporadic
        # ZHRs. Its own RNG, so the rate results are the same with or
        # without --show-zhr-uncertainty.
        urng = np.random.default_rng(None if args.seed is None else args.seed + 1)
        n_u = min(args.plot_samples, 1000)
        lams_arr = np.array(lams_all)
        zsum = np.full((n_u, len(times)), sum(src["zhr"] for src in SPORADIC_SOURCES.values()), dtype=float)
        for name in shower_names:
            sh = showers_used[name]
            if "lambda_max" in sh:
                zsum += zhr_curve_draws(sh, lams_arr, n_u, urng)
            else:
                zsum += sh["zhr"]
        scale_u = args.obs_minutes / 60.0
        lo_u, hi_u = np.percentile(zsum, [16, 84], axis=0)
        zhr_band = (lo_u * scale_u, hi_u * scale_u)
        # Peak-time bars and report lines for the active showers whose most
        # likely peak lies inside the window.
        mid_t2 = start + (end - start) / 2
        unc_lines = []
        for name in active_names:
            sh = showers_used.get(name)
            if sh is None or "lambda_max" not in sh:
                continue
            tpk = peak_time_near(sh, mid_t2)
            if not (start <= tpk <= end):
                continue
            unc = zhr_uncertainty(sh, [sh["lambda_max"]], 2000, urng)
            dtd = unc["sigma_lambda"] / 0.98561 * u.day
            both = lambda x: (to_local(x, args.tz).replace(tzinfo=None), x.datetime)
            k = int(np.argmin([abs((ti - tpk).sec) for ti in times]))
            zhr_peak_bars.append((both(tpk), both(tpk - dtd), both(tpk + dtd), total_zhr_curve[k]))
            fmt = lambda x: to_local(x, args.tz).strftime('%d. %b %H:%M')
            unc_lines.append(tr("tn_unc_line", name=name, t=fmt(tpk), a=fmt(tpk - dtd), b=fmt(tpk + dtd),
                                z=zhr_at_solar_longitude(sh, sh["lambda_max"]), lo=unc["peak_lo"], hi=unc["peak_hi"]))
        if unc_lines:
            print()
            print(tr("tn_unc_header"))
            for line in unc_lines:
                print(line)
            print(tr("tn_unc_warn"))

    counts_p16, counts_p50, counts_p84 = [], [], []
    for hr_sample in total_samples_over_time:
        # Central line: median of the RAW (un-noised) rate, scaled to the
        # observation window -- kept on the same footing as the individual
        # per-shower lines below (also raw-rate medians, no Poisson/Gamma
        # noise). Only the BAND comes from the noisy count distribution.
        # Using the noisy distribution's own median for the central line
        # too would be WRONG: Gamma/Poisson-like count distributions are
        # right-skewed, especially at low rates, so their median sits
        # noticeably below their mean (e.g. at lambda=1, median of
        # Gamma(shape=1) is ln(2)~0.69, a 31% low bias) -- exactly what
        # made the summed "total" line dip visibly BELOW a single active
        # shower's own line in the faint wings of the season.
        mid = float(np.median(hr_sample)) * (args.obs_minutes / 60.0)
        counts = simulate_counts_continuous(hr_sample, args.obs_minutes, rng)
        lo, hi = np.percentile(counts, [16, 84])
        counts_p16.append(lo); counts_p50.append(mid); counts_p84.append(hi)

    scenario_curves = [{"name": tr("label_all_showers"), "medians": counts_p50,
                         "p16s": counts_p16, "p84s": counts_p84}]
    scale = args.obs_minutes / 60.0
    for name in active_names:
        line = [v * scale for v in per_shower_hr[name]]
        scenario_curves.append({"name": name, "medians": line, "p16s": line, "p84s": line})

    local_times = [to_local(ti, args.tz).replace(tzinfo=None) for ti in times]
    utc_offsets_h = [to_local(ti, args.tz).utcoffset().total_seconds() / 3600.0 for ti in times]
    offset_hours = anchor_local.utcoffset().total_seconds() / 3600.0
    y_label = (tr("ylabel_count", m=args.obs_minutes)
               if args.obs_minutes != 60.0 else tr("ylabel_rate_all"))

    make_plot(local_times, offset_hours, scenario_curves, total_zhr_curve,
              tr("title_tonight", desc=loc_desc), args.plot_output,
              show=not args.no_show, tz_name=args.tz, lat=loc.lat.deg, lon=loc.lon.deg, y_label=y_label,
              utc_offsets_h=utc_offsets_h, zhr_band=zhr_band, zhr_peak_bar=zhr_peak_bars)


def fix_negative_location_arg(argv: list[str]) -> list[str]:
    """argparse misparses a value like '-33.8688,151.2093' following
    --location as an unrecognized OPTION, not a value: argparse's own
    leniency for negative numbers (e.g. '--dec -16.4' works fine) only
    covers plain numbers, and a comma-containing coordinate pair doesn't
    match that pattern. Rewrite ['--location', '-33...'] into
    ['--location=-33...'] before parsing, which argparse always accepts
    unambiguously, regardless of what the value looks like."""
    out = []
    i = 0
    while i < len(argv):
        if argv[i] == "--location" and i + 1 < len(argv) and argv[i + 1].startswith("-") and "," in argv[i + 1]:
            out.append(f"--location={argv[i + 1]}")
            i += 2
            continue
        out.append(argv[i])
        i += 1
    return out


def main() -> None:
    args = build_parser().parse_args(fix_negative_location_arg(sys.argv[1:]))
    set_language(args.language)

    if (args.datetime1 is None) != (args.datetime2 is None):
        sys.exit(tr("err_dt_pair"))

    if args.location is None and args.shower is not None and args.scenario:
        # Every scenario names its own place, so the user's own position is
        # irrelevant: take the first scenario's location as the main one
        # (used for the single-time report and the plot's local-time axis)
        # instead of geolocating by IP and asking for confirmation.
        specs = [parse_scenario_arg(sc) for sc in args.scenario]
        if all("location" in sp for sp in specs):
            args.location = specs[0]["location"]
            print(tr("loc_from_scenario", name=specs[0]["name"]))
    args.tz_given = args.tz is not None
    loc, tz_name, loc_desc = resolve_location_and_tz(args)
    args.tz = tz_name
    if args.location is None:
        args.location = f"{loc.lat.deg},{loc.lon.deg}"  # so --scenario's fallback still works
    resolve_sky_brightness(args)

    if args.shower is None:
        run_tonight_mode(args, loc, loc_desc)
        return

    t = Time(args.datetime) if args.datetime else Time.now()
    pred_info = None
    base = SHOWERS.get(args.shower.lower())
    if base is not None and "lambda_max" in base:
        anchor = t
        if args.datetime is None:
            if args.plot_center:
                anchor = Time(args.plot_center)
            elif args.datetime1 and args.datetime2:
                anchor = Time(args.datetime1) + (Time(args.datetime2) - Time(args.datetime1)) / 2
        shower_pred, pred_info, _ = apply_predictions(args.shower.lower(), base, anchor, args.predictions)
        if pred_info is not None:
            SHOWERS[args.shower.lower()] = shower_pred   # resolve_shower (and --zhr-peak) work on top of it
    shower, ra, dec, r = resolve_shower(args)
    if pred_info is not None and args.r is None:
        r = shower["r"]

    c = conditions_at(args, shower, ra, dec, loc, t)

    w = 21  # label column width
    print(f"{tr('rep_shower'):<{w}}{args.shower}  (r={r:g}, radiant RA={ra:.1f} Dec={dec:+.1f})")
    print(f"{tr('rep_time'):<{w}}{t.iso} UTC  ({to_local(t, args.tz).strftime('%Y-%m-%d %H:%M %Z')})")
    print(f"{tr('rep_location'):<{w}}{loc.lat.deg:.4f}, {loc.lon.deg:.4f}")
    print(f"{tr('rep_zhr'):<{w}}{c.zhr:.1f}" + ("" if args.zhr is not None or "lambda_max" not in shower
          else tr("rep_zhr_curve", peak=round(zhr_at_solar_longitude(shower, shower['lambda_max']), 1),
                                 lam=shower['lambda_max'])))
    if pred_info is not None:
        print(f"{tr('rep_prediction'):<{w}}" + tr("rep_prediction_line", src=pred_info["source"],
              lam=shower["lambda_max"], zhr=(f", ZHR={pred_info['zhr_peak']:g}" if "zhr_peak" in pred_info else ""),
              path=os.path.relpath(pred_info["path"])))
    show_unc = args.show_zhr_uncertainty and args.zhr is None and "lambda_max" in shower
    if show_unc:
        unc = zhr_uncertainty(shower, [shower["lambda_max"]], 4000, np.random.default_rng(args.seed))
        tpk = peak_time_near(shower, t)
        dt_days = unc["sigma_lambda"] / 0.98561
        fmt = lambda x: to_local(x, args.tz).strftime('%Y-%m-%d %H:%M %Z')
        print(f"{tr('rep_zhr_unc_peak'):<{w}}" + tr("rep_zhr_unc_peak_line", t=fmt(tpk),
              a=fmt(tpk - dt_days * u.day), b=fmt(tpk + dt_days * u.day)))
        print(f"{tr('rep_zhr_unc_height'):<{w}}" + tr("rep_zhr_unc_height_line",
              z=zhr_at_solar_longitude(shower, shower["lambda_max"]), lo=unc["peak_lo"], hi=unc["peak_hi"]))
        print(tr("rep_zhr_unc_warn"))
    if args.shower.lower() == "perseids" and args.zhr is None and args.zhr_peak is None:
        print(tr("rep_perseid_note"))
    print(f"{tr('rep_radiant'):<{w}}{tr('rep_radiant_deg', v=c.radiant_alt)}"
          + (tr("rep_radiant_below") if c.radiant_alt <= 0 else ""))
    if 0 < c.radiant_alt < 10:
        print(tr("warn_radiant_low"))
    print(f"{tr('rep_sun'):<{w}}{tr('rep_sun_alt', v=c.sun_alt)}"
          + (tr("rep_sun_dark") if c.sun_alt <= -18 else tr("rep_sun_twilight", loss=sun_mag_loss(c.sun_alt))))
    print(f"{tr('rep_moon'):<{w}}{tr('rep_moon_line', alt=c.moon_alt, pct=c.moon_illum * 100)}"
          + (tr("rep_moon_below") if c.moon_alt <= 0 else ""))
    bortle_note = (tr("bortle_note_atlas", b=c.bortle_display) if args.worldatlas
                   else tr("bortle_note_table", b=args.bortle))
    print(f"{tr('rep_lm'):<{w}}{c.lm:.2f}  "
          + tr("rep_lm_detail", note=bortle_note, moon=moon_mag_loss(c.moon_illum, c.moon_alt, c.sqm0),
               sun=sun_mag_loss(c.sun_alt)))
    print(f"{tr('rep_vis'):<{w}}{horizon_visible_fraction(args.horizon_obstruction) * max(1 - args.cloud_cover/100, 0):.2f}"
          f"  (F = {c.F:.2f})")
    print()

    rng = np.random.default_rng(args.seed)

    if args.deterministic:
        hr = hourly_rate(c.zhr, c.radiant_alt, c.F, r, c.lm)
        lam = hr * (args.obs_minutes / 60.0)
        print(f"{tr('rep_hr'):<22}{tr('rep_hr_unit', v=hr)}")
        print(tr("rep_count_det", m=args.obs_minutes, lam=lam, sd=math.sqrt(max(lam, 0.0))))
    else:
        inp = Inputs(zhr=c.zhr, r=r, lm_central=c.lm, radiant_alt=c.radiant_alt, F=c.F,
                     sigma_zhr_rel=args.sigma_zhr_rel, sigma_r=args.sigma_r, sigma_lm=args.sigma_lm)
        samples = simulate(inp, args.samples, rng)
        p16, p50, p84 = np.percentile(samples, [16, 50, 84])
        print(f"{tr('rep_hr'):<22}{tr('rep_hr_unit', v=p50)}")
        print(f"{tr('rep_pct_label'):<22}{p16:.1f} - {p84:.1f}")
        print(f"{tr('rep_meanstd_label'):<22}{tr('rep_meanstd', m=samples.mean(), s=samples.std())}")

        counts = simulate_counts(samples, args.obs_minutes, rng)
        cp16, cp50, cp84 = np.percentile(counts, [16, 50, 84])
        print()
        print(tr("rep_count", m=args.obs_minutes, c=cp50, lo=cp16, hi=cp84))
        print(tr("rep_count_note"))

    if args.plot:
        if args.datetime1 and args.datetime2:
            start = Time(args.datetime1)
            end = Time(args.datetime2)
            center = start + (end - start) / 2
        else:
            if args.plot_center:
                center = Time(args.plot_center)
            elif "lambda_max" in shower:
                center = peak_time_near(shower, t)
            else:
                center = t
            plot_days = args.plot_days if args.plot_days is not None else 3.0
            start = center - plot_days * u.day
            end = center + plot_days * u.day

        step = TimeDelta(args.plot_step_minutes * 60, format="sec")
        n_steps = max(int(round((end - start).sec / (args.plot_step_minutes * 60))), 1) + 1
        times = [start + i * step for i in range(n_steps)]

        shocks = (rng.standard_normal(args.plot_samples),
                  rng.standard_normal(args.plot_samples),
                  rng.standard_normal(args.plot_samples))

        if args.scenario:
            scenarios = [build_scenario(parse_scenario_arg(s), args) for s in args.scenario]
        else:
            scenarios = [(args, loc, None)]

        zhr_curve = []
        scenario_curves = [{"name": name, "medians": [], "p16s": [], "p84s": []}
                            for _, _, name in scenarios]
        for ti in times:
            for (sargs, sloc, _), curve in zip(scenarios, scenario_curves):
                ci = conditions_at(sargs, shower, ra, dec, sloc, ti)
                inp = Inputs(zhr=ci.zhr, r=r, lm_central=ci.lm, radiant_alt=ci.radiant_alt, F=ci.F,
                             sigma_zhr_rel=args.sigma_zhr_rel, sigma_r=args.sigma_r, sigma_lm=args.sigma_lm)
                s = simulate(inp, args.plot_samples, rng, shocks=shocks)
                # Central line from the raw (un-noised) rate median -- see
                # the matching comment in run_tonight_mode() for why the
                # noisy count distribution's own median would introduce a
                # systematic low bias at low rates (Gamma/Poisson skew).
                mid = float(np.median(s)) * (args.obs_minutes / 60.0)
                counts = simulate_counts_continuous(s, args.obs_minutes, rng)
                lo, hi = np.percentile(counts, [16, 84])
                curve["p16s"].append(lo); curve["medians"].append(mid); curve["p84s"].append(hi)
            zhr_curve.append(conditions_at(args, shower, ra, dec, loc, ti).zhr * (args.obs_minutes / 60.0))

        title = tr("title_single", shower=args.shower, m=args.obs_minutes)
        y_label = (tr("ylabel_count", m=args.obs_minutes)
                   if args.obs_minutes != 60.0 else tr("ylabel_rate"))
        # Display time zone of each scenario. If they all agree, that zone is
        # the plot's local-time axis (as before); if not, make_plot uses UTC as
        # the primary axis with one local-midnight axis per distinct zone.
        scn_tz = [getattr(sa, "tz", args.tz) for sa, _, _ in scenarios]
        axis_tz = scn_tz[0] if len(set(scn_tz)) == 1 else args.tz
        failed = [nm for (sa, sl, nm) in scenarios
                  if getattr(sa, "tz_unknown", False)
                  and abs(((sl.lon.deg - loc.lon.deg) + 180.0) % 360.0 - 180.0) > 7.5]
        if failed:
            print(tr("warn_tz_unknown", names=", ".join(f"'{nm}'" for nm in failed), tz=args.tz))
        for curve, tzn in zip(scenario_curves, scn_tz):
            curve["utc_offsets_h"] = [to_local(ti, tzn).utcoffset().total_seconds() / 3600.0 for ti in times]
        print(tr("plot_start", a=to_local(start, axis_tz).strftime('%Y-%m-%d %H:%M %Z'),
                 b=to_local(end, axis_tz).strftime('%Y-%m-%d %H:%M %Z'), n=n_steps))
        local_times = [to_local(ti, axis_tz).replace(tzinfo=None) for ti in times]
        utc_offsets_h = [to_local(ti, axis_tz).utcoffset().total_seconds() / 3600.0 for ti in times]
        offset_hours = to_local(center, axis_tz).utcoffset().total_seconds() / 3600.0
        utc_times = [ti.datetime for ti in times]
        zhr_band = zhr_peak_bar = None
        if args.show_zhr_uncertainty and args.zhr is None and "lambda_max" in shower:
            scale = args.obs_minutes / 60.0
            unc = zhr_uncertainty(shower, [solar_longitude(ti) for ti in times], args.plot_samples,
                                  np.random.default_rng(args.seed))
            zhr_band = (unc["lo"] * scale, unc["hi"] * scale)
            tpk = peak_time_near(shower, center)
            dtd = unc["sigma_lambda"] / 0.98561 * u.day
            both = lambda x: (to_local(x, axis_tz).replace(tzinfo=None), x.datetime)
            zhr_peak_bar = [(both(tpk), both(tpk - dtd), both(tpk + dtd),
                             zhr_at_solar_longitude(shower, shower["lambda_max"]) * scale)]
        make_plot(local_times, offset_hours, scenario_curves, zhr_curve, title,
                  args.plot_output, show=not args.no_show, tz_name=axis_tz,
                  lat=loc.lat.deg, lon=loc.lon.deg, y_label=y_label,
                  utc_offsets_h=utc_offsets_h, utc_times=utc_times,
                  zhr_band=zhr_band, zhr_peak_bar=zhr_peak_bar)


if __name__ == "__main__":
    main()

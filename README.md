# Meteor True Rate

**How many meteors will *you* actually see?**

Meteor shower forecasts quote the *Zenithal Hourly Rate* (ZHR): the number of meteors a single observer would count in one hour under a perfect sky (radiant at the zenith, limiting magnitude 6.5, nothing obstructing the view). Real observers almost never have that. This tool turns a shower's ZHR into the **hourly rate (HR) you can expect at your place, at your time, under your sky** — with an uncertainty band — and plots it against the theoretical ZHR.

![Geminids 2026 from Copenhagen: expected rate versus ZHR](docs/geminids_2026.png)

*The 2026 Geminids as seen from just outside Copenhagen (Vestamager, 55.598° N, 12.535° E) under a Bortle-6 sky (default conditions: no clouds, free horizon). The solid line is the median expected rate, the shaded blue band the 16th–84th percentile. The dashed line is the theoretical ZHR; the faint orange band and the horizontal bar show how uncertain its height/width and the time of its peak are. Note how the observed rate collapses in daylight, and how far below the ZHR it stays.*

```bash
python meteor_true_rate.py --shower geminids --datetime 2026-12-14T01:00 \
    --location 55.598135,12.535400 --bortle 6 --seed 1 \
    --plot --no-show --plot-output docs/geminids_2026.png
```

---

## Contents

1. [Quick start for people who use a terminal](#1-quick-start-for-people-who-use-a-terminal)
2. [Quick start for everyone else (macOS, Windows, Linux)](#2-quick-start-for-everyone-else-macos-windows-linux)
3. [Philosophy: why ZHR is rarely what you will see](#3-philosophy-why-zhr-is-rarely-what-you-will-see)
4. [What the program can show you](#4-what-the-program-can-show-you)
5. [What affects the rate, and what the code models](#5-what-affects-the-rate-and-what-the-code-models)
6. [What the code does *not* model (assumptions and limitations)](#6-what-the-code-does-not-model-assumptions-and-limitations)
7. [Examples with expected output](#7-examples-with-expected-output)
8. [Command-line reference](#8-command-line-reference)
9. [The physics in more detail](#9-the-physics-in-more-detail)
10. [Roadmap](#10-roadmap)
11. [Testing and validation status](#11-testing-and-validation-status)
12. [Repository contents](#12-repository-contents)
13. [References](#13-references)
14. [License, data licenses and how to cite](#14-license-data-licenses-and-how-to-cite)

---

## 1. Quick start for people who use a terminal

You need Python 3.10 or newer. (Developed and tested with Python 3.13, NumPy 2.5, Astropy 8.0 and Matplotlib 3.11.)

```bash
git clone https://github.com/anisotropela/meteor-true-rate.git
cd meteor-true-rate

python -m venv .venv
source .venv/bin/activate          # Windows (cmd): .venv\Scripts\activate
pip install -r requirements.txt

# What will I see during the Geminid maximum, just outside Copenhagen, under a Bortle-6 sky?
python meteor_true_rate.py --shower geminids --datetime 2026-12-14T01:00 \
    --location 55.598135,12.535400 --bortle 6 --plot
```

With conda instead of pip: `conda install -c conda-forge numpy astropy matplotlib timezonefinder rasterio`.

Four things to know right away:

* `--datetime` is **UTC**. `--tz Europe/Copenhagen` (or any IANA time zone) only changes how times are *displayed*.
* `--location` accepts `lat,lon[,height_m]`, one of the built-in names (`koebenhavn`, `kbh`, `esbjerg`, `roenne`) or a free-text place name (looked up through OpenStreetMap Nominatim, which needs internet). Without `--location` the program guesses your location from your IP address (it sends your public IP to the free ip-api.com service).
* Messages, prompts and plot labels are in English by default; add `--language dansk` for Danish. (The `--help` text is always English.)
* Sky brightness: give `--bortle N` (1 = darkest, 9 = inner city), or point to a World Atlas raster with `--worldatlas` (see [Sky brightness](#sky-brightness)). With neither, the program looks for the raster at `World_Atlas_2015/World_Atlas_2015.tif`; if it is not there you are asked for a Bortle value (or 4.0 is used when not interactive).

Run it with no arguments to get a "what is up tonight?" summary of every active shower:

```bash
python meteor_true_rate.py
```

More examples are in [section 7](#7-examples-with-expected-output). `python meteor_true_rate.py --help` lists all options.

---

## 2. Quick start for everyone else (macOS, Windows, Linux)

No programming experience is needed, but you will type a few commands into a *terminal window*. Everything below is done once, except the last step.

### Step 1: Install Python

* **Windows:** download the installer from <https://www.python.org/downloads/>. **On the first screen of the installer, tick "Add python.exe to PATH"**, then click *Install Now*.
* **macOS:** download the installer from <https://www.python.org/downloads/> and run it. (Newer Macs may already have Python 3; Step 3 will tell you.)
* **Linux:** Python 3 is usually pre-installed. If not, install it with your package manager (for example `sudo apt install python3 python3-pip python3-venv`).

### Step 2: Download this program

On the GitHub page of this repository, click the green **Code** button, then **Download ZIP**. Unzip it somewhere you can find it, for example in your *Documents* folder. You now have a folder called `meteor-true-rate-main`.

### Step 3: Open a terminal in that folder

* **Windows:** open the unzipped folder in File Explorer, click in the address bar, type `cmd` and press Enter. A black window opens, already "inside" the folder.
* **macOS:** open the *Terminal* app (press ⌘-Space, type "Terminal"). Type `cd ` (with a space after it), drag the unzipped folder from Finder into the Terminal window, and press Enter.
* **Linux:** open a terminal in the folder (right-click → *Open in Terminal*).

Check that Python works by typing the following and pressing Enter. You should see a version number such as `Python 3.12.4`. On macOS and Linux use `python3` wherever this guide says `python`.

```
python --version
```

If you see *"python is not recognized"* (Windows), Python was installed without the PATH option. Run the installer again, choose *Modify*/*Repair* and tick *Add to PATH*, or try `py` instead of `python`.

### Step 4: Install the required packages (once)

```
python -m pip install -r requirements.txt
```

This downloads NumPy, Astropy, Matplotlib, timezonefinder and rasterio. It can take a few minutes. If `rasterio` fails to install you can still use everything except the optional World Atlas lookup. If `timezonefinder` fails to install, everything works except that the program cannot look up the local time zone of a place by itself (you can then give it with `--tz` and `tz=`). Install the others with `python -m pip install numpy astropy matplotlib`.

The program uses the Earth-orientation table that comes with Astropy (package `astropy-iers-data`) and does not download `finals2000A.all` from IERS on each run; the difference is far below anything that matters for meteor rates. To refresh the bundled table now and then: `python -m pip install -U astropy-iers-data`.

### Step 5: Run it

Copy this line (it must be a single line) into the terminal and press Enter:

```
python meteor_true_rate.py --shower geminids --datetime 2026-12-14T01:00 --location 55.598135,12.535400 --bortle 6 --plot
```

You will see a short text report and a plot window will open. Close the window to finish.

**Changing the inputs.** Replace the pieces of the command:

| Part | Meaning |
|---|---|
| `geminids` | The shower. Try `perseids`, `quadrantids`, `leonids`, `orionids`, … (all names are listed by `--help`). |
| `2026-12-14T01:00` | Date and time in **UTC** (year-month-day`T`hour:minute). |
| `55.598135,12.535400` | Your place: two numbers, latitude and longitude (here Vestamager, just outside Copenhagen; use a minus sign for south and west), a built-in name such as `koebenhavn`, or a city name (needs internet). The place sets where the radiant, sun and moon stand; how dark the sky is comes from the next number. |
| `6` | How bright your sky is: 1 (very dark) to 9 (inner city). A suburb or the edge of a city is typically 5–7; central Copenhagen is closer to 8–9. |

Add `--cloud-cover 30` for 30 % clouds, or `--horizon-obstruction 15` if trees or buildings block everything below 15° altitude. Without `--plot` you only get the text report.

**Tip for Windows users:** examples in this README sometimes span several lines with a `\` at the end of each line. That works on macOS and Linux only. On Windows, put the whole command on one line.

---

## 3. Philosophy: why ZHR is rarely what you will see

The ZHR is a standardised, idealised number. It is what an observer would count if the shower's radiant stood in the zenith, the sky were dark enough to see stars of magnitude 6.5, and the whole sky were free of clouds and obstructions. It is excellent for comparing showers and for describing how a shower evolves through time. It is a poor prediction of what **you** will count.

Each real-world departure from the ideal removes meteors:

* the radiant is rarely at the zenith, and the closer it is to the horizon the fewer meteors you see (the model gives none once it has set),
* most people observe from skies far brighter than limiting magnitude 6.5, where the faint meteors, which dominate the counts, are lost,
* moonlight and twilight brighten the sky further,
* clouds, trees and buildings hide part of the sky.

A forecast that says "ZHR 100" invites the expectation of 100 meteors per hour. This program exists to replace that expectation with a number, and an uncertainty, that fits your situation. In the example at the top of this page the model's theoretical ZHR peaks at about 140, but the median rate from a Bortle-6 site just outside Copenhagen is only about 45 meteors per hour at the very best moment, and far less for the rest of the night, because the radiant is lower or the sky is brighter. The nights before and after the maximum are lower still.

The aim is a model that is **simple enough to understand and to check** and whose assumptions are stated openly (see [section 6](#6-what-the-code-does-not-model-assumptions-and-limitations)). Where the code uses a published number, the source is given in a comment next to it; where it uses a rough approximation of its own, the comment says so.

---

## 4. What the program can show you

* **The expected rate right now or at a chosen time** — median HR, the 16th–84th percentile range (roughly ±1σ), the mean, and the **expected count** during an observing session of `--obs-minutes` length, including Poisson counting noise.
* **HR as a function of time** (`--plot`) — a curve with a shaded uncertainty band, next to the theoretical ZHR curve, with a local-time axis at the bottom and a UTC axis at the top (for places in different time zones, see [example 11](#11-comparing-places-in-different-time-zones)). The rate falls to zero when the sun is up or the radiant is below the horizon.
* **Scenario comparison** (`--scenario`) — several sets of conditions (places, sky brightness, clouds, horizon…) drawn on the same axes, for example "city centre versus countryside".
* **"What is up tonight?"** (no `--shower`) — the contribution of *every* shower in the database over a three-night window, summed, plus sporadic background meteors, shown as a stacked plot.
* **Year-long overview** (`--plot-days 183`) — the same, for a whole year.
* **The uncertainty of the ZHR curve itself** (on by default, `--no-show-zhr-uncertainty` turns it off) — a faint orange band round the dashed ZHR curve for the uncertain height and width of the peak, and a horizontal orange bar at the peak for the uncertain time of the peak, plus the same numbers and a warning in the text report. The rate itself is always computed for the most likely ZHR curve; see [section 9.7](#97-uncertainty-of-the-zhr-curve-itself).
* **This year's predictions** — if `predictions/<year>.json` exists (for example taken from the IMO Meteor Shower Calendar), its peak time, peak ZHR and other values replace the built-in ones for that year; see [section 9.8](#98-yearly-predictions).
* **Any shower you like** — supply your own radiant, ZHR and population index with `--ra`, `--dec`, `--zhr` and `--r`.

![Comparing three sets of conditions](docs/scenarios.png)

*Three observing scenarios for the Geminids (see [example 5](#7-examples-with-expected-output)). The same shower, the same night, but a city-centre sky, a dark but cloudy sky, and a dark sky with trees at 20° produce very different rates.*

---

## 5. What affects the rate, and what the code models

The central relation (the standard IMO visual-observing relation, see [section 9](#9-the-physics-in-more-detail)) is

$$
\mathrm{HR} \;=\; \frac{\mathrm{ZHR}\;\sin h_R}{F\; r^{\,6.5-L_m}}
$$

where `h_R` is the radiant altitude, `F` is a correction for the part of the sky you cannot see, `r` is the shower's population index and `L_m` is the limiting magnitude. Every effect below enters through one of these quantities.

| Effect | Enters through | How it is modelled | Status of the model |
|---|---|---|---|
| Shower activity through time | ZHR | Double-exponential profile in solar longitude, one or two components per shower | Published parameters (Jenniskens 1994, updated with Global Meteor Network values where available); the Perseid profile is a fit to a 10-year average of observer data, see [section 9.2](#92-the-shape-of-the-zhr-curve-and-why-some-showers-need-two-components) |
| Radiant altitude | `sin h_R` | Radiant at fixed RA/Dec, altitude computed with Astropy | IMO relation; valid for 10° ≤ h_R ≤ 90°. The program prints a **warning below 10°** |
| Sky brightness | `L_m` | Either a Bortle-class table or the Falchi et al. (2016) World Atlas raster converted to limiting magnitude | Atlas: published data plus an empirical conversion. Bortle table: a commonly used table, not tied to a single source |
| Moonlight | `L_m` | Sky brightness added by the moon, for an observer looking 50° up in the direction opposite to the moon, added to the moonless sky; `L_m` is the resulting drop in limiting magnitude. Depends on phase (with the opposition surge: a half moon is ~11× fainter than a full moon), moon altitude, extinction and how dark the site is | Krisciunas & Schaefer (1991), PASP 103, 1033 |
| Twilight | `L_m` | Magnitude loss = 0.04 × (sun altitude + 18°)² mag for a sun altitude above −18° | **Own rough approximation**; makes the rate drop to zero in daylight |
| Clouds | `F` | A uniformly random fraction of the sky is blocked, `F = 1/(1 − cloud fraction)` | IMO convention for `F`; the assumption that clouds hide a random patch rather than a specific part is a simplification |
| Trees, buildings, hills | `F` | Everything below a chosen altitude is blocked; the visible fraction of the hemisphere is 1 − sin(h₀) | Simple geometry; see the [limitations](#6-what-the-code-does-not-model-assumptions-and-limitations) |
| Brightness of meteors | `r` | Population index per shower, constant in time | Published values, with updates from GMN |
| Background (sporadic) meteors | extra sources | Four fixed sources (north and south apex, antihelion, helion) with constant ZHR | Rough, see [section 9.6](#96-sporadic-sources) |
| Uncertainties | Monte Carlo | ZHR, `r` and `L_m` are varied randomly; Poisson noise added to counts | Default widths are the author's choice, adjustable on the command line |
| Uncertainty of the ZHR curve itself | Shown, not propagated | Peak height and width (band) and peak time (bar) drawn round the most likely curve | Default widths are the author's own estimates; per-shower values can be given, see [section 9.7](#97-uncertainty-of-the-zhr-curve-itself) |
| This year's peak time and peak ZHR | `lambda_max`, ZHR | Read from `predictions/<year>.json` when it exists | As good as the source of the file (usually the IMO calendar) |

### Sky brightness

* **`--bortle N`** uses a table that converts the Bortle class (1–9; fractional values are interpolated) to naked-eye limiting magnitude.
* **`--worldatlas FILE`** reads the artificial sky brightness at your coordinates from the *World Atlas of Artificial Night Sky Brightness* (Falchi et al. 2016), adds a fixed natural sky brightness, and converts the result to a limiting magnitude. Download the GeoTIFF from <https://doi.org/10.5880/GFZ.1.4.2016.001> and put it at `World_Atlas_2015/World_Atlas_2015.tif` (or pass the path). This needs the `rasterio` package. The Bortle number printed in this mode is only a display label; it is *not* used in the calculation, and a `bortle=` in a `--scenario` is ignored (the program warns you).
* Do not compare a Bortle-table run quantitatively with an atlas run: at the dark end the two are not on the same scale (the table gives a limiting magnitude of 7.8 for Bortle 1, the atlas cannot go darker than about 6.6 because of the fixed natural sky level).

---

## 6. What the code does *not* model (assumptions and limitations)

Please read this before relying on a number. The model is deliberately simple.

* **Where in the sky meteors are seen.** The formula treats all meteors in the visible sky as countable. In practice an observer looks in one direction, and meteors are seen preferentially near the line of sight (the farther from the gaze direction, the more faint meteors are missed). IMO recommends pointing the centre of the field roughly 20°–40° away from the radiant. The program does not model gaze direction or a limited field of view, so it gives a *typical* rate for a sky-wide observer; a real observer with a fixed gaze may see more or fewer. (A ring-shaped or detection-probability model was considered and deliberately left out because the published inputs needed for it are not firmly established.)
* **The `F` factor** is the geometric fraction of the sky hidden, not IMO's effective-field `F`, which weights the sky by how many meteors an observer actually sees at each position.
* **Low radiant altitudes.** Below about 10° the `sin h_R` correction is unreliable; the IMO Handbook recommends observing with the radiant above 20°. The program warns below 10° but still prints a number. The model's rate falls smoothly to zero as the radiant reaches the horizon and is exactly zero below it. In reality a few low, long-range "earthgrazer" meteors can still be seen when the radiant is slightly below the horizon (meteors are seen up to roughly a thousand kilometres away, where the radiant is higher); this is not modelled.
* **Moon and twilight.** The moon model assumes the observer looks 50° up, facing away from the moon, with a fixed extinction coefficient (0.20 mag/airmass); looking closer to the moon, or through hazier air, costs more. Krisciunas & Schaefer quote an accuracy of roughly 8–23 % in sky brightness. The twilight loss is a smooth guess.
* **Sky brightness is uniform over the sky.** In reality the sky is much brighter towards a nearby city and near the horizon, and the limiting magnitude varies with altitude (extinction).
* **Natural sky brightness is fixed** (22.00 mag/arcsec², used with the World Atlas). Zodiacal light, airglow and the solar cycle change the true natural level, so a "pristine" site such as Point Nemo gets the same value as any other site with no artificial light.
* **The Bortle label** is only a display convention built from sky-brightness ranges. Neighbouring values near Bortle 1 can differ strongly for a tiny change in brightness because the Bortle 1 range is only 0.01 mag wide. It does not influence the calculation when the World Atlas is used.
* **Radiants are fixed.** The radiant position at the time of maximum is used throughout a plot window; the drift of the radiant over days is ignored.
* **Population index** `r` is constant in time for each shower.
* **No outbursts or storms.** Only the smooth profile is modelled. A specific year can differ (for example the IMO calendar for 2026 expects the normal annual Perseid activity (outside dust-trail encounters) to be lower than the traditional ZHR of 100, and mentions a possible short filament encounter with a ZHR of up to about 43). Use `--zhr-peak` to rescale a shower's peak for a specific year, or put the year's predicted peak time and ZHR in a predictions file ([section 9.8](#98-yearly-predictions)). Outbursts from dust trails are still not modelled.
* **Sporadic sources** have a constant ZHR throughout the year (the real values vary seasonally by perhaps a factor of 1.5–2), and the toroidal sources are left out because no widely agreed simple model exists. The "all sources" total is therefore slightly low.
* **The observer.** Experience, dark adaptation, fatigue and attention are not modelled. The result is a typical *rate*, not a prediction of your personal count; the Poisson noise in the expected count is real, though.
* **Default uncertainties** (15 % in ZHR, 0.05 in `r`, 0.25 mag in limiting magnitude) are reasonable round numbers chosen by the author, not derived from data. Change them with `--sigma-zhr-rel`, `--sigma-r` and `--sigma-lm`.
* **The uncertainty of the ZHR curve is shown, not propagated.** The rate and its band are for the most likely ZHR curve only. The orange band and bar show how uncertain that curve is, but the rate band does not include it, so the true rate can lie outside the blue band. The default widths of the orange band and bar (±0.10° in the time of the peak, ±20 % in the slope B, a log-normal factor with σ = 0.30 in the total activity) are the author's own estimates, used for every shower unless a better value is given; see [section 9.7](#97-uncertainty-of-the-zhr-curve-itself).
* **The rate can exceed the ZHR.** When the limiting magnitude is better than 6.5 (very dark sky) and `r` is large, the formula gives HR > ZHR for a high radiant. That is correct behaviour of the relation, not a bug.

---

## 7. Examples with expected output

Numbers are real output, rounded. The Monte Carlo makes the percentiles wobble by a few percent between runs unless you fix `--seed`. Add `--no-show --plot-output FILE.png` to `--plot` to save the figure instead of opening a window. Examples with a trailing `\` are for macOS/Linux; on Windows write them on one line.

### 1. Standard run: "what is up tonight?"

```bash
python meteor_true_rate.py
```

Auto-detects your location and sky brightness and prints the expected rate for every shower active in a three-night window (local noon yesterday until local noon the day after tomorrow), plus sporadic sources. A stacked plot shows each shower and the total against the theoretical maximum. Offline version:

```bash
python meteor_true_rate.py --location koebenhavn --bortle 4
```

### 2. One shower at a future time: "What will I see when the Geminids peak?"

```bash
python meteor_true_rate.py --shower geminids --datetime 2026-12-14T01:00 \
    --tz Europe/Copenhagen --location koebenhavn --bortle 5 --seed 1
```

```
Shower:              geminids  (r=1.9, radiant RA=112.0 Dec=+33.0)
Time:                2026-12-14 01:00:00.000 UTC  (2026-12-14 02:00 CET)
ZHR (at this time):  113.6  (activity curve, peak ZHR=114.5 at solar longitude 262.0)
Radiant altitude:    +67.2 deg
Sun:                 alt -51.2 deg  (fully dark)
Moon:                alt -45.8 deg, 20% illuminated  (below horizon, no effect)
Limiting magnitude:  5.80  (Bortle 5, moon loss 0.00 mag, sun loss 0.00 mag)
Visible sky fraction:1.00  (F = 1.00)
Expected hourly rate: 66.5 meteors/hour
  16th - 84th pct:    52.8 - 82.1
Expected COUNT in a 60-minute session: 66  (16th-84th pct: 51 - 84)
```

(The "peak ZHR=114.5" in the ZHR line is the amplitude of the main component only; the summed curve, which the plot shows, peaks higher because the Geminid profile has a second, broader component. See the [roadmap](#10-roadmap).)

### 3. The same, with a plot centred on the peak (±3 days by default)

```bash
python meteor_true_rate.py --shower geminids --location koebenhavn --bortle 4 --plot
```

This produces the figure at the top of this page.

### 4. Extended use: a specific place, clouds, trees, moon and observing time

```bash
python meteor_true_rate.py --shower perseids --datetime 2026-08-12T22:00 \
    --tz Europe/Copenhagen --location esbjerg --bortle 3 --cloud-cover 30 \
    --horizon-obstruction 15 --obs-minutes 30 --moon-illum 0.2 --moon-alt 20 --seed 1
```

Gives a limiting magnitude of 6.63, a visible sky fraction of 0.52 (`F = 1.93`), about 24 meteors per hour (16th–84th percentile 19–30), and about 12 meteors (8–16) in a 30-minute session. `--moon-illum`, `--moon-alt` and `--sun-alt` override the computed sky state.

### 5. Compare conditions side by side

Syntax: `"Name:key=value;key=value"` with keys `location`, `tz`, `bortle`, `cloud-cover`, `horizon-obstruction`, `moon-alt`, `moon-illum`, `sun-alt` and `zhr`. Anything not given is taken from the main options. If every scenario has its own `location` and `--location` is not given, the first scenario's place is used as the main location for the printed report, so the program does not try to guess your position from your IP address. (The plot's time axes follow the scenarios' own time zones, not the first scenario; see example 11.)

```bash
python meteor_true_rate.py --shower geminids --datetime 2026-12-14T01:00 \
    --location koebenhavn --bortle 4 --plot --plot-days 2 \
    --scenario "City centre:location=55.68,12.57;bortle=7" \
    --scenario "Countryside, 60% cloud:location=esbjerg;bortle=3;cloud-cover=60" \
    --scenario "Countryside, trees at 20 deg:bortle=3;horizon-obstruction=20"
```

This produces the scenario figure in [section 4](#4-what-the-program-can-show-you).

Scenarios may also be in different time zones; the plot handles that automatically, see [example 11](#11-comparing-places-in-different-time-zones).


### 6. An explicit time window

```bash
python meteor_true_rate.py --shower perseids --location koebenhavn --bortle 4 \
    --datetime1 2026-07-15T00:00:00 --datetime2 2026-08-25T00:00:00 --plot
```

![The whole Perseid season from Copenhagen](docs/perseid_season.png)

*The whole Perseid season. Each spike is one night; the dashed line is the ZHR. From Copenhagen, short summer nights keep the observed rate well below the ZHR.*

For a window of a given number of days around a given time, use `--plot-center TIME --plot-days N`.

### 7. A year-long overview

```bash
python meteor_true_rate.py --datetime 2026-07-01T12:00 --location koebenhavn \
    --bortle 4 --plot-days 183 --plot-step-minutes 360 --plot-samples 200
```

![Year overview from Copenhagen](docs/year_overview.png)

*All showers plus sporadic background meteors through the year (takes about a minute). The dashed line is the theoretical maximum. From Copenhagen the Geminids and the Perseids stand out.*

### 8. A shower that is not in the list

```bash
python meteor_true_rate.py --shower myshower --ra 100 --dec 20 --zhr 30 --r 2.3 \
    --datetime 2026-12-20T22:00 --location koebenhavn --bortle 4 --deterministic
```

`--deterministic` skips the Monte Carlo and prints only the central value. This example gives about 6.6 meteors per hour because the bright moon (86 % illuminated and high in the sky) costs 1.3 magnitudes. `--zhr` sets a *flat* ZHR; to rescale a built-in shower's peak while keeping its activity curve use `--zhr-peak`:

```bash
python meteor_true_rate.py --shower perseids --zhr-peak 60 \
    --datetime 2026-08-12T22:00 --location koebenhavn --bortle 4
```

### 9. Sky brightness from the World Atlas

```bash
python meteor_true_rate.py --shower geminids --worldatlas World_Atlas_2015/World_Atlas_2015.tif \
    --location 55.68,12.57
```

### 10. "What if" runs

```bash
python meteor_true_rate.py --shower geminids --datetime 2026-12-14T01:00 \
    --location koebenhavn --bortle 4 --moon-alt 60 --moon-illum 1 --seed 1
```

A high full moon cuts the limiting magnitude by 2.2 (to 4.1) and the rate from about 92 to about 22 meteors per hour, compared with the same command without the two moon options (the real moon is below the horizon then).

### 11. Comparing places in different time zones

When is a shower best seen, and does it depend on where you are? The program puts every scenario on **one common UTC axis**, so that the same instant is at the same horizontal position for everybody, and adds one extra axis for each local time. Here are the Quadrantids of January 2027 at three dark sites at about the same latitude (40.5°N) in Spain, the USA (Mountain time) and China, all with the same sky (`--bortle 3.5`):

```bash
python meteor_true_rate.py --shower quadrantids --datetime 2027-01-04 --plot --plot-days 2.5 \
    --bortle 3.5 --seed 1 \
    --scenario "Spain:location=40.51,-1.93" \
    --scenario "USA:location=40.51,-101.52" \
    --scenario "China:location=40.49,99.73"
```

![Quadrantids at three sites in different time zones](docs/time_zones.png)

*Predicted rate for the Quadrantids in Spain (blue, UTC+1), the USA (green, UTC-7) and China (red, UTC+8). The dashed orange curve is the ZHR, which is the same for everybody. The top axis is UTC. Under it, each time zone has its own axis in the colour of its curve, with a tick at every local midnight, labelled with the night it belongs to: `3/4 Jan` is the night from the evening of 3 January to the morning of 4 January.*

**How the axes work**

* **Time zones are found automatically** from each scenario's `location` (this needs the `timezonefinder` package, which is in `requirements.txt`). You can set one yourself with `tz=` in the scenario, for example `"China:location=40.49,99.73;tz=Asia/Shanghai"`, which always wins. `--tz` sets the zone for everything that has no `tz=` of its own.
* **The times are civil time**, i.e. what clocks on the wall show: the national time zone (all of China is UTC+8) and daylight-saving time included. That is neither *solar time* (which depends only on longitude) nor *standard time* (the zone without daylight saving). Offsets need not be whole hours: India is UTC+5:30 and is shown as such.
* **Scenarios that share a time zone share an axis.** If *all* scenarios are in the same time zone, the familiar layout is used instead: local time at the bottom and UTC at the top.
* **Label of a midnight tick:** a tick labelled `3/4 Jan` sits at local midnight in the middle of the observing night that starts on the evening of 3 January. Look at the curve in the nights *around* that tick, not at the date itself. Across a month boundary the label reads, for example, `31 Dec/1 Jan`.

**What the figure shows**

* The ZHR is a property of the meteor stream and has one peak for everybody: in the model, 125 at 00:08 UTC on 4 January. On local clocks that instant is **17:08 on 3 January** in the USA, **01:08 on 4 January** in Spain and **08:08 on 4 January** in China. So the *calendar date* of the ZHR peak depends on where you are.
* What each site *sees* differs, and the differences have nothing to do with the date: the highest rate of each curve falls in the last hours of the night 3/4 January, with about **86 per hour** in China (at 23:08 UTC, which is 07:08 local time, just before dawn and close to the ZHR peak), about **41 per hour** in Spain (at 05:08 UTC) and about **19 per hour** in the USA (at 12:08 UTC, 05:08 local). The Quadrantid maximum is narrow, so the rate drops quickly away from the ZHR peak, and the radiant (declination +45°) is low or below the horizon through the evening at 40°N and only climbs high towards morning. China is therefore the best placed, because the ZHR peak comes shortly before dawn with the radiant already high. In the USA the peak comes around dusk, when the radiant is still low.
* The Quadrantid peak time is a model value: the real peak can come hours earlier or later in a given year, so a forecast like this one is best read as "roughly this".

### 12. This year's predictions and the uncertainty of the ZHR curve

With `predictions/2027.json` in place (it holds the IMO calendar's values for the 2027 Quadrantids), a run for the Quadrantid maximum reads the predicted peak time and ZHR and reports how uncertain the curve is:

```bash
python meteor_true_rate.py --shower quadrantids --datetime 2027-01-04T04:00 \
    --location koebenhavn --bortle 4 --seed 1 --tz Europe/Copenhagen
```

```
Prediction:          IMO Meteor Shower Calendar 2027 (lambda_max=283.15, ZHR=80)  [predictions/2027.json]
Peak time:           2027-01-04 04:39 CET  (16th-84th pct: 2027-01-04 02:13 CET - 2027-01-04 07:05 CET)
Peak ZHR:            80  (16th-84th pct: 59 - 104)
  The rates below are for the most likely ZHR curve; the curve itself is uncertain
  (see above), so the real rate can be noticeably higher or lower.
...
Expected hourly rate: 51.9 meteors/hour
  16th - 84th pct:    40.6 - 65.3
```

The peak time may come about 2½ hours earlier or later than the most likely time, and the peak ZHR could be anything from about 60 to about 100, so the rate at 05:00 may in practice be quite different from the 41–65 shown. With `--plot` the same appears as a faint orange band round the dashed ZHR curve and a horizontal orange bar at its peak. `--no-show-zhr-uncertainty` leaves both out; `--predictions none` ignores the predictions file.

### Using it from Python

```python
import meteor_true_rate as m

shower = m.SHOWERS["geminids"]
print(m.zhr_at_solar_longitude(shower, 262.0))        # ZHR (all components) at solar longitude 262 deg
print(m.hourly_rate(zhr=114.0, radiant_alt_deg=67.0, F=1.0, r=1.9, lm=5.8))
```

---

## 8. Command-line reference

`python meteor_true_rate.py --help` gives the authoritative list. The main options are:

| Option | Meaning |
|---|---|
| `--shower NAME` | Shower name (51 are built in). Without it, "what is up tonight?" mode runs. |
| `--ra`, `--dec`, `--zhr`, `--r` | Define your own shower (radiant J2000 in degrees, flat ZHR, population index). Also override single values of a built-in shower. |
| `--zhr-peak X` | Rescale the peak ZHR of a built-in shower to `X`, keeping the activity curve. |
| `--datetime T` | Observation time (UTC, ISO 8601); default: now. |
| `--datetime1 T1 --datetime2 T2` | Explicit plot window (UTC). |
| `--tz ZONE` | Time zone used for display only. Default: looked up from the location (needs `timezonefinder`); else Europe/Copenhagen. |
| `--language L` | `english` (default) or `dansk`: language of messages, prompts and plot labels. |
| `--location L` | `lat,lon[,height_m]`, built-in name or place name. Default: guessed from IP address. |
| `--bortle N` | Bortle class 1–9. |
| `--worldatlas FILE` | World Atlas GeoTIFF; overrides `--bortle`. |
| `--cloud-cover P` | Cloud cover in percent. |
| `--horizon-obstruction DEG` | Altitude below which the view is blocked. |
| `--moon-illum X`, `--moon-alt DEG`, `--sun-alt DEG` | Override the computed sky state. |
| `--obs-minutes M` | Length of your observing session, for the expected count (default 60). |
| `--samples N`, `--seed S` | Monte Carlo size and random seed. |
| `--sigma-zhr-rel`, `--sigma-r`, `--sigma-lm` | Widths of the assumed uncertainties. |
| `--show-zhr-uncertainty` / `--no-show-zhr-uncertainty` | Show (default) or hide the uncertainty of the ZHR curve itself: band, peak-time bar and report lines. |
| `--predictions FILE` | Predictions file to use instead of `predictions/<year>.json`; `none` ignores predictions. |
| `--deterministic` | Skip the Monte Carlo. |
| `--plot`, `--no-show`, `--plot-output FILE` | Plot, do not open a window, save to a PNG. |
| `--plot-center T`, `--plot-days D` | Plot window around a time. |
| `--plot-step-minutes M`, `--plot-samples N` | Time step and Monte Carlo size per step in plots (lower for speed). |
| `--scenario "Name:key=value;…"` | Compare several sets of conditions (repeatable). |

---

## 9. The physics in more detail

### 9.1 The main equation

The International Meteor Organization (IMO) defines the ZHR of a shower through the relation between the hourly rate HR counted by an observer and the conditions:

$$
\mathrm{ZHR} \;=\; \mathrm{HR}\;\frac{F\; r^{\,6.5-L_m}}{\sin h_R}
\qquad\Longleftrightarrow\qquad
\mathrm{HR} \;=\; \mathrm{ZHR}\;\frac{\sin h_R}{F\; r^{\,6.5-L_m}} .
$$

The three correction factors have simple origins:

* **Limiting magnitude, `r^(6.5 − L_m)`.** The population index `r` is the ratio of the number of meteors in one magnitude bin to that in the next brighter one. Fainter meteors are more numerous by a factor `r` per magnitude. An observer whose sky only shows meteors down to `L_m` sees fewer meteors than one with limit 6.5 by the factor `r^(6.5 − L_m)`. For `r = 2` each magnitude of lost limiting magnitude halves the rate.
* **Radiant altitude, `sin h_R`.** Meteors of a shower arrive from parallel directions. The lower the radiant, the fewer meteors enter the observer's atmospheric "collecting area" perpendicular to the stream, in proportion to `sin h_R`, so the rate drops towards zero as the radiant sets. The IMO Handbook gives this geometric correction as `z = 1/sin h_R` and states that it is valid for radiant altitudes between 10° and 90°; below that other effects (extinction, projection) make it unreliable, and IMO recommends observing with the radiant above 20°. The code clamps `sin h_R` at zero for a radiant below the horizon.
* **Obstructed sky, `F`.** If a fraction `k` of the sky is hidden (by clouds, trees or buildings), you see only the fraction `1 − k` of the meteors, so `F = 1/(1 − k)`. In this program `k` combines a cloud fraction `c` and an obstructed horizon band up to altitude `h₀`: the visible fraction is `(1 − c)(1 − sin h₀)`. The factor `1 − sin h₀` is the fraction of the *area* of the visible hemisphere above altitude `h₀`; it assumes meteors are spread uniformly over the sky (see the [limitations](#6-what-the-code-does-not-model-assumptions-and-limitations)).

### 9.2 The shape of the ZHR curve, and why some showers need two components

As the Earth crosses a meteoroid stream, the ZHR rises to a maximum and falls again. Following Jenniskens (1994), the code describes the profile with a **double exponential** in solar longitude λ:

$$
\mathrm{ZHR}(\lambda) \;=\; \mathrm{ZHR}_{\max}\;10^{-B_\pm\,|\lambda-\lambda_{\max}|},
$$

with one slope `B₋` before the maximum (`b_rise` in the code) and another, `B₊`, after it (`b_decline`). Solar longitude is the natural variable because it measures the Earth's position in its orbit; the Earth moves about 0.9856° per day, so one degree is roughly one day, and `B` can be read as "decades of ZHR lost per degree (≈ per day)". A large `B` (the Quadrantids: 2.5) means a very short peak of a few hours, a small `B` (the Orionids: about 0.08) a broad maximum lasting days.

**Why two components?** For several showers a single exponential does not fit: a narrow peak sits on top of a much broader, lower "base". Jenniskens (1994) fitted such showers with a *peak* component and a broad component, which he calls "background" (for example the Quadrantids: peak ZHR ≈ 110 with `B` = 2.5, broad component ZHR ≈ 20 with `B` ≈ 0.4). The broad component is part of the shower itself and counts towards the shower's quoted ZHR; it is not the same as the *sporadic* background (meteors that belong to no shower, [section 9.6](#96-sporadic-sources)). Note that the table's `zhr` is the peak component alone: the shower's total peak ZHR is `zhr` plus the broad component at maximum (for the Geminids 114.5 + 27.9 ≈ 142), and `--zhr-peak` sets that total. The usual physical interpretation is that the two come from meteoroids of different age and spatial distribution: a narrow, dense core (young, concentrated material, giving a sharp peak) embedded in an older, more dispersed part of the stream (giving a broad base). The program simply **adds** the components.

![The two-component Perseid profile](docs/perseid_profile.png)

*The Perseid profile used here: a sharp component with the maximum, and a broad component that extends over weeks. The small kink at λ ≈ 135.1° is where the broad component switches from its rising to its declining slope. The total peaks at 100.*

For the **Perseids** the parameters come from a nonlinear least-squares fit of a double exponential to the 10-year (2009–2019) average ZHR curve shown by Stellar Discovery, which in turn is based on IMO's observer-submitted rate database (fit scatter about 0.12 in log10). The amplitudes were then scaled so that the combined curve peaks at about 100, in line with commonly quoted peak ZHR values (the broad component contributes about 13 of those 100 at the maximum). The sharpness of the main peak is close to that found independently by Moorhead et al. (2019). Because the underlying curve is a 10-year average of observer data, the Perseid profile describes a *typical* year; individual years differ. For the other showers the code comments name the table and row each number comes from.

Other details of the profile model:

* **Solar-longitude equinox.** Literature values of `λ_max` are tabulated for different equinoxes (Jenniskens 1994 uses B1950.0). The code uses the *fixed J2000.0* equinox throughout and adds 0.70° to B1950.0 values. Using the equinox of date instead shifts peaks by about 9 hours.
* **Peak time.** The time of maximum is found by iterating on the solar longitude with 0.9856° per day.
* **Updates.** For several showers `λ_max` and `r` were replaced by the values in the Global Meteor Network (GMN) operational shower table; Jenniskens' slopes were kept because GMN publishes no equivalent shape fit.
* **`--zhr-peak X`** solves for the amplitude of the primary component such that the combined curve peaks at `X`, keeping all other components fixed.

### 9.3 Sky brightness and limiting magnitude

With the World Atlas the chain is:

1. The atlas gives the **artificial** zenith sky brightness `B_art` in mcd/m².
2. A fixed natural sky brightness of 0.171 mcd/m² (equivalent to 22.00 mag/arcsec²) is added: `B = B_art + 0.171`.
3. The brightness is converted to a sky-quality-meter value in mag/arcsec²:
   $$\mathrm{SQM} \;=\; -2.5\,\log_{10}\!\left(\frac{B}{1.08\times10^{8}\ \mathrm{mcd/m^2}}\right).$$
4. The sky quality is converted to a naked-eye limiting magnitude with an empirical relation (as used, for example, in the documentation of Unihedron sky quality meters):
   $$\mathrm{NELM} \;=\; 7.93 \;-\; 5\,\log_{10}\!\left(10^{\,4.316-\mathrm{SQM}/5}+1\right).$$

The NELM formula flattens at dark skies: going from `B_art = 0` to `B_art = 0.03 mcd/m²` (about 16 % more light) changes the limiting magnitude by only about 0.07 mag. The Bortle number printed in this mode is derived from SQM using the commonly quoted SQM ranges of the Bortle classes and is for display only.

### 9.4 Moon and twilight

* **Moon:** the illuminated fraction is `(1 − cos ε)/2`, with `ε` the moon–sun elongation, giving the phase angle `α = 180° − ε`. The moon's sky brightness follows Krisciunas & Schaefer (1991): the moon's brightness `m = −12.73 + 0.026|α| + 4·10⁻⁹ α⁴` (the last term is the opposition surge, so a full moon is ~11× brighter than a half moon), a scattering function of the moon–sky separation `ρ`, and extinction along both the moon's and the sky's line of sight (k = 0.20). For the moon's line of sight the Kasten & Young (1989) airmass is used instead of K&S's own formula, which saturates at airmass 5 near the horizon and would make the moon's effect vanish abruptly at moonset. The sky point is 50° up, opposite the moon in azimuth, so `ρ = 180° − (h_moon + 50°)`. The moonlight is added to the moonless sky brightness (World Atlas SQM, or the SQM matching the Bortle class), and the loss is `NELM(moonless) − NELM(moonlit)` from the same SQM→NELM formula as above. The same moon therefore costs more at a dark site than in a city: a half moon 35° up costs about 0.55 mag at SQM 21.8 but 0.1 mag at SQM 19; a full moon about 2.0 and 0.7 mag.
* **Twilight:** the loss is `0.04 (h_sun + 18°)²` magnitudes for a sun altitude `h_sun` above −18° (astronomical twilight) and zero below. At −12° this is 1.4 mag, at −6° 5.8 mag, so the rate is effectively zero once the sky is bright. Also an approximation of the author's.

### 9.5 Uncertainty: the Monte Carlo

For each time step the program draws `N` (default 20 000 for a single time, 5 000 per time step in plots) random triples of ZHR, `r` and `L_m` from independent normal distributions centred on the model values, with widths `σ_ZHR = 15 %` (relative), `σ_r = 0.05` and `σ_Lm = 0.25` mag, and evaluates HR for each. The reported value is the median and the band is the 16th–84th percentile (about ±1σ for a symmetric distribution; the distribution of HR is skewed because `L_m` enters as an exponent). Expected counts in an observing session of `T` minutes are drawn from a Poisson distribution with mean `HR·T/60`; in plots a Gamma distribution with the same mean and variance is used instead so the curves do not look stair-stepped. The same random numbers are reused for every time step ("common random numbers"), so the curves are smooth rather than jagged.

### 9.6 Sporadic sources

Sporadic meteors do not belong to a named shower. They come from a few broad sources whose positions are fixed relative to the Sun (Jones & Brown 1993; NASA Meteoroid Environment Office). The program uses four: the north and south apex (ecliptic longitude 90° ahead of the Sun, latitude ±16°, 11 each, `r = 2.9`; the combined 22 is the IMO annual average from Rendtel's visual sporadic-rate analysis, split 50/50 by assumption), the antihelion source (165° ahead of the Sun, 3 per hour, `r = 3.0`), and the helion source (15° ahead of the Sun, 2 per hour, `r = 3.0`, included mainly for completeness). Each is treated like a radiant that moves with the Sun and enters the rate through the same formula, with constant ZHR.

---

### 9.7 Uncertainty of the ZHR curve itself

The ZHR curve of a shower is a forecast, and its peak can come earlier or later and be higher or lower than the most likely curve. The program shows this uncertainty, but **does not fold it into the rate**: the rate and its blue band are always computed for the most likely curve, and the orange band and bar tell you how far that curve may be off.

Two things are shown separately, because they answer different questions:

* **How high and how wide?** The orange band is the 16th–84th percentile of many curves drawn with the time of the peak held fixed. For each curve the slopes `B` of the main component are multiplied by a factor drawn from a normal distribution with mean 1 and width `sigma_b_rel`, and its amplitude by the same factor times a log-normal factor `exp(N(0, sigma_ln_zhr))`. The height thus follows the slope, so that a narrower peak is also higher: what varies independently is the total activity, height/width. Broad components are kept fixed. In "what is up tonight?" mode the band is for the sum of all showers and the sporadic sources, with every shower drawn independently.
* **When?** The horizontal bar at the peak spans `lambda_max ± sigma_lambda`, converted to time (1° of solar longitude ≈ 1.015 days). For a normal distribution this is the 16th–84th percentile.

Why not one band that also lets the peak move? Because a band drawn time by time over a moving peak never reaches the height of the peak: at any given moment most of the drawn curves have their peak somewhere else and stand lower on its flank. Such a band looks as if the most likely curve were an upper limit, which it is not. For a sharp shower such as the Quadrantids the effect is large: shifting the peak by 0.1° (about 2½ hours) almost halves the ZHR.

The defaults, used for every shower unless a better value is given, are the **author's own estimates, not derived from data**:

| Key | Default | Where it comes from |
|---|---|---|
| `sigma_lambda` | 0.10° | The IMO 2027 calendar's stated timing uncertainty for the Quadrantids (about 2.5 hours), used as a generic value. |
| `sigma_b_rel` | 0.20 | Jenniskens (1994): B = 2.5 ± 0.5 for the Quadrantids, used as a generic relative value. |
| `sigma_ln_zhr` | 0.30 | Chosen so that IMO's statement that the Quadrantid ZHR varies "between about 60 and 200" around 80 puts 60 at −1σ; 200 is then +3σ. Read as ±1σ, the same range would instead mean a centre of √(60·200) ≈ 110 and σ ≈ 0.6. |

They are set in `DEFAULT_ZHR_UNCERTAINTY` at the top of the program, and any shower can override them, either in `SHOWERS` or in a predictions file.

### 9.8 Yearly predictions

Many showers do not peak at exactly the same solar longitude every year, and the IMO publishes a calendar each year with the expected peak times, the ZHR to expect and notes on the moon and possible outbursts. The program can use such numbers for a given year without changing the built-in table: put them in `predictions/<year>.json` next to the program, for example

```json
{
  "source": "IMO Meteor Shower Calendar 2027",
  "url": "https://www.imo.net/files/data/calendar/cal2027.pdf",
  "showers": {
    "quadrantids": {"lambda_max": 283.15, "zhr_peak": 80, "sigma_lambda": 0.10,
                    "note": "Max 2027 Jan 4, 03h25m UT, uncertainty about 2.5 h"}
  }
}
```

Recognised keys per shower are `lambda_max` (J2000, degrees; moves the peak of the main component), `zhr_peak` (the total peak ZHR, as with `--zhr-peak`), `b_rise`, `b_decline`, `r` and the three `sigma_` keys of [section 9.7](#97-uncertainty-of-the-zhr-curve-itself); `note` and `url` are for people and are ignored. Anything not given keeps its built-in value. The year used is the year of the shower's peak nearest the chosen time (or the middle of the plot window), so a run for the Quadrantids on 31 December 2026 uses the 2027 file. `--predictions FILE` uses another file and `--predictions none` none. The file is filled in by hand from the calendar: it changes format from year to year and is published as a PDF only, so reading it automatically would be fragile.

Note that a newer prediction is not automatically a better one: for the 2027 Quadrantids, IMO itself notes that video data from 2020–2022 suggest the peak may come slightly before its reference time, closer to the value in the built-in table.

## 10. Roadmap

Ideas and known loose ends, in no particular order:

- A seasonal variation of the sporadic background, and toroidal sources if a reliable model appears.
- A better field-of-view treatment (effective-field `F`, gaze direction) if a firmly sourced model can be found.
- A consistent limiting-magnitude scale for the Bortle table and the World Atlas at the dark end.
- A graphical interface so the tool can be used from a web browser.
- Fill in `predictions/<year>.json` for every major shower from each year's IMO calendar, with the calendar's own timing uncertainties where it gives them.
- Find out why the program puts the 2027 Quadrantid maximum (solar longitude 283.15°) at 03:39 UT, 14 minutes after the IMO calendar's 03:25 UT. Both should be J2000; the difference is small compared with the uncertainty of the time, but should be understood.
- Remove the unused `--observed` option, and correct the "peak ZHR" label in the ZHR line of the report: it shows the amplitude of the main component only, not the peak of the summed curve (this is also the number that appears with `--zhr-peak`).

Suggestions and bug reports are welcome as GitHub issues.

---

## 11. Testing and validation status

* `test_all_showers.py` runs every built-in shower at its time of maximum from a dark site and checks that the code path works (no errors, finite numbers, the peak ZHR of the curve matches the table), that the English output contains no Danish text and that `--language dansk` works too; `--plot` adds a coarse plot run for every shower. All 51 showers pass.
* The code paths of the World Atlas lookup were tested, including coordinates outside the raster and invalid data values, and with a synthetic raster. `sanity_check_worldatlas.py` is a stand-alone script that prints raster value, SQM, limiting magnitude and Bortle number at chosen places, so you can check your own raster.
* **What has not been validated:** the numbers themselves. The program checks that published parameters are used consistently, not that they are right or that the rates agree with large sets of observations. The moon and twilight terms are not calibrated against data.

Run the test with

```bash
python test_all_showers.py          # add --plot for plot runs as well
```

---

## 12. Repository contents

| File | Purpose |
|---|---|
| `meteor_true_rate.py` | The program (command line and importable module). Shower data, with sources, are at the top of the file. |
| `test_all_showers.py` | Smoke test of every built-in shower. |
| `sanity_check_worldatlas.py` | Stand-alone check of the World Atlas raster lookup and the conversion to limiting magnitude. |
| `plot_perseid_components.py` | Helper script for the Perseid two-component profile. |
| `requirements.txt` | Python packages. `rasterio` is only needed for `--worldatlas`, and `timezonefinder` only for automatic local time zones. |
| `predictions/` | Yearly predictions, one JSON file per year (`2027.json` holds the 2027 Quadrantids from the IMO calendar), see [section 9.8](#98-yearly-predictions). |
| `docs/` | Figures used in this README. |

---

## 13. References

**Observing relation and counting**

* International Meteor Organization (IMO), *Handbook for Visual Meteor Observers* (ed. J. Rendtel & R. Arlt), <https://www.imo.net/>: ZHR relation, radiant-altitude correction, `F`, recommendations on the field of view.

**Activity profiles and shower parameters**

* Jenniskens, P. (1994), *Meteor stream activity I. The annual streams*, Astronomy & Astrophysics **287**, 990–1013 (Tables 3a–3c).
* Vida, D. et al. (2021), MNRAS **506**, 5046, and (2022), MNRAS **515**, 2322; and the Global Meteor Network / NASA MEO operational shower table (<https://globalmeteornetwork.org/flux/>, CC BY 4.0).
* Egal, A., Brown, P., Rendtel, J., Campbell-Brown, M., Wiegert, P. (2020), A&A **640**, A58 (arXiv:2006.08576).
* Moorhead, A. V. et al. (2019), arXiv:1910.10729 (Perseid profile cross-check).
* Jenniskens, P. et al. (1998), MNRAS **301**, 941 (Perseid filament/nodal blanket; *not* used, mentioned in the code to avoid confusion).
* IMO *Meteor Shower Calendar* 2026 (J. Rendtel, ed.), including the notes by Maslov on 2026 Perseid activity.

**Sporadic background**

* Jones, J. & Brown, P. (1993) and the NASA Meteoroid Environment Office summary <https://www.nasa.gov/meteoroid-environment-office/sporadic-meteoroid-environment/>.
* Rendtel, J., *Visual Sporadic Meteor Rates* (IMO/VMDB analysis).
* Younger, J. P. et al. (2011), MNRAS **412**, 2033 (toroidal sources not yet properly modelled).

**Sky brightness**

* Falchi, F. et al. (2016), *The new world atlas of artificial night sky brightness*, Science Advances **2**, e1600377; data: <https://doi.org/10.5880/GFZ.1.4.2016.001>.
* Unihedron sky quality meter documentation for the SQM → limiting-magnitude relation.

**Detection of meteors away from the line of sight (not implemented)**

* arXiv:2405.07874, detection probability as a function of offset from the line of sight.

(Please open an issue if you spot an incorrect or incomplete citation.)

---

## 14. License, data licenses and how to cite

The code is released under the [MIT License](LICENSE).

The World Atlas of Artificial Night Sky Brightness (Falchi et al. 2016) and the Global Meteor Network shower table are data sets with their own licenses and terms (the GMN table is CC BY 4.0). They are **not** distributed in this repository; please follow the licenses on their web pages and acknowledge the authors if you use results based on them.

If you use this program in a publication or a public forecast, please cite this repository (author and URL: <https://github.com/anisotropela/meteor-true-rate>) together with the original sources of the relation and the shower profiles listed above.

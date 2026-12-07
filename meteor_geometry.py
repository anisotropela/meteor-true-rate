#!/usr/bin/env python3
"""Geometry figure for a meteor shower: Earth's orbit, the meteoroid stream,
Earth's velocity (apex) and the radiant, from real orbital elements.

Two modes
---------
1) Static figure (PNG + SVG + PDF), seen from a chosen viewing direction:
       python meteor_geometry.py geminids
       python meteor_geometry.py geminids --elev 20 --azim -10
       python meteor_geometry.py --all
   --elev : height of the viewer above Earth's orbital plane (deg).
            90 = straight from above, 0 = edge-on. Lower = more tilted.
   --azim : viewer's direction in the ecliptic (deg), same convention as
            matplotlib's 3D view_init (ecliptic longitude of the viewer).

2) Interactive 3D window to find a good viewing direction:
       python meteor_geometry.py geminids --interactive
   Drag with the mouse to rotate. The current --elev/--azim is shown in the
   window title and printed to the terminal when you release the mouse.
   Scroll (or +/-) to zoom. Press "s" to save the static figure(s) with
   the current view and zoom.
       python meteor_geometry.py --all --interactive      (all streams in one window)

Options for both modes:
   --planets venus mars | --planets all     planet orbits (Earth is always drawn)
   --extent 6                               half-width of the view in AU

The radiant is computed (not looked up) as the direction opposite to the
meteoroids' velocity relative to Earth, v_rel = v_meteoroid - v_Earth.
At the place where the stream comes closest to Earth's orbit, it agrees with
the observed radiants to within ~3 deg for all showers included here.

Needs: numpy, matplotlib.
"""
import argparse
import math
import sys

import numpy as np
import matplotlib

D = np.radians
GM = 29.7847 ** 2      # (km/s)^2 * AU  ->  v = sqrt(GM (2/r - 1/a)) km/s
EPS = D(23.439)        # obliquity of the ecliptic

# Orbital elements (J2000 ecliptic): q [AU], e, i, Omega, omega [deg].
# earth_lon: Earth's heliocentric longitude at shower maximum (= solar longitude + 180).
SHOWERS = {
    "geminids": dict(
        title="Geminiderne", parent="3200 Phaethon", kind="asteroide",
        q=0.1400, e=0.8899, i=22.26, Om=265.2, w=322.2,
        earth_lon=82.0, date="ca. 14. december", const="Tvillingerne",
        rmax=3.0, parent_nu=165.0, view=(25.0, -40.0),
        note="Baneelementer: 3200 Phaethon (JPL)."),
    "perseids": dict(
        title="Perseiderne", parent="109P/Swift–Tuttle", kind="komet",
        q=0.9595, e=0.9632, i=113.45, Om=139.44, w=153.00,
        earth_lon=320.0, date="ca. 12. august", const="Perseus",
        rmax=3.5, parent_nu=-60.0,
        note="Baneelementer: 109P/Swift–Tuttle. Banen fortsætter ud til 51 AU."),
    "quadrantids": dict(
        title="Kvadrantiderne", parent="2003 EH1", kind="asteroide/udslukt komet",
        q=0.977, e=0.68, i=71.5, Om=283.3, w=171.0,
        earth_lon=103.2, date="ca. 3.–4. januar", const="Bjørnevogteren",
        rmax=5.5, parent_nu=170.0,
        note="Middelbane for meteoroidestrømmen. Moderlegemet 2003 EH1 har i dag perihel ved 1,19 AU."),
    "eta-aquariids": dict(
        title="Eta Aquariderne", parent="1P/Halley", kind="komet",
        q=0.586, e=0.967, i=162.26, Om=58.42, w=111.33,
        earth_lon=225.5, date="ca. 6. maj", const="Vandmanden",
        rmax=3.5, parent_nu=-100.0,
        note="Baneelementer: 1P/Halley. Halleys nuværende bane går 0,06 AU fra Jordens bane her."),
    "orionids": dict(
        title="Orioniderne", parent="1P/Halley", kind="komet",
        q=0.586, e=0.967, i=162.26, Om=58.42, w=111.33,
        earth_lon=28.0, date="ca. 21. oktober", const="Orion",
        rmax=3.5, parent_nu=100.0,
        note="Baneelementer: 1P/Halley. Halleys nuværende bane går 0,15 AU fra Jordens bane her."),
    "lyrids": dict(
        title="Lyriderne", parent="C/1861 G1 (Thatcher)", kind="komet",
        q=0.921, e=0.983, i=79.77, Om=31.86, w=213.46,
        earth_lon=212.3, date="ca. 22. april", const="Lyren",
        rmax=3.5, parent_nu=-60.0,
        note="Baneelementer: C/1861 G1 (Thatcher), omløbstid ca. 415 år."),
}

# Planets: mean J2000 elements (Standish/JPL): a [AU], e, i, Omega, varpi (long. of perihelion) [deg]
PLANETS = {
    "mercury": ("Merkur",  0.38710, 0.20563, 7.005,  48.331,  77.456, "#9a9a9a"),
    "venus":   ("Venus",   0.72333, 0.00677, 3.395,  76.680, 131.533, "#f2d04b"),
    "earth":   ("Jorden",  1.00000, 0.01671, 0.000,   0.000, 102.937, "#7fb3ff"),
    "mars":    ("Mars",    1.52368, 0.09340, 1.850,  49.558, 336.041, "#e0533d"),
    "jupiter": ("Jupiter", 5.20260, 0.04849, 1.303, 100.464,  14.331, "#f29a3c"),
    "saturn":  ("Saturn",  9.55491, 0.05551, 2.489, 113.666,  93.057, "#c8d64a"),
    "uranus":  ("Uranus", 19.21845, 0.04630, 0.773,  74.006, 173.005, "#4fc46a"),
    "neptune": ("Neptun", 30.11039, 0.00899, 1.770, 131.784,  48.124, "#4fd6e0"),
}

# Bright stars of the radiant's constellation (J2000 RA, Dec in deg; V mag) and
# stick-figure lines (index pairs). Drawn around the radiant, north up, east left.
CONSTELLATIONS = {
    "geminids": dict(stars=[
        ("Castor", 113.65, 31.89, 1.6), ("Pollux", 116.33, 28.03, 1.1), ("", 99.43, 16.40, 1.9), # ("Alhena", 99.43, 16.40, 1.9), EDIT
        ("", 100.98, 25.13, 3.0), ("", 95.74, 22.51, 2.9), ("", 93.72, 22.51, 3.3),
        ("", 110.03, 21.98, 3.5), ("", 106.03, 20.57, 3.9), ("", 116.11, 24.40, 3.6),
        ("", 113.98, 26.90, 4.1), ("", 111.43, 27.80, 3.8), ("", 107.78, 30.25, 4.4),
        ("", 103.20, 33.96, 3.6), ("", 101.32, 12.90, 3.4), ("", 109.52, 16.54, 3.6)],
        lines=[(0, 11), (11, 12), (11, 3), (3, 4), (4, 5), (1, 9), (9, 10), (10, 11),
               (1, 8), (1, 6), (6, 7), (7, 2), (6, 14), (14, 13)]),
    "perseids": dict(stars=[
        ("Mirfak", 51.08, 49.86, 1.8), ("Algol", 47.04, 40.96, 2.1), ("", 46.20, 53.51, 2.9),
        ("", 55.73, 47.79, 3.0), ("", 59.46, 40.01, 2.9), ("", 58.53, 31.88, 2.9),
        ("", 42.67, 55.90, 3.8), ("", 46.29, 38.84, 3.4), ("", 47.37, 44.86, 3.8),
        ("", 56.08, 32.29, 3.8), ("", 56.30, 42.58, 3.8), ("", 43.56, 52.76, 3.9)],
        lines=[(6, 11), (11, 2), (2, 0), (0, 3), (3, 10), (10, 4), (4, 5), (5, 9),
               (0, 8), (8, 1), (1, 7)]),
    "quadrantids": dict(stars=[
        ("Arcturus", 213.92, 19.18, 0.0), ("Izar", 221.25, 27.07, 2.4), ("", 218.02, 38.31, 3.0),
        ("", 228.88, 33.31, 3.5), ("", 225.49, 40.39, 3.5), ("", 217.96, 30.37, 3.6),
        ("", 208.67, 18.40, 2.7), ("", 220.29, 13.73, 3.8)],
        lines=[(0, 1), (1, 3), (3, 4), (4, 2), (2, 5), (5, 0), (0, 6), (0, 7)]),
    "eta-aquariids": dict(stars=[
        ("Sadalmelik", 331.45, -0.32, 2.9), ("Sadalsuud", 322.89, -5.57, 2.9), ("", 335.41, -1.39, 3.8),
        ("", 337.21, -0.02, 3.6), ("η", 338.84, -0.12, 4.0), ("", 336.32, 1.38, 4.6),
        ("Skat", 343.66, -15.82, 3.3), ("", 343.15, -7.58, 3.7), ("", 334.21, -7.78, 4.2)],
        lines=[(1, 0), (0, 2), (2, 3), (3, 4), (3, 5), (0, 8), (8, 7), (7, 6)]),
    "orionids": dict(stars=[
        ("Betelgeuse", 88.79, 7.41, 0.5), ("Rigel", 78.63, -8.20, 0.1), ("Bellatrix", 81.28, 6.35, 1.6),
        ("", 86.94, -9.67, 2.1), ("", 85.19, -1.94, 1.8), ("", 84.05, -1.20, 1.7),
        ("", 83.00, -0.30, 2.2), ("", 83.78, 9.93, 3.4), ("Alhena", 99.43, 16.40, 1.9)],
        lines=[(0, 2), (0, 4), (2, 6), (4, 5), (5, 6), (4, 3), (6, 1), (0, 7), (7, 2)]),
    "lyrids": dict(stars=[
        ("Vega", 279.23, 38.78, 0.0), ("", 281.08, 39.67, 4.7), ("", 281.19, 37.61, 4.4),
        ("", 283.63, 36.90, 4.3), ("", 284.74, 32.69, 3.2), ("", 282.52, 33.36, 3.5)],
        lines=[(0, 1), (0, 2), (1, 2), (2, 3), (3, 4), (4, 5), (5, 2)]),
}


def gnomonic(ra, dec, ra0, dec0):
    """Tangent-plane offsets (deg) of (ra, dec) from (ra0, dec0); x positive to the EAST."""
    a, d, a0, d0 = map(D, (ra, dec, ra0, dec0))
    c = math.sin(d0) * math.sin(d) + math.cos(d0) * math.cos(d) * math.cos(a - a0)
    x = math.cos(d) * math.sin(a - a0) / c
    y = (math.cos(d0) * math.sin(d) - math.sin(d0) * math.cos(d) * math.cos(a - a0)) / c
    return math.degrees(x), math.degrees(y)


# colours for streams when several showers share one interactive window
STREAM_COLS = ["#e3b25f", "#ff86b0", "#c9a0ff", "#f0f0f0", "#ff9e7a", "#b0e0ff"]


def parse_planets(lst):
    if not lst:
        return []
    if "all" in lst:
        return [p for p in PLANETS if p != "earth"]
    return [p for p in lst if p != "earth"]  # Earth's orbit is always drawn


def planet_orbit(key, n=500):
    _, a, e, i, Om, varpi, _ = PLANETS[key]
    el = dict(q=a * (1 - e), e=e, i=i, Om=Om, w=varpi - Om)
    return np.array([orbit_pos(el, nu)[0] for nu in np.linspace(-180, 180, n)])


def effective_rmax(el, planets):
    r = el["rmax"]
    if planets:
        r = max(r, 1.15 * max(PLANETS[p][1] * (1 + PLANETS[p][2]) for p in planets))
    return r


COL = dict(bg="#0d1526", earth="#7fb3ff", stream="#e3b25f", dust="#ffd89a",
         # text="#e6f0ff", muted="#8a9ab3", sun="#ffd36b", rel="#ffffff")
           text="#e6f0ff", muted="#8a9ab3", sun="#FFEB6B", rel="#ffffff") # EDIT


# ---------------------------------------------------------------- orbits
def semi_major(el):
    return el["q"] / (1 - el["e"])


def orbit_pos(el, nu_deg):
    q, e = el["q"], el["e"]
    nu = D(nu_deg)
    r = q * (1 + e) / (1 + e * np.cos(nu))
    u = D(el["w"]) + nu
    Om, i = D(el["Om"]), D(el["i"])
    x = r * (np.cos(Om) * np.cos(u) - np.sin(Om) * np.sin(u) * np.cos(i))
    y = r * (np.sin(Om) * np.cos(u) + np.cos(Om) * np.sin(u) * np.cos(i))
    z = r * np.sin(u) * np.sin(i)
    return np.array([x, y, z]), r


def orbit_vel(el, nu_deg):
    p0, r = orbit_pos(el, nu_deg - 1e-4)
    p1, _ = orbit_pos(el, nu_deg + 1e-4)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    return d * math.sqrt(GM * (2 / r - 1 / semi_major(el)))


def nu_from_mean_anomaly(e, M_deg):
    M = D(M_deg)
    E = M
    for _ in range(60):
        E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
    return math.degrees(2 * math.atan2(math.sqrt(1 + e) * math.sin(E / 2),
                                       math.sqrt(1 - e) * math.cos(E / 2)))


def geometry(el):
    """Point of the stream orbit closest to Earth's orbit near the expected
    longitude; Earth's position/velocity there; radiant and apex."""
    best = None
    for nu in np.arange(-179.95, 179.95, 0.01):
        p, _ = orbit_pos(el, nu)
        lon = math.degrees(math.atan2(p[1], p[0])) % 360
        if abs((lon - el["earth_lon"] + 180) % 360 - 180) > 25:
            continue
        d = math.hypot(math.hypot(p[0], p[1]) - 1, p[2])
        if best is None or d < best[0]:
            best = (d, nu, lon)
    dmin, nu_x, LE = best
    pE = np.array([math.cos(D(LE)), math.sin(D(LE)), 0.0])
    vE = 29.78 * np.array([-math.sin(D(LE)), math.cos(D(LE)), 0.0])
    vM = orbit_vel(el, nu_x)
    vrel = vM - vE
    rad = -vrel / np.linalg.norm(vrel)
    apex = vE / np.linalg.norm(vE)
    x, y, z = rad
    ye, ze = y * math.cos(EPS) - z * math.sin(EPS), y * math.sin(EPS) + z * math.cos(EPS)
    return dict(nu_x=nu_x, dmin=dmin, LE=LE, pE=pE, vE=vE, vM=vM, vrel=vrel,
                rad=rad, apex=apex,
                ang_apex_rad=math.degrees(math.acos(np.clip(rad @ apex, -1, 1))),
                ang_vM_vE=math.degrees(math.acos(np.clip(vM @ vE / np.linalg.norm(vM) / 29.78, -1, 1))),
                ra=math.degrees(math.atan2(ye, x)) % 360, dec=math.degrees(math.asin(ze)))


def default_view(el, g):
    """Per-shower view if given, else: 25 deg up, Earth seen at the back-right."""
    return el.get("view", (25.0, (g["LE"] - 120.0 + 180) % 360 - 180))


# ------------------------------------------------------------ projection
def projector(elev, azim):
    """Orthographic projection identical (up to scale) to matplotlib's 3D view."""
    e, a = D(elev), D(azim)
    xh = np.array([-math.sin(a), math.cos(a), 0.0])
    yh = np.array([-math.sin(e) * math.cos(a), -math.sin(e) * math.sin(a), math.cos(e)])
    def proj(p):
        p = np.asarray(p)
        return np.array([p @ xh, p @ yh])
    return proj


# -------------------------------------------------------- static figure
def render(name, elev=None, azim=None, inset=True, out=None, seed=3, show=False,
           planets=(), extent=None):
    if not show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patheffects as pe
    from matplotlib.patches import Polygon, FancyArrowPatch, Circle

    el = SHOWERS[name]
    g = geometry(el)
    dv = default_view(el, g)
    elev = dv[0] if elev is None else elev
    azim = dv[1] if azim is None else azim
    P = projector(elev, azim)
    rng = np.random.default_rng(seed)
    halo = [pe.withStroke(linewidth=3.5, foreground=COL["bg"])]
    planets = parse_planets(planets)
    rmax = effective_rmax(el, planets)

    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "path"})
    fig = plt.figure(figsize=(14, 9), facecolor=COL["bg"])
    ax = fig.add_axes([0.0, 0.07, 0.72 if inset else 1.0, 0.82])
    ax.set_facecolor(COL["bg"])
    ax.set_aspect("equal")
    ax.axis("off")

    def T(xy, s, **kw):
        kw.setdefault("color", COL["text"])
        kw.setdefault("fontsize", 13)
        t = ax.annotate(s, xy, **kw)
        t.set_path_effects(halo)
        return t

    # Earth's orbit (filled plane)
    th = np.linspace(0, 2 * np.pi, 400)
    ring = np.array([P((math.cos(t), math.sin(t), 0)) for t in th])
    ax.add_patch(Polygon(ring, closed=True, facecolor="#3a6ea5", alpha=0.12, edgecolor="none", zorder=1))
    ax.plot(ring[:, 0], ring[:, 1], color=COL["earth"], lw=1.8, zorder=2)
    prings = []
    for pk in planets:
        o = np.array([P(p) for p in planet_orbit(pk)])
        prings.append(o)
        ax.plot(o[:, 0], o[:, 1], color=PLANETS[pk][6], lw=1.2, alpha=0.9, zorder=2)
        k = int(np.argmax(o[:, 1]))
        T(o[k], PLANETS[pk][0], xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
          fontsize=10, color=PLANETS[pk][6])

    # stream orbit, solid above / dashed below the ecliptic, clipped at rmax
    nus = np.linspace(-179.9, 179.9, 6000)
    segs, cur, cur_up = [], [], None
    for nu in nus:
        p, r = orbit_pos(el, nu)
        if r > rmax:
            if cur:
                segs.append((cur_up, cur))
            cur, cur_up = [], None
            continue
        up = p[2] >= 0
        if cur_up is not None and up != cur_up:
            segs.append((cur_up, cur))
            cur = [cur[-1]]
        cur.append(P(p))
        cur_up = up
    if cur:
        segs.append((cur_up, cur))
    for up, s in segs:
        s = np.array(s)
        if len(s) > 1:
            ax.plot(s[:, 0], s[:, 1], color=COL["stream"], lw=1.8,
                    ls="-" if up else (0, (5, 4)), alpha=1 if up else 0.55, zorder=3)

    # dust
    short = semi_major(el) < 6
    pts, alph = [], []
    while len(pts) < 800:
        nu = nu_from_mean_anomaly(el["e"], rng.uniform(-180, 180)) if short else rng.uniform(-179, 179)
        p, r = orbit_pos(el, nu)
        if r > rmax:
            continue
        p = p + rng.normal(0, 0.03 * math.sqrt(r), 3)
        pts.append(P(p)); alph.append(0.85 if p[2] >= 0 else 0.35)
    pts = np.array(pts)
    ax.scatter(pts[:, 0], pts[:, 1], s=rng.choice([1.5, 2.5, 4], len(pts)), c=COL["dust"],
               alpha=np.array(alph), linewidths=0, zorder=3)

    # direction chevrons: 3 points spread over the visible arc
    vis = [nu for nu in np.linspace(-179, 179, 720) if orbit_pos(el, nu)[1] < 0.85 * rmax]
    for nu in [vis[int(f * (len(vis) - 1))] for f in (0.2, 0.5, 0.8)]:
        a0, a1 = P(orbit_pos(el, nu)[0]), P(orbit_pos(el, nu + 1.5)[0])
        ax.add_patch(FancyArrowPatch(a0, a1, arrowstyle="-|>", mutation_scale=16,
                                     color=COL["stream"], lw=0, zorder=4))

    # Sun
    s0 = P((0, 0, 0))
    sz = max(1.0, math.sqrt(max([np.ptp(o[:, 0]) for o in prings] + [np.ptp(ring[:, 0])]) / 2.0) / 2.5)
    for rr, aa in ((0.16, 0.10), (0.11, 0.2), (0.07, 0.5)):
      # ax.add_patch(Circle(s0, rr * sz, color="#ffb84a", alpha=aa, lw=0, zorder=5))
        ax.add_patch(Circle(s0, rr * sz, color=COL["sun"], alpha=aa, lw=0, zorder=5))
  # ax.add_patch(Circle(s0, 0.045 * sz, color="#fff3b0", zorder=6))
    ax.add_patch(Circle(s0, 0.045 * sz, color=COL["sun"], zorder=6))
  # T(s0, "Solen", xytext=(0, 18), textcoords="offset points", ha="center", color=COL["sun"]) # EDIT
    T(s0, "Solen", xytext=(35, -20), textcoords="offset points", ha="center", color=COL["sun"])

    # parent body
    pp, _ = orbit_pos(el, el["parent_nu"])
    p2 = P(pp)
    if "komet" in el["kind"] and "asteroide" not in el["kind"]:
        d = P(pp * 1.25) - p2
        d /= np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        sp_ = np.ptp(ring[:, 0])
        tail = np.array([p2, p2 + 0.14 * sp_ * d + 0.025 * sp_ * n, p2 + 0.14 * sp_ * d - 0.025 * sp_ * n])
        ax.add_patch(Polygon(tail, closed=True, color="#cfe8ff", alpha=0.35, lw=0, zorder=6))
        ax.plot(*p2, "o", ms=6, color="#e8f4ff", zorder=7)
    else:
        ax.plot(*p2, marker=(6, 0, 15), ms=9, color="#b9a08a", mec="white", mew=0.6, zorder=7)
  # T(p2, f"{el['parent']}\n({el['kind']}, position kun illustrativ)", xytext=(10, 8), EDIT
    T(p2, f"{el['parent']}", xytext=(10, 8),
      textcoords="offset points", fontsize=11, color="#f2e2c4")

    # Earth, apex arrow, radiant line
    e2 = P(g["pE"])
    ap = P(g["pE"] + 0.7 * g["apex"]) # 0.5 * g["apex"]) EDIT
    ax.add_patch(FancyArrowPatch(e2, ap, arrowstyle="-|>", mutation_scale=28, # , mutation_scale=18,  EDIT
                                 color=COL["earth"], lw=2.5, zorder=8))
  # T(ap, "Jordens fart, 30 km/s\n(retningen kaldes apex)", xytext=(0, 10), # EDIT
  #   textcoords="offset points", ha="center", va="bottom", color="#9cc4ff", fontsize=12) # EDIT

    # bounds for the plot (orbit content)
    allp = np.vstack([ring, pts, s0[None], e2[None]] + prings)
    lo, hi = allp.min(0), allp.max(0)
    span = hi - lo
    lo, hi = lo - 0.12 * span, hi + 0.12 * span
    if extent:
        asp = (0.72 if inset else 1.0) * 14 / (0.82 * 9)
        lo = s0 - 0.9 * np.array([extent, extent / asp]); hi = s0 + 0.9 * np.array([extent, extent / asp])
    # radiant line: extend along projected direction until it leaves the box (keep 10% margin)
    rd = P(g["rad"])
    rlen = np.linalg.norm(rd)
    if rlen < 1e-6:
        rd, rlen = np.array([0, 1.0]), 1.0
    rd = rd / rlen
    tmax = []
    for k in range(2):
        if abs(rd[k]) > 1e-9:
            edge = hi[k] if rd[k] > 0 else lo[k]
            tmax.append((edge - e2[k]) / rd[k])
    L = max(0.6, 0.9 * min(tmax))
    U = 0.012 * float(np.max(hi - lo))      # size unit that scales with the plot
    con = CONSTELLATIONS.get(name)
    degu = 0.5 * U                          # plot units per degree on the sky
    offs = [degu * np.array([-gx, gy]) for gx, gy in
            (gnomonic(ra, de, g["ra"], g["dec"]) for _, ra, de, _ in con["stars"])] if con else []
    # push the radiant out until the constellation no longer overlaps the orbits
    for _ in range(400):
        rp = e2 + L * rd
        xy = [rp + o for o in offs] + [rp]
        bmin, bmax = np.min(xy, 0) - 2 * U, np.max(xy, 0) + 2 * U
        if extent or np.any(bmin > hi) or np.any(bmax < lo):
            break
        L *= 1.03
    ax.plot([e2[0], rp[0]], [e2[1], rp[1]], color="white", lw=1.6, ls=(0, (1, 3)), zorder=8)
  # ax.add_patch(Circle(rp, 0.9 * U, fill=False, ec="white", lw=1.4, zorder=9)) EDIT: cirkel i radianten fjernet
    # constellation around the radiant (true angular layout, north up, east left)
    cpts = [rp]
    if con:
        xy = [rp + o for o in offs]
        for i_, j_ in con["lines"]:
            ax.plot([xy[i_][0], xy[j_][0]], [xy[i_][1], xy[j_][1]], color="#8fb0d8", lw=0.9, alpha=0.55, zorder=8)
        for (nm, _, _, mag), q in zip(con["stars"], xy):
            ax.scatter(*q, s=max(4, 3.2 * (4.8 - mag) ** 1.7), c="white", lw=0, zorder=9)
            if nm:
                T(q, nm, xytext=(6, -2), textcoords="offset points", fontsize=9.5, color="#c8d8f0", va="top")
        cpts += xy
    cpts = np.array(cpts)
    top = cpts[:, 1].max()
    T((rp[0], top), f"Radianten\n(i {el['const']})", xytext=(0, 14), textcoords="offset points",
      ha="center", va="bottom", fontsize=13)
    if rlen < 0.35:
        T(rp, "(peger næsten mod/væk fra beskueren)", xytext=(0, -14), textcoords="offset points",
          ha="center", va="top", fontsize=9, color=COL["muted"])

  # ax.add_patch(Circle(e2, 0.9 * U, color="#2f7bd6", ec="#cfe6ff", lw=1.2, zorder=10)) EDIT
    ax.add_patch(Circle(e2, 0.9 * U, color="#2f7bd6", ec="limegreen", lw=1.2, zorder=10))
  # T(e2, f"Jorden, {el['date']}", xytext=(10, -16), textcoords="offset points", fontsize=13) EDIT
    T(e2, f"Jorden", xytext=(10, -16), textcoords="offset points", fontsize=13)

    # background stars over the final box
    lo2 = np.minimum(lo, cpts.min(0) - 3 * U); hi2 = np.maximum(hi, cpts.max(0) + 8 * U)
    if extent:
        # fixed field of view: half-width `extent` AU around the Sun, figure aspect kept
        asp = (0.72 if inset else 1.0) * 14 / (0.82 * 9)
        lo2 = s0 - np.array([extent, extent / asp]); hi2 = s0 + np.array([extent, extent / asp])
    ax.set_xlim(lo2[0], hi2[0]); ax.set_ylim(lo2[1], hi2[1])
    sx = rng.uniform(lo2[0], hi2[0], 200); sy = rng.uniform(lo2[1], hi2[1], 200)
    ax.scatter(sx, sy, s=rng.choice([0.5, 1, 2], 200), c="white", alpha=0.45, lw=0, zorder=0)

    # titles
    fig.text(0.03, 0.95, f"{el['title']}s støvstrøm", color="white", fontsize=24, weight="bold")
    fig.text(0.03, 0.915, "Jorden krydser støvets bane hvert år på samme sted i sin bane – og dermed på samme dato.",
             color="#b8c6dc", fontsize=13)
    fig.text(0.03, 0.045, "Banerne er beregnet ud fra de rigtige baneelementer, set skråt fra oven. "
             "Stiplet: under Jordens baneplan. " + el["note"], color=COL["muted"], fontsize=9.5)
    fig.text(0.03, 0.025, "Størrelser af Sol, Jord, moderlegeme og støvkorn er ikke i målestok. "
             "Stjernebilledet ligger i virkeligheden uendeligt langt væk.", color=COL["muted"], fontsize=9.5)
    fig.text(0.97, 0.025, f"elev={elev:.0f}°, azim={azim:.0f}°", color="#4d5d78", fontsize=8, ha="right")

    # vector inset (right-hand column)
    if inset:
        fig.text(0.745, 0.80, "Hvorfor ser de ud til\nat komme derfra?", color="white",
                 fontsize=14, weight="bold", va="top")
        ia = fig.add_axes([0.735, 0.36, 0.25, 0.38])
        ia.set_facecolor(COL["bg"]); ia.axis("off"); ia.set_aspect("equal")
        th = D(g["ang_vM_vE"])
        vm = np.linalg.norm(g["vM"])
        VE = np.array([29.78, 0.0]); VM = vm * np.array([math.cos(th), math.sin(th)])
        O = np.zeros(2)
        for a_, b_, c_ in ((O, VE, COL["earth"]), (O, VM, COL["stream"]), (VE, VM, COL["rel"])):
            ia.add_patch(FancyArrowPatch(a_, b_, arrowstyle="-|>", mutation_scale=16, color=c_, lw=2.2))
        C = (O + VE + VM) / 3
        def lab(a_, b_, s_, col):
            m_ = (a_ + b_) / 2
            n_ = m_ - C
            n_ /= np.linalg.norm(n_)
            t = ia.annotate(s_, m_, xytext=(16 * n_[0], 16 * n_[1]), textcoords="offset points",
                            ha="left" if n_[0] > 0.3 else ("right" if n_[0] < -0.3 else "center"),
                            va="bottom" if n_[1] > 0.3 else ("top" if n_[1] < -0.3 else "center"),
                            color=col, fontsize=10.5)
            t.set_path_effects(halo)
        lab(O, VE, "Jordens fart\n30 km/s", "#9cc4ff")
        lab(O, VM, f"Støvets fart\nom Solen\n{vm:.0f} km/s", COL["stream"])
        lab(VE, VM, f"Støvets fart\nset fra Jorden\n{np.linalg.norm(g['vrel']):.0f} km/s", "white")
        xs = [0, VE[0], VM[0]]; ys = [0, VM[1]]
        cxm, half = (min(xs) + max(xs)) / 2, 0.5 * max(max(xs) - min(xs), max(ys)) * 1.9
        ia.set_xlim(cxm - half, cxm + half); ia.set_ylim(max(ys) / 2 - half, max(ys) / 2 + half)
        fig.text(0.745, 0.33, "Vi ser støvets fart MINUS vores\negen fart (hvid pil).\n\n"
                 "Radianten er den retning, den\nhvide pil peger fra.\n\n"
                 f"Derfor ligger radianten ca. {g['ang_apex_rad']:.0f}°\nfra apex, vores bevægelsesretning.",
                 color="#b8c6dc", fontsize=11, va="top", linespacing=1.4)

    out = out or f"{name}_geometry"
    for ext in ("png", "svg", "pdf"):
        fig.savefig(f"{out}.{ext}", dpi=200, facecolor=COL["bg"])
    print(f"{name}: wrote {out}.png/.svg/.pdf  (elev={elev:.1f}, azim={azim:.1f}); "
          f"radiant RA {g['ra']:.0f}°, Dec {g['dec']:+.0f}°, v_rel {np.linalg.norm(g['vrel']):.1f} km/s, "
          f"apex–radiant {g['ang_apex_rad']:.0f}°, stream–Earth-orbit distance {g['dmin']:.3f} AU")
    if not show:
        plt.close(fig)
    return fig


# ---------------------------------------------------------- interactive
def interactive(names, elev=None, azim=None, inset=True, planets=(), dust=True, extent=None, seed=3):
    """Rotatable 3D view of one or more showers. Scroll (or +/-) to zoom."""
    import matplotlib.pyplot as plt
    if isinstance(names, str):
        names = [names]
    planets = parse_planets(planets)
    rng = np.random.default_rng(seed)
    first = SHOWERS[names[0]]
    g0 = geometry(first)
    dv = default_view(first, g0)
    elev = dv[0] if elev is None else elev
    azim = dv[1] if azim is None else azim

    fig = plt.figure(figsize=(10, 9), facecolor=COL["bg"])
    ax = fig.add_subplot(projection="3d", proj_type="ortho", facecolor=COL["bg"])
    th = np.linspace(0, 2 * np.pi, 300)
    ax.plot(np.cos(th), np.sin(th), 0 * th, color=COL["earth"], lw=1.6, axlim_clip=True)
    ax.text(0, 1.05, 0, "Jorden", color=COL["earth"], fontsize=9)
    for pk in planets:
        o = planet_orbit(pk)
        ax.plot(*o.T, color=PLANETS[pk][6], lw=1.1, axlim_clip=True)
        k = int(np.argmax(o[:, 1]))
        ax.text(*o[k], PLANETS[pk][0], color=PLANETS[pk][6], fontsize=9)
    ax.scatter([0], [0], [0], s=120, color=COL["sun"], axlim_clip=True)

    rmax_all = 0
    for n_i, name in enumerate(names):
        el = SHOWERS[name]
        g = geometry(el)
        col = COL["stream"] if len(names) == 1 else STREAM_COLS[n_i % len(STREAM_COLS)]
        rmax = effective_rmax(el, planets)
        rmax_all = max(rmax_all, rmax)
        nus = np.linspace(-179.95, 179.95, 6000)
        Pp = np.array([orbit_pos(el, nu)[0] for nu in nus])
        Pp[np.linalg.norm(Pp, axis=1) > rmax] = np.nan
        up = Pp[:, 2] >= 0
        Pu, Pd = Pp.copy(), Pp.copy()
        Pu[~up] = np.nan; Pd[up] = np.nan
        ax.plot(*Pu.T, color=col, lw=1.5, label=el["title"] if len(names) > 1 else None, axlim_clip=True)
        ax.plot(*Pd.T, color=col, lw=1.2, ls="--", alpha=0.6, axlim_clip=True)
        if dust:
            short = semi_major(el) < 6
            pts = []
            while len(pts) < 700:
                nu = nu_from_mean_anomaly(el["e"], rng.uniform(-180, 180)) if short else rng.uniform(-179, 179)
                p, r = orbit_pos(el, nu)
                if r <= rmax:
                    pts.append(p + rng.normal(0, 0.03 * math.sqrt(r), 3))
            pts = np.array(pts)
            ax.scatter(*pts.T, s=1.5, color=col, alpha=0.6, depthshade=False, linewidths=0, axlim_clip=True)
        pE = g["pE"]
        ax.scatter(*pE, s=40, color="#2f7bd6", axlim_clip=True)
        ax.quiver(*pE, *(0.5 * g["apex"]), color=COL["earth"], lw=2)
        ax.quiver(*pE, *(2.0 * g["rad"]), color=col, lw=1.0, linestyle=":", arrow_length_ratio=0.05)
        ax.text(*(pE + 2.1 * g["rad"]), f"radiant ({el['title']})" if len(names) > 1 else "radiant",
                color=col, fontsize=9)
        pp, _ = orbit_pos(el, el["parent_nu"])
        if np.linalg.norm(pp) <= rmax:
            ax.scatter(*pp, s=25, color="#e8f4ff", axlim_clip=True)

    for rr in (0.5, 1.5, 2.0, 2.5):
        ax.plot(rr * np.cos(th), rr * np.sin(th), 0 * th, color="#33415c", lw=0.6, axlim_clip=True)
    if len(names) > 1:
        leg = ax.legend(loc="upper left", facecolor=COL["bg"], edgecolor="#3b4d6e", fontsize=9)
        for t in leg.get_texts():
            t.set_color("white")

    state = {"lim": extent if extent else rmax_all}

    def apply_lim():
        L = state["lim"]
        ax.set_xlim(-L, L); ax.set_ylim(-L, L); ax.set_zlim(-L, L)

    apply_lim()
    ax.set_box_aspect((1, 1, 1))
    ax.set_axis_off()
    ax.view_init(elev, azim)
    label = names[0] if len(names) == 1 else "--all"
    pl_arg = (" --planets " + " ".join(planets)) if planets else ""

    def status():
        return (f"--elev {ax.elev:.0f} --azim {ax.azim:.0f}   udsnit ±{state['lim']:.2g} AU\n"
                "træk: drej  ·  scroll eller +/-: zoom  ·  s: gem figur(er)")

    ax.set_title(status(), color="white", fontsize=10)

    def refresh():
        ax.set_title(status(), color="white", fontsize=10)
        fig.canvas.draw_idle()

    def on_release(_):
        refresh()
        print(f"python meteor_geometry.py {label} --elev {ax.elev:.0f} --azim {ax.azim:.0f}"
              f" --extent {state['lim']:.2g}{pl_arg}", flush=True)

    def zoom(f):
        state["lim"] *= f
        apply_lim()
        refresh()

    def on_scroll(ev):
        zoom(0.85 if ev.button == "up" else 1 / 0.85)

    def on_key(ev):
        if ev.key in ("+", "="):
            zoom(0.85)
        elif ev.key == "-":
            zoom(1 / 0.85)
        elif ev.key == "s":
            for n in names:
                render(n, elev=ax.elev, azim=ax.azim, inset=inset, show=True,
                       planets=planets, extent=state["lim"])
            plt.figure(fig.number)

    fig.canvas.mpl_connect("button_release_event", on_release)
    fig.canvas.mpl_connect("scroll_event", on_scroll)
    fig.canvas.mpl_connect("key_press_event", on_key)
    print("Træk for at dreje, scroll (eller +/-) for at zoome, 's' gemmer den statiske figur.")
    plt.show()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("shower", nargs="?", choices=sorted(SHOWERS))
    p.add_argument("--all", action="store_true",
                   help="all showers: one static figure each, or one shared 3D window with --interactive")
    p.add_argument("--elev", type=float, help="viewer elevation above Earth's orbital plane (deg)")
    p.add_argument("--azim", type=float, help="viewer azimuth in the ecliptic (deg)")
    p.add_argument("--extent", type=float, help="half-width of the field of view around the Sun (AU)")
    p.add_argument("--planets", nargs="+", choices=list(PLANETS) + ["all"], default=[],
                   help="planet orbits to draw, e.g. --planets venus mars, or --planets all")
    p.add_argument("--interactive", action="store_true", help="open a rotatable, zoomable 3D view")
    p.add_argument("--no-dust", action="store_true", help="no dust particles in the 3D view")
    p.add_argument("--no-inset", action="store_true", help="leave out the velocity-vector box")
    p.add_argument("--out", help="output file name without extension")
    a = p.parse_args()
    if not a.all and a.shower is None:
        p.error("give a shower name or --all")
    names = list(SHOWERS) if a.all else [a.shower]
    if a.interactive:
        interactive(names, a.elev, a.azim, inset=not a.no_inset, planets=a.planets,
                    dust=not a.no_dust, extent=a.extent)
    else:
        for n in names:
            render(n, a.elev, a.azim, inset=not a.no_inset, out=None if a.all else a.out,
                   planets=a.planets, extent=a.extent)


if __name__ == "__main__":
    main()

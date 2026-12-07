#!/usr/bin/env python3
"""
plot_perseid_components.py

Sanity-check plot: viser de to fittede Perseid-komponenter hver for sig
samt deres sum, til sammenligning med Stellar Discovery / NASA MEO-graferne.

NB om navngivning: "Perseid Filament" og "Nodal Blanket" er Jenniskens et
al. (1998)'s navne for en FORBIGAAENDE udbrudsepisode, kun observeret
1988-1996 omkring kometens 1992-perihel (ikke ventet igen foer ~2126, og
langt skarpere end komponenterne her: B~15 og B~6 mod vores 0.33 og 0.027).
Det er derfor reelt to bidrag til den almindelige, rolige aarlige Perseide-
strom, ikke en genopstaaet 1990'er-episode -- men navnene bruges her som
etiketter alene, fordi de er nemme at genkende visuelt.
"""
import numpy as np
import matplotlib.pyplot as plt

# Fittede parametre (se SHOWERS["perseids"] i meteor_true_rate.py)
SHARP = dict(t0=139.59, amp=86.3, b_rise=0.33, b_decline=0.29, label="Perseid Filament (skarp)")
BROAD = dict(t0=135.11, amp=18.0, b_rise=0.027, b_decline=0.025, label="Nodal Blanket (bred)")


def component(lam: np.ndarray, comp: dict) -> np.ndarray:
    dt = lam - comp["t0"]
    b = np.where(dt <= 0, comp["b_rise"], comp["b_decline"])
    return comp["amp"] * 10.0 ** (-b * np.abs(dt))


lam = np.linspace(120, 150, 2000)  # solar longitude, deg -- daekker ca. 15. juli til 26. august
sharp_curve = component(lam, SHARP)
broad_curve = component(lam, BROAD)
total_curve = sharp_curve + broad_curve

fig, ax = plt.subplots(figsize=(10, 5.8))
ax.plot(lam, broad_curve, color="tab:green", linestyle="--", label=BROAD["label"])
ax.plot(lam, sharp_curve, color="tab:red", linestyle="--", label=SHARP["label"])
ax.plot(lam, total_curve, color="tab:blue", linewidth=2, label="Sum (Filament + Nodal Blanket)")
ax.set_xlabel("Solar longitude (grader, J2000)")
ax.set_ylabel("ZHR")
ax.set_ylim(bottom=0)
ax.legend(loc="upper left")
ax.set_title("Perseid-komponenter: bred + skarp + sum")
fig.tight_layout()
fig.savefig("perseid_components.png", dpi=150)
print("Gemt som perseid_components.png")
plt.show()

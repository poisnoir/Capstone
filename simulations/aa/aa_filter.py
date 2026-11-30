#!/usr/bin/env python3
"""BRD-01 receiver anti-aliasing analysis (Phase 2 report §5.3).

Follows Baker, "Designing an anti-aliasing filter for ADCs in the frequency
domain", TI AAJ 2Q 2015 (SLYT626, docs/reference REF-15): fSIGNAL, fLSB, fC,
fPEAK, fS, fGBW. Prints every number the report quotes and writes
figs/fig-5-3a-frequency-map.png and figs/fig-5-3b-in-band.png.

Chain per channel: INA163 (G = 35, pen channels only) -> ADA4940-2 with
1 kOhm || 330 pF feedback (all channels) -> 20 Ohm / 470 pF / 100 pF RC ->
AD7768-4 (fMOD 8.192 MHz, wideband filter, ODR 256 kSPS).

Usage: python3 aa_filter.py   (needs numpy + matplotlib)
"""
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "figs"

# ---- component values (receiver sheet, commit 3d5c3fb) ---------------------
R_F, C_F = 1e3, 330e-12                    # ADA4940-2 feedback
R_S, C_G, C_D = 20.0, 470e-12, 100e-12      # ADC input RC per leg / differential
F_INA = 1.5e6                               # INA163 -3 dB at G = 35, read from
                                            # datasheet "Gain vs Frequency"
SR_INA, SR_ADA = 15e6, 95e6                 # V/s
GBW_ADA = 260e6                             # ADA4940-2 small-signal BW, G = 1
F_MOD, ODR = 8.192e6, 256e3
F_CHOP = F_MOD / 32
F_PASS, F_STOP = 0.4 * ODR, 0.499 * ODR     # wideband filter
F3DB_DIG = 0.433 * ODR
F_SIG_LO, F_SIG = 20e3, 34e3
VPP_FS = 2 * 4.096                          # ADC full scale, differential

f_c = 1 / (2 * math.pi * R_F * C_F)
f_rc = 1 / (2 * math.pi * 2 * R_S * (C_D + C_G / 2))


def pole(f, fc):
    return 1 / (1 + 1j * np.asarray(f) / fc)


def stages(f):
    return {"ADA4940-2 pole (482 kHz)": pole(f, f_c),
            "INA163 (≈1.5 MHz)": pole(f, F_INA),
            "ADC input RC (11.9 MHz)": pole(f, f_rc)}


def db(h):
    return 20 * np.log10(np.abs(h))


def chain(f):
    h = 1
    for v in stages(f).values():
        h = h * v
    return h


def report():
    p = print
    p("== Baker's six frequencies, BRD-01 receiver ==")
    p(f"fSIGNAL            {F_SIG/1e3:.0f} kHz (tones 20-34 kHz)")
    for name, h in stages(F_SIG).items():
        p(f"  at 34 kHz  {name:26s} {db(h)*1e3:8.2f} mdB  {-math.degrees(np.angle(h)):5.2f} deg")
    tot = chain(F_SIG)
    p(f"  at 34 kHz  {'combined':26s} {db(tot)*1e3:8.2f} mdB  {-math.degrees(np.angle(tot)):5.2f} deg")
    p(f"  at 20 kHz  combined {db(chain(F_SIG_LO))*1e3:.2f} mdB")
    for n_bits, err in ((12, 1), (16, 1), (16, 4)):
        p(f"fLSB criterion N={n_bits} err={err}: {20*math.log10((2**n_bits-err)/2**n_bits)*1e3:.3f} mdB")
    for e in (0.005,):
        p(f"fLSB on 482 kHz pole at {e*1e3:.0f} mdB: {f_c*math.sqrt(10**(e/10)-1)/1e3:.1f} kHz")
    shift = db(pole(F_SIG, 0.99 * f_c)) - db(pole(F_SIG, f_c))
    dphi = math.degrees(np.angle(pole(F_SIG, f_c)) - np.angle(pole(F_SIG, 0.99 * f_c)))
    p(f"1 % pole shift at 34 kHz: {shift*1e3:.3f} mdB, {dphi:.3f} deg")
    p(f"fC  = {f_c/1e3:.1f} kHz = {f_c/F_SIG:.1f} x fSIGNAL; datasheet anti-saturation {F_MOD/16/1e3:.0f} kHz")
    p(f"RC differential corner {f_rc/1e6:.2f} MHz")
    p(f"fPEAK INA163 (4.096 Vpp) {SR_INA/(VPP_FS/2*math.pi)/1e6:.2f} MHz; "
      f"ADA4940-2 (8.19 Vpp) {SR_ADA/(VPP_FS*math.pi)/1e6:.2f} MHz")
    p(f"fS: fMOD {F_MOD/1e6:.3f} MHz = {F_MOD/F_SIG:.0f} x fSIGNAL; ODR {ODR/1e3:.0f} kSPS, "
      f"passband {F_PASS/1e3:.1f} kHz, stop {F_STOP/1e3:.1f} kHz")
    for f, lab in ((F_STOP, "ODR/2"), (F_MOD / 16, "fMOD/16"), (F_MOD - ODR / 2, "fMOD-ODR/2"),
                   (2 * F_MOD - ODR / 2, "2fMOD-ODR/2")):
        p(f"  analog attenuation at {lab:12s} {f/1e6:7.3f} MHz: {db(chain(f)):6.1f} dB")
    for q in (0.5, 0.707):
        p(f"fGBW >= 100*Q*G*fC (Q={q}, G=2): {100*q*2*f_c/1e6:.1f} MHz vs ADA4940-2 {GBW_ADA/1e6:.0f} MHz")


# ---- figures ---------------------------------------------------------------
INK, INK2, GRID = "#1f1f1f", "#5c5c5c", "#e4e4e4"
SERIES = ["#257de0", "#f47230", "#00b894"]      # validated categorical slots 1-3
ZONE, SIGNAL = "#efefef", "#dbe9fb"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "legend.frameon": False, "savefig.dpi": 300,
})


def fig_map():
    f = np.logspace(4, math.log10(3e7), 1200)
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    # zones
    ax.axvspan(F_SIG_LO, F_SIG, color=SIGNAL, lw=0)
    ax.axvline(F_STOP, color=INK2, lw=0.8, ls=(0, (1, 2)))
    for n in (2, 4, 6, 8, 10):                      # first chop alias zones
        ax.axvspan(n * F_CHOP - F3DB_DIG, n * F_CHOP + F3DB_DIG, color=ZONE, lw=0)
    for k in (1, 2):
        ax.axvline(k * F_MOD, color=INK2, lw=0.8, ls=(0, (3, 2)))
    # curves
    for (name, h), col in zip(stages(f).items(), SERIES):
        ax.semilogx(f, db(h), color=col, lw=1.6, label=name)
    ax.semilogx(f, db(chain(f)), color=INK, lw=2.2, label="Pen channel, combined")
    # markers
    marks = [(F_SIG, "fSIGNAL\n34 kHz"), (f_c, "fC\n482 kHz"),
             (SR_INA / (VPP_FS / 2 * math.pi), "fPEAK\nINA163"),
             (F_MOD, "fMOD\n8.192 MHz"), (2 * F_MOD, "2·fMOD")]
    for x, t in marks:
        ax.annotate(t, (x, 2), xytext=(0, 0), textcoords="offset points",
                    ha="center", va="bottom", fontsize=7.5, color=INK)
    ax.text(F_STOP * 0.93, -20, "ODR/2 = 127.7 kHz:\ndigital filter\n≥105 dB above", fontsize=7.5,
            color=INK2, ha="right", va="top")
    for fx, lab in ((F_MOD - ODR / 2, "−41 dB analog\n+35 dB fMOD notch"),
                    (2 * F_MOD - ODR / 2, "−56 dB analog\n(0 dB modulator rejection)")):
        y = db(chain(fx))
        ax.plot([fx], [y], "o", ms=5, color=INK, mec="white", mew=1.2, zorder=5)
        ax.annotate(lab, (fx, y), xytext=(-8, -4), textcoords="offset points",
                    ha="right", va="top", fontsize=7.5, color=INK)
    ax.text(4.0e5, -25, "shaded: chop alias zones,\n2–10 × fCHOP ± 111 kHz",
            fontsize=7.5, color=INK2, va="top")
    ax.set_xlim(1e4, 3e7)
    ax.set_ylim(-70, 8)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Analog attenuation (dB)")
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "fig-5-3a-frequency-map.png")
    plt.close(fig)


def fig_inband():
    f = np.linspace(10e3, 40e3, 400)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 4.6), sharex=True)
    for ax in (a1, a2):
        ax.axvspan(F_SIG_LO / 1e3, F_SIG / 1e3, color=SIGNAL, lw=0)
    st = stages(f)
    names = list(st)[:2]
    for name, col in zip(names, SERIES):
        a1.plot(f / 1e3, db(st[name]) * 1e3, color=col, lw=1.6, label=name)
        a2.plot(f / 1e3, -np.degrees(np.angle(st[name])), color=col, lw=1.6, label=name)
    tot = chain(f)
    a1.plot(f / 1e3, db(tot) * 1e3, color=INK, lw=2.2, label="Pen channel, combined")
    a2.plot(f / 1e3, -np.degrees(np.angle(tot)), color=INK, lw=2.2, label="Pen channel, combined")
    a1.axhline(-5, color=INK2, lw=0.8, ls=(0, (3, 2)))
    a1.text(39.6, -5.6, "AD7768-4 passband ripple (±5 mdB)", fontsize=7.5, color=INK2, va="top", ha="right")
    a1.set_ylabel("Gain error (mdB)")
    a1.set_ylim(-32, 2)
    a2.set_ylabel("Phase lag (°)")
    a2.set_ylim(0, 7)
    a2.set_xlabel("Frequency (kHz)")
    a2.set_xlim(10, 40)
    a1.legend(loc="lower left", fontsize=8)
    a2.text(10.4, 6.6, "ADA4940-2 pole is common to all channels and cancels in Δφ;\n"
            "1 % component shift = 0.44 mdB, 0.04° at 34 kHz",
            fontsize=7.5, color=INK2, va="top")
    a1.text(27, 1.0, "tone band 20–34 kHz", ha="center", fontsize=7.5, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "fig-5-3b-in-band.png")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    report()
    fig_map()
    fig_inband()
    print("wrote", *sorted(p.name for p in OUT.glob("fig-5-3*.png")))

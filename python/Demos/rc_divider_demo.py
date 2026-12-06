# Project: Automated Analog and Neuromorphic Integrated Circuits Test Station
# Author: Kaiyuan (Sam) Kang
#
# Licensing Terms: This program is licensed under the Creative Commons
# Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0).
# You are free to share and adapt this program for noncommercial purposes,
# provided that appropriate credit is given, a link to the license is provided,
# and any modifications are indicated. Commercial use requires a separate
# license from the copyright holder. See the LICENSE file for the complete
# license terms.
#
# NO WARRANTY: BECAUSE THE PROGRAM IS LICENSED FREE OF CHARGE, THERE IS NO
# WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY APPLICABLE LAW.
# EXCEPT WHEN OTHERWISE STATED IN WRITING, THE COPYRIGHT HOLDERS AND/OR
# OTHER PARTIES PROVIDE THE PROGRAM "AS IS" WITHOUT WARRANTY OF ANY KIND,
# EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
# WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE. THE
# ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE OF THE PROGRAM IS WITH YOU.
# SHOULD THE PROGRAM PROVE DEFECTIVE, YOU ASSUME THE COST OF ALL NECESSARY
# SERVICING, REPAIR, OR CORRECTION. IN NO EVENT, UNLESS REQUIRED BY
# APPLICABLE LAW OR AGREED TO IN WRITING, WILL ANY COPYRIGHT HOLDER OR ANY
# OTHER PARTY WHO MAY MODIFY AND/OR REDISTRIBUTE THE PROGRAM BE LIABLE TO
# YOU FOR DAMAGES, INCLUDING ANY GENERAL, SPECIAL, INCIDENTAL, OR
# CONSEQUENTIAL DAMAGES ARISING OUT OF THE USE OR INABILITY TO USE THE
# PROGRAM (INCLUDING, BUT NOT LIMITED TO, LOSS OF DATA, DATA BEING
# RENDERED INACCURATE, LOSSES SUSTAINED BY YOU OR THIRD PARTIES, OR A
# FAILURE OF THE PROGRAM TO OPERATE WITH ANY OTHER PROGRAMS), EVEN IF SUCH
# HOLDER OR OTHER PARTY HAS BEEN ADVISED OF THE POSSIBILITY OF SUCH
# DAMAGES.
#
"""
rc_divider_demo.py -- bias + acquisition demo for the test station (STM32 USB path)

Circuit
    DAC chip 1, ch 1 --[R1 100k]--+--[R2 100k]-- GND
                                  |
                                [C 47uF]   (+ side to the mid node)
                                  |
                                 GND
    ADS131A04 chip 1, ch 1:  AIN1P = mid node,  AIN1N = GND

What it does
    1. Discharges the node (DAC = 0 V).
    2. Steps the DAC through a staircase (1, 2, 3, 4, 0 V), holding each level
       for 5 time constants while reading the mid node with the ADS131A04.
    3. Fits each step with v(t) = Vf + (V0 - Vf) * exp(-t / tau).
    4. Plots the time trace, the DC transfer (settled Vmid vs DAC) and the
       DC residuals; saves a CSV and a PNG next to this script.

Expected:  DC ratio R2 / (R1 + R2) = 0.500,  tau = (R1 || R2) * C = 2.35 s

Setup
    - Put this file in the repository's python/ folder (next to config.py).
    - DAC control jumper in the STM position; STM_COM_PORT set in config.py.
    - Keep the ADC's OPA4388 input buffer enabled: the divider is a 50 kOhm
      source, and an unbuffered input would load it.

Run:   python rc_divider_demo.py            (live plot)
       python rc_divider_demo.py --no-live  (plot only at the end)
"""

import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # python/ folder: config, hardware

import argparse
import csv
import os
import time
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit

from config import STM_COM_PORT
from hardware.ads131a04 import ADS131
from hardware.stm_dac80508 import initialize as dac_initialize
from hardware.stm_dac80508 import set_voltage

# ---------------------------------------------------------------- settings
DAC_CHIP, DAC_CH = 1, 1          # DAC "1_1"
ADC_CHIP, ADC_CH = 1, 1          # AIN1P / AIN1N on ADC chip 1

R1, R2, C = 100e3, 100e3, 47e-6  # ohm, ohm, farad
LEVELS = [1.0, 2.0, 3.0, 4.0, 0.0]   # DAC staircase in volts; last step shows the discharge
HOLD_TAU = 5.0                   # hold each level for this many expected time constants
PRE_ROLL = 1.0                   # s of baseline at 0 V before the first step
SAMPLE_PERIOD = 0.05             # s between ADC reads (20 samples/s)
ADC_OSR = 4096                   # lowest-noise ADS131A04 setting (reads are slow here anyway)

RATIO_EXP = R2 / (R1 + R2)
TAU_EXP = (R1 * R2 / (R1 + R2)) * C
HOLD = HOLD_TAU * TAU_EXP

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "results")


# ---------------------------------------------------------------- hardware helpers
def set_dac(v):
    set_voltage(DAC_CHIP, DAC_CH, v)


def read_mid(adc):
    return adc.read_single(chip=ADC_CHIP, ch=ADC_CH)


def discharge(adc, limit=0.005):
    """Set the DAC to 0 V and wait until the mid node is below `limit` volts."""
    set_dac(0.0)
    t0 = time.perf_counter()
    v = read_mid(adc)
    while abs(v) > limit and time.perf_counter() - t0 < 8 * TAU_EXP:
        time.sleep(0.2)
        v = read_mid(adc)
    print(f"Start level: {v * 1e3:.2f} mV after {time.perf_counter() - t0:.1f} s")


# ---------------------------------------------------------------- live plot
class LivePlot:
    def __init__(self, enabled):
        self.enabled = enabled
        if not enabled:
            return
        plt.ion()
        self.fig, self.ax = plt.subplots(figsize=(9, 4))
        (self.cmd_line,) = self.ax.step([], [], where="post", color="0.6", label="DAC command")
        (self.mid_line,) = self.ax.plot([], [], color="tab:blue", label="Mid node (ADC)")
        self.ax.set_xlim(0, PRE_ROLL + len(LEVELS) * HOLD)
        self.ax.set_ylim(-0.2, max(LEVELS) + 0.3)
        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Voltage (V)")
        self.ax.set_title("RC divider: live")
        self.ax.grid(alpha=0.3)
        self.ax.legend(loc="upper right")

    def update(self, t, cmd, v):
        if not self.enabled:
            return
        self.cmd_line.set_data(t, cmd)
        self.mid_line.set_data(t, v)
        plt.pause(0.001)

    def close(self):
        if self.enabled:
            plt.ioff()
            plt.close(self.fig)


# ---------------------------------------------------------------- acquisition
def run_staircase(adc, live):
    """Return arrays t, dac_cmd, v_mid and the list of (level, t_step) segments."""
    t_s, cmd_s, v_s, segments = [], [], [], []
    schedule = [(0.0, PRE_ROLL)] + [(lv, HOLD) for lv in LEVELS]
    t_start = time.perf_counter()
    for i, (level, hold) in enumerate(schedule):
        set_dac(level)
        t_step = time.perf_counter() - t_start
        segments.append((level, t_step))
        next_t = t_step
        n = 0
        while (time.perf_counter() - t_start) - t_step < hold:
            v = read_mid(adc)
            t_s.append(time.perf_counter() - t_start)
            cmd_s.append(level)
            v_s.append(v)
            n += 1
            if n % 10 == 0:
                live.update(t_s, cmd_s, v_s)
            next_t += SAMPLE_PERIOD
            pause = next_t - (time.perf_counter() - t_start)
            if pause > 0:
                time.sleep(pause)
        if i > 0:
            print(f"  DAC {level:.2f} V  ->  Vmid {v_s[-1]:.5f} V  ({n} samples)")
    return np.array(t_s), np.array(cmd_s), np.array(v_s), segments[1:]


# ---------------------------------------------------------------- analysis
def step_model(t, v_final, v_start, tau):
    return v_final + (v_start - v_final) * np.exp(-t / tau)


def fit_steps(t, v, segments):
    """Fit each staircase step; returns one dict per step."""
    fits = []
    bounds = [t_step for _, t_step in segments] + [np.inf]
    for k, (level, t_step) in enumerate(segments):
        m = (t >= t_step) & (t < bounds[k + 1])
        tt, vv = t[m] - t_step, v[m]
        p0 = (vv[-1], vv[0], TAU_EXP)
        p, cov = curve_fit(step_model, tt, vv, p0=p0, maxfev=20000)
        err = np.sqrt(np.diag(cov))
        rms = np.sqrt(np.mean((vv - step_model(tt, *p)) ** 2))
        fits.append(dict(level=level, t_step=t_step, t=tt, v_final=p[0], v_start=p[1],
                         tau=p[2], tau_err=err[2], fit_rms=rms))
    return fits


def save_csv(path, t, cmd, v):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "dac_cmd_V", "v_mid_V"])
        for row in zip(t, cmd, v):
            w.writerow([f"{row[0]:.4f}", f"{row[1]:.4f}", f"{row[2]:.7f}"])


def plot_results(t, cmd, v, fits, ratio, offset, png_path):
    levels = np.array([f["level"] for f in fits])
    v_final = np.array([f["v_final"] for f in fits])
    taus = np.array([f["tau"] for f in fits])
    order = np.argsort(levels)
    resid_uv = (v_final - (ratio * levels + offset)) * 1e6

    fig = plt.figure(figsize=(11, 7.5))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1], hspace=0.38, wspace=0.28)

    ax = fig.add_subplot(gs[0, :])
    ax.step(t, cmd, where="post", color="0.65", lw=1.5, label="DAC command")
    ax.plot(t, v, ".", ms=2.5, color="tab:blue", label="Mid node (ADS131A04)")
    for i, f in enumerate(fits):
        ax.plot(f["t"] + f["t_step"], step_model(f["t"], f["v_final"], f["v_start"], f["tau"]),
                "--", color="tab:orange", lw=1.3, label="Exponential fit" if i == 0 else None)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Voltage (V)")
    ax.set_title(f"RC divider step response: τ = {np.mean(taus):.3f} s measured, "
                 f"{TAU_EXP:.3f} s expected")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right")

    ax2 = fig.add_subplot(gs[1, 0])
    xs = np.linspace(0, max(levels) * 1.05, 50)
    ax2.plot(xs, RATIO_EXP * xs, color="0.6", lw=1, ls=":", label=f"Expected ({RATIO_EXP:.3f})")
    ax2.plot(xs, ratio * xs + offset, color="tab:orange", lw=1.3, label=f"Fit ({ratio:.5f})")
    ax2.plot(levels, v_final, "o", color="tab:blue", label="Settled value (fit)")
    ax2.set_xlabel("DAC output (V)")
    ax2.set_ylabel("Mid node (V)")
    ax2.set_title("DC transfer")
    ax2.grid(alpha=0.3)
    ax2.legend(loc="upper left", fontsize=9)

    ax3 = fig.add_subplot(gs[1, 1])
    ax3.axhline(0, color="0.6", lw=1)
    ax3.plot(levels[order], resid_uv[order], "o-", color="tab:blue")
    ax3.set_xlabel("DAC output (V)")
    ax3.set_ylabel("Residual (µV)")
    ax3.set_title("DC residual from linear fit")
    ax3.grid(alpha=0.3)

    fig.savefig(png_path, dpi=150, bbox_inches="tight")
    return fig


# ---------------------------------------------------------------- main
def main():
    parser = argparse.ArgumentParser(description="RC divider bias + acquisition demo")
    parser.add_argument("--no-live", action="store_true", help="disable the live plot")
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = os.path.join(OUT_DIR, f"rc_divider_{stamp}.csv")
    png_path = os.path.join(OUT_DIR, f"rc_divider_{stamp}.png")

    print(f"Expected: ratio {RATIO_EXP:.3f}, tau {TAU_EXP:.3f} s, "
          f"run time about {PRE_ROLL + len(LEVELS) * HOLD:.0f} s")

    adc = ADS131(port=STM_COM_PORT)
    print("ADC status:", adc.status(chip=ADC_CHIP))
    try:
        adc.load_cal()
    except Exception as e:  # no saved calibration yet
        print("No ADC offset calibration loaded:", e)
    adc.set_osr(chip=ADC_CHIP, osr=ADC_OSR)
    dac_initialize()

    live = LivePlot(enabled=not args.no_live)
    t = cmd = v = None
    try:
        discharge(adc)
        t, cmd, v, segments = run_staircase(adc, live)
    finally:
        set_dac(0.0)                      # always leave the output at 0 V
        if t is not None:
            save_csv(csv_path, t, cmd, v)
            print("Saved", csv_path)
    live.close()

    fits = fit_steps(t, v, segments)
    levels = np.array([f["level"] for f in fits])
    v_final = np.array([f["v_final"] for f in fits])
    ratio, offset = np.polyfit(levels, v_final, 1)
    resid = v_final - (ratio * levels + offset)
    taus = np.array([f["tau"] for f in fits])

    print("\nStep fits")
    print("  DAC (V)   Vfinal (V)   tau (s)              fit RMS (µV)")
    for f in fits:
        print(f"  {f['level']:6.2f}   {f['v_final']:10.6f}   {f['tau']:.4f} ± {f['tau_err'] * 1e3:.2f} ms"
              f"   {f['fit_rms'] * 1e6:8.1f}")
    print("\nSummary")
    print(f"  DC ratio : {ratio:.5f}  (expected {RATIO_EXP:.3f}, "
          f"{(ratio / RATIO_EXP - 1) * 100:+.2f}%)")
    print(f"  Offset   : {offset * 1e3:+.3f} mV,  max DC residual {np.max(np.abs(resid)) * 1e6:.1f} µV")
    print(f"  tau      : {np.mean(taus):.4f} s ± {np.std(taus):.4f} (expected {TAU_EXP:.3f} s, "
          f"{(np.mean(taus) / TAU_EXP - 1) * 100:+.1f}%)")

    plot_results(t, cmd, v, fits, ratio, offset, png_path)
    print("Saved", png_path)
    plt.show()


if __name__ == "__main__":
    main()
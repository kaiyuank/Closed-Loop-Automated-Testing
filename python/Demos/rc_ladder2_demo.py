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
rc_ladder2_demo.py -- RC ladder + second-DAC superposition demo (STM32 USB path)

Circuit (all ADC inputs single-ended: AINxN to GND)

    DAC 1_1 --[R1 100k]--+-- A --[R2 100k]--+-- B --[R3 200k]-- GND
       |                 |                  |  \
     ADC ch1            C_A               C_B   [R4 200k]-- DAC 1_3   (optional, USE_DAC2)
    (DAC1 node)          |                  |        |
                        GND                GND     ADC ch4 (DAC2 node)
    ADC ch2 = node A,  ADC ch3 = node B

Expected (DC only depends on the resistors)
    Without DAC 1_2:  V_A = 0.750 V1,                 V_B = 0.500 V1
    With DAC 1_2:     V_A = 0.667 V1 + 0.167 V2,      V_B = 0.333 V1 + 0.333 V2
    Node B starts flat after each DAC 1_1 step (S-shaped): the signal is delayed
    as it moves down the ladder.

Sequence
    Without DAC 1_2:  staircase 1, 2, 3.5, 0 V on DAC 1_1
    With DAC 1_2:     1) DAC1 -> 2 V              (ladder response, B delayed)
                      2) DAC2 -> 2 V              (B driven directly, A follows)
                      3) DAC1 +1 V, DAC2 -1 V     (superposition: B ends where it
                                                   started, but shows a transient)
                      4) both -> 0 V              (discharge)

The script fits the circuit model (R1 fixed; R2, R3, R4, C_A, C_B free) to nodes
A and B and plots: the full trace with the model, the first step normalized to
show the delay of node B, and a table of nominal vs fitted values.

Set C_A and C_B to the capacitors you actually fitted: the hold time and the
starting point of the fit come from them. The fit warns if a value ends up at
the edge of its search range.

Setup
    - Put this file in the repository's python/ folder (next to config.py).
    - DAC control jumper in the STM position; STM_COM_PORT set in config.py.
    - Keep the OPA4388 ADC input buffers enabled (the nodes are high-impedance).
    - Electrolytic capacitors: + side to the node, - side to GND.
    - Keep DAC levels at or below 3.9 V: ch1 and ch4 read the DAC nodes (ADC range 0-4 V).

Run:   python rc_ladder2_demo.py                     (live plot)
       python rc_ladder2_demo.py --no-live           (plot only at the end)
       python rc_ladder2_demo.py --from-csv FILE.csv (re-fit and re-plot a saved run,
                                                      no hardware needed)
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
from scipy.optimize import least_squares

HW = {}                              # hardware functions, imported only when measuring


def load_hardware():
    from config import STM_COM_PORT
    from hardware.ads131a04 import ADS131
    from hardware.stm_dac80508 import initialize, set_voltage
    HW.update(port=STM_COM_PORT, ADS131=ADS131, dac_init=initialize, set_voltage=set_voltage)

# ---------------------------------------------------------------- settings
USE_DAC2 = True                      # False if DAC 1_2 / R4 are not wired

DAC1 = (1, 1)                        # (chip, channel) driving R1
DAC2 = (1, 3)                        # (chip, channel) driving R4 into node B
ADC_CHIP = 1
CH_DAC1, CH_A, CH_B, CH_DAC2 = 1, 2, 3, 4

R1, R2, R3, R4 = 100e3, 100e3, 200e3, 200e3   # ohm (nominal)
C_A, C_B = 10e-6, 10e-6              # farad: the capacitors on the board (47e-6, 22e-6 for option A)

if USE_DAC2:                         # (DAC1 V, DAC2 V) per step
    SEQUENCE = [(2.0, 0.0), (2.0, 2.0), (3.0, 1.0), (0.0, 0.0)]
else:
    SEQUENCE = [(1.0, 0.0), (2.0, 0.0), (3.5, 0.0), (0.0, 0.0)]

PRE_ROLL = 1.0                       # s of baseline at 0 V before the first step
SAMPLE_PERIOD = 0.05                 # s between ADC frames (20 frames/s); 0.02 for 50 frames/s
LIVE_EVERY = max(1, round(1.0 / SAMPLE_PERIOD))   # live-plot redraw about once per second
ADC_OSR = 4096                       # lowest-noise ADS131A04 setting

LABEL1 = f"DAC {DAC1[0]}_{DAC1[1]}"
LABEL2 = f"DAC {DAC2[0]}_{DAC2[1]}"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "results")


# ---------------------------------------------------------------- circuit model
def state_matrices(r2, r3, ca, cb, r1=R1, r4=R4, use_dac2=USE_DAC2):
    """States x = [V_A, V_B]; inputs u = [V_DAC1, V_DAC2].  dx/dt = A x + B u."""
    g4 = 1 / r4 if use_dac2 else 0.0
    a = np.array([[-(1 / r1 + 1 / r2) / ca, 1 / (r2 * ca)],
                  [1 / (r2 * cb), -(1 / r2 + 1 / r3 + g4) / cb]])
    b = np.array([[1 / (r1 * ca), 0.0],
                  [0.0, g4 / cb]])
    return a, b


def time_constants(r2, r3, ca, cb, r4=R4):
    a, _ = state_matrices(r2, r3, ca, cb, r4=r4)
    return np.sort(-1 / np.linalg.eigvals(a).real)[::-1]     # slow, fast


def dc_gains(r2=R2, r3=R3, r4=R4):
    """Steady-state node voltages per volt of each input: rows A, B; columns DAC1, DAC2."""
    a, b = state_matrices(r2, r3, C_A, C_B, r4=r4)
    return -np.linalg.solve(a, b)


def simulate(t, seg_starts, seg_inputs, x0, r2, r3, ca, cb, r4=R4):
    """Node voltages (V_A, V_B) at times t for piecewise-constant inputs."""
    a, b = state_matrices(r2, r3, ca, cb, r4=r4)
    lam, vec = np.linalg.eig(a)
    vinv = np.linalg.inv(vec)
    x = np.asarray(x0, dtype=float)
    out = np.zeros((len(t), 2))
    bounds = list(seg_starts[1:]) + [np.inf]
    for k, (t0, u) in enumerate(zip(seg_starts, seg_inputs)):
        xss = -np.linalg.solve(a, b @ u)
        m = (t < bounds[k]) if k == 0 else ((t >= t0) & (t < bounds[k]))
        decay = np.exp(np.outer(np.clip(t[m] - t0, 0, None), lam))
        out[m] = (xss + (decay * (vinv @ (x - xss))) @ vec.T).real
        if np.isfinite(bounds[k]):
            x = (xss + vec @ (np.exp(lam * (bounds[k] - t0)) * (vinv @ (x - xss)))).real
    return out[:, 0], out[:, 1]


def hold_time():
    """Time for the nominal circuit to settle to 0.1 % after a step on either input, +15 %."""
    a, b = state_matrices(R2, R3, C_A, C_B)
    lam, vec = np.linalg.eig(a)
    vinv = np.linalg.inv(vec)
    t = np.arange(0, 400, 0.05)
    worst = 0.0
    for j in range(2 if USE_DAC2 else 1):
        xss = -np.linalg.solve(a, b[:, j])
        x = (xss + (np.exp(np.outer(t, lam)) * (vinv @ (-xss))) @ vec.T).real
        err = np.abs(x - xss).max(axis=1) > 1e-3 * np.abs(xss).max()
        worst = max(worst, t[len(t) - np.argmax(err[::-1])] if err.any() else 0.0)
    return max(5.0, round(1.15 * worst))


HOLD = hold_time()                   # s per step


# ---------------------------------------------------------------- hardware helpers
def set_dacs(v1, v2):
    HW["set_voltage"](*DAC1, v1)
    if USE_DAC2:
        HW["set_voltage"](*DAC2, v2)


def read_nodes(adc):
    f = adc.read_frame(chip=ADC_CHIP)
    return f[CH_DAC1], f[CH_A], f[CH_B], (f[CH_DAC2] if USE_DAC2 else 0.0)


def timed(fn, *args):
    """Call fn and return (midpoint time of the call, result): USB calls take a few ms."""
    t0 = time.perf_counter()
    out = fn(*args)
    return 0.5 * (t0 + time.perf_counter()), out


def discharge(adc, limit=0.005, timeout=120.0):
    set_dacs(0.0, 0.0)
    t0 = time.perf_counter()
    _, va, vb, _ = read_nodes(adc)
    while max(abs(va), abs(vb)) > limit and time.perf_counter() - t0 < timeout:
        time.sleep(0.25)
        _, va, vb, _ = read_nodes(adc)
    print(f"Start levels: A {va * 1e3:.2f} mV, B {vb * 1e3:.2f} mV "
          f"after {time.perf_counter() - t0:.1f} s")


# ---------------------------------------------------------------- live plot
class LivePlot:
    def __init__(self, enabled):
        self.enabled = enabled
        if not enabled:
            return
        plt.ion()
        self.fig, self.ax = plt.subplots(figsize=(9, 4))
        (self.l1,) = self.ax.plot([], [], color="0.55", label=f"ch1: {LABEL1}")
        (self.l4,) = self.ax.plot([], [], color="0.75", ls="--", label=f"ch4: {LABEL2}")
        (self.la,) = self.ax.plot([], [], color="tab:blue", label="ch2: node A")
        (self.lb,) = self.ax.plot([], [], color="tab:orange", label="ch3: node B")
        if not USE_DAC2:
            self.l4.set_visible(False)
        top = max(max(s) for s in SEQUENCE)
        self.ax.set_xlim(0, PRE_ROLL + len(SEQUENCE) * HOLD)
        self.ax.set_ylim(-0.2, top + 0.3)
        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Voltage (V)")
        self.ax.set_title("RC ladder: live")
        self.ax.grid(alpha=0.3)
        self.ax.legend(loc="upper left", ncol=2)

    def update(self, t, v1, va, vb, v2):
        if not self.enabled:
            return
        self.l1.set_data(t, v1)
        self.l4.set_data(t, v2)
        self.la.set_data(t, va)
        self.lb.set_data(t, vb)
        plt.pause(0.001)

    def close(self):
        if self.enabled:
            plt.ioff()
            plt.close(self.fig)


# ---------------------------------------------------------------- acquisition
def run_sequence(adc, live):
    cols = {k: [] for k in ("t", "cmd1", "cmd2", "v1", "va", "vb", "v2")}
    seg_starts = []
    schedule = [((0.0, 0.0), PRE_ROLL)] + [(s, HOLD) for s in SEQUENCE]
    t_start = time.perf_counter()
    for i, ((c1, c2), hold) in enumerate(schedule):
        t_mid, _ = timed(set_dacs, c1, c2)
        t_step = t_mid - t_start
        seg_starts.append(t_step)
        next_t = t_step
        n = 0
        while (time.perf_counter() - t_start) - t_step < hold:
            t_mid, (v1, va, vb, v2) = timed(read_nodes, adc)
            for key, val in zip(cols, (t_mid - t_start, c1, c2, v1, va, vb, v2)):
                cols[key].append(val)
            n += 1
            if n % LIVE_EVERY == 0:
                live.update(cols["t"], cols["v1"], cols["va"], cols["vb"], cols["v2"])
            next_t += SAMPLE_PERIOD
            pause = next_t - (time.perf_counter() - t_start)
            if pause > 0:
                time.sleep(pause)
            elif pause < -SAMPLE_PERIOD:          # fell behind (plot redraw): skip, don't burst
                next_t = time.perf_counter() - t_start
        if i > 0:
            print(f"  {LABEL1} {c1:.2f} V, {LABEL2} {c2:.2f} V  ->  A {cols['va'][-1]:.4f} V, "
                  f"B {cols['vb'][-1]:.4f} V")
    data = {k: np.array(v) for k, v in cols.items()}
    data["seg_starts"] = np.array(seg_starts)
    return data


# ---------------------------------------------------------------- analysis
def segment_means(t, v, seg_starts):
    bounds = list(seg_starts[1:]) + [np.inf]
    return np.array([np.mean(v[(t >= t0) & (t < bounds[k])]) for k, t0 in enumerate(seg_starts)])


FIT_NAMES = ["R2", "R3"] + (["R4"] if USE_DAC2 else []) + ["C_A", "C_B"]


def input_events(seg_starts, u, lag1, lag2):
    """Switching times and input vectors: at each step DAC1 changes at +lag1 and
    DAC2 at +lag1+lag2 (it is written over USB after DAC1)."""
    times, inputs = [seg_starts[0]], [u[0].copy()]
    for k in range(1, len(seg_starts)):
        times.append(seg_starts[k] + lag1)
        inputs.append(np.array([u[k][0], inputs[-1][1]]))
        times.append(seg_starts[k] + lag1 + lag2)
        inputs.append(u[k].copy())
    return np.array(times), np.array(inputs)
NOMINAL = dict(R1=R1, R2=R2, R3=R3, R4=R4, C_A=C_A, C_B=C_B)


def fit_model(d):
    """Fit R2, R3, (R4), C_A, C_B with R1 fixed, plus the timing offset between the
    DAC update and the ADC sample instant, and (with DAC2) the extra delay of the
    second DAC write."""
    t, va, vb, seg = d["t"], d["va"], d["vb"], d["seg_starts"]
    u = np.column_stack([segment_means(t, d["v1"], seg),
                         segment_means(t, d["v2"], seg) if USE_DAC2 else np.zeros(len(seg))])
    x0 = [va[0], vb[0]]
    n = len(FIT_NAMES)

    def values(p):
        v = dict(NOMINAL)
        v.update(zip(FIT_NAMES, np.exp(p[:n])))
        return v

    def model(p):
        v = values(p)
        lag2 = p[n + 1] * 1e-3 if USE_DAC2 else 0.0
        ev_t, ev_u = input_events(seg, u, p[n] * 1e-3, lag2)
        return simulate(t, ev_t, ev_u, x0, v["R2"], v["R3"], v["C_A"], v["C_B"], v["R4"])

    def resid(p):
        ma, mb = model(p)
        return np.concatenate([va - ma, vb - mb])

    # search range: resistors within x/÷ 1.6 of nominal, capacitors within x/÷ 20
    span = np.array([0.5 if k.startswith("R") else 3.0 for k in FIT_NAMES])
    p0 = np.concatenate([np.log([NOMINAL[k] for k in FIT_NAMES]), [0.0], [5.0] if USE_DAC2 else []])
    lo = np.concatenate([p0[:n] - span, [-50.0], [0.0] if USE_DAC2 else []])      # lags in ms
    hi = np.concatenate([p0[:n] + span, [50.0], [50.0] if USE_DAC2 else []])
    sol = least_squares(resid, p0, bounds=(lo, hi))
    at_edge = [k for k, x, a, b in zip(FIT_NAMES, sol.x, lo, hi) if min(x - a, b - x) < 0.01]
    if at_edge:
        print(f"WARNING: {', '.join(at_edge)} ended at the edge of the search range. "
              "Check the nominal values in the settings match the parts on the board.")
    out = values(sol.x)
    out["lag"] = sol.x[n] * 1e-3
    out["lag2"] = sol.x[n + 1] * 1e-3 if USE_DAC2 else 0.0
    out["va"], out["vb"] = model(sol.x)
    out["rms"] = np.sqrt(np.mean(sol.fun ** 2))
    return out


def save_csv(path, d):
    seg = d["seg_starts"]
    step_of_row = seg[np.searchsorted(seg, d["t"], side="right") - 1]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "dac1_cmd_V", "dac2_cmd_V", "ch1_dac1_V", "ch2_node_A_V",
                    "ch3_node_B_V", "ch4_dac2_V", "step_time_s"])
        for row in zip(d["t"], d["cmd1"], d["cmd2"], d["v1"], d["va"], d["vb"], d["v2"],
                       step_of_row):
            w.writerow([f"{row[0]:.4f}", f"{row[1]:.4f}", f"{row[2]:.4f}"]
                       + [f"{x:.7f}" for x in row[3:7]] + [f"{row[7]:.4f}"])


def load_csv(path):
    """Read a saved run. Older files without step times: steps are placed just
    before the first sample with the new command (the fitted timing offset
    absorbs the remainder)."""
    raw = np.genfromtxt(path, delimiter=",", names=True)
    d = dict(t=raw["t_s"], cmd1=raw["dac1_cmd_V"], cmd2=raw["dac2_cmd_V"], v1=raw["ch1_dac1_V"],
             va=raw["ch2_node_A_V"], vb=raw["ch3_node_B_V"], v2=raw["ch4_dac2_V"])
    if "step_time_s" in raw.dtype.names:
        d["seg_starts"] = np.unique(raw["step_time_s"])
    else:
        t = d["t"]
        change = np.where((np.diff(d["cmd1"]) != 0) | (np.diff(d["cmd2"]) != 0))[0] + 1
        d["seg_starts"] = np.concatenate([[t[0] - SAMPLE_PERIOD], t[change] - 0.005])
    return d


def plot_results(d, fit, png_path):
    t, seg = d["t"], d["seg_starts"]
    tau_nom = time_constants(R2, R3, C_A, C_B)
    tau_fit = time_constants(fit["R2"], fit["R3"], fit["C_A"], fit["C_B"], fit["R4"])

    fig = plt.figure(figsize=(12, 8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.2, 1], hspace=0.35, wspace=0.25)

    # -- full trace
    ax = fig.add_subplot(gs[0, :])
    top = max(max(step) for step in SEQUENCE)
    ax.set_ylim(-0.15, top + 1.3)                   # headroom for the legend and label
    ax.plot(t, d["v1"], color="0.55", lw=1.4, label=f"ch1: {LABEL1}")
    if USE_DAC2:
        ax.plot(t, d["v2"], color="0.7", lw=1.4, ls="--", label=f"ch4: {LABEL2}")
        k = 3                                       # superposition step (index in seg incl. pre-roll)
        ax.axvspan(seg[k], seg[k + 1], color="tab:green", alpha=0.07)
        ax.text(seg[k] + 0.02 * (seg[k + 1] - seg[k]), top + 0.6,
                f"{LABEL1} +1 V, {LABEL2} −1 V:\nB dips, then returns to the same level",
                va="center", fontsize=9, color="darkgreen")
    ax.plot(t, d["va"], ".", ms=2.5, color="tab:blue", label="ch2: node A")
    ax.plot(t, d["vb"], ".", ms=2.5, color="tab:orange", label="ch3: node B")
    ax.plot(t, fit["va"], "--", color="navy", lw=1.1, label="Circuit model (fit)")
    ax.plot(t, fit["vb"], "--", color="saddlebrown", lw=1.1)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Voltage (V)")
    ax.set_title(f"RC ladder: τ = {tau_fit[0]:.2f} s and {tau_fit[1]:.2f} s (fit)")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left", ncol=3, fontsize=9)

    # -- first step, normalized: node B is delayed (S-shaped)
    ax2 = fig.add_subplot(gs[1, 0])
    m = (t >= seg[1]) & (t < seg[2])
    tt = t[m] - seg[1]
    for v, mv, color, mcolor, name in [(d["va"], fit["va"], "tab:blue", "navy", "Node A"),
                                       (d["vb"], fit["vb"], "tab:orange", "saddlebrown", "Node B")]:
        v0, vf = mv[m][0], mv[m][-1]
        ax2.plot(tt, (v[m] - v0) / (vf - v0), ".", ms=3, color=color, label=name)
        ax2.plot(tt, (mv[m] - v0) / (vf - v0), "-", lw=1, color=mcolor)
    ax2.axhline(1, color="0.6", lw=1)
    ax2.set_xlim(0, min(tt[-1], 4 * tau_fit[0]))
    ax2.set_xlabel(f"Time after the first {LABEL1} step (s)")
    ax2.set_ylabel("Normalized response")
    ax2.set_title("First step: node B starts flat (delayed)")
    ax2.grid(alpha=0.3)
    ax2.legend(loc="lower right")

    # -- table
    ax3 = fig.add_subplot(gs[1, 1])
    ax3.axis("off")

    def pct(a, b):
        return f"{(a / b - 1) * 100:+.1f}%"

    rows = []
    for name in FIT_NAMES:
        nom, val = NOMINAL[name], fit[name]
        if name.startswith("R"):
            rows.append([name, f"{nom / 1e3:.1f} kΩ", f"{val / 1e3:.2f} kΩ", pct(val, nom)])
        else:
            rows.append([name, f"{nom * 1e6:.1f} µF", f"{val * 1e6:.2f} µF", pct(val, nom)])
    rows += [["τ slow", f"{tau_nom[0]:.2f} s", f"{tau_fit[0]:.2f} s", pct(tau_fit[0], tau_nom[0])],
             ["τ fast", f"{tau_nom[1]:.2f} s", f"{tau_fit[1]:.2f} s", pct(tau_fit[1], tau_nom[1])]]
    tbl = ax3.table(cellText=rows, colLabels=["", "Nominal", "Fitted", "Δ"], loc="center",
                    cellLoc="center", colWidths=[0.16, 0.26, 0.26, 0.18])
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(11)
    tbl.scale(1, 1.6)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("0.75")
        if r == 0:
            cell.set_facecolor("0.92")
            cell.set_text_props(weight="bold")
    ax3.set_title(f"Component values from the fit (R1 = {R1 / 1e3:.0f} kΩ fixed)\n"
                  f"fit residual {fit['rms'] * 1e3:.2f} mV RMS", fontsize=11)

    fig.savefig(png_path, dpi=150, bbox_inches="tight")
    return fig


# ---------------------------------------------------------------- main
def analyze(data, png_path):
    if USE_DAC2:                              # check that ch4 really follows the second DAC
        m = (data["cmd2"] > 1.0)
        if m.any() and np.median(np.abs(data["v2"][m] - data["cmd2"][m])) > 0.05:
            print(f"WARNING: ch4 does not follow {LABEL2}. Is it wired? "
                  "If not, set USE_DAC2 = False.")

    fit = fit_model(data)
    tau_nom = time_constants(R2, R3, C_A, C_B)
    tau_fit = time_constants(fit["R2"], fit["R3"], fit["C_A"], fit["C_B"], fit["R4"])
    g_fit = dc_gains(fit["R2"], fit["R3"], fit["R4"])
    print("\nCircuit fit (R1 fixed)")
    for name in FIT_NAMES:
        nom, val = NOMINAL[name], fit[name]
        unit, scale = ("kOhm", 1e-3) if name.startswith("R") else ("uF", 1e6)
        print(f"  {name:3s}: {val * scale:8.3f} {unit}  (nominal {nom * scale:.1f}, "
              f"{(val / nom - 1) * 100:+.1f}%)")
    print(f"  tau: {tau_fit[0]:.3f} s and {tau_fit[1]:.3f} s  "
          f"(nominal {tau_nom[0]:.2f} s and {tau_nom[1]:.2f} s)")
    print(f"  DC (fit): V_A = {g_fit[0, 0]:.4f} V1" + (f" + {g_fit[0, 1]:.4f} V2" if USE_DAC2 else "")
          + f",  V_B = {g_fit[1, 0]:.4f} V1" + (f" + {g_fit[1, 1]:.4f} V2" if USE_DAC2 else ""))
    print(f"  fit residual: {fit['rms'] * 1e3:.3f} mV RMS  (timing offset {fit['lag'] * 1e3:+.1f} ms"
          + (f", {LABEL2} {fit['lag2'] * 1e3:.1f} ms later)" if USE_DAC2 else ")"))

    plot_results(data, fit, png_path)
    print("Saved", png_path)
    plt.show()


def measure(live_enabled):
    load_hardware()
    os.makedirs(OUT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = os.path.join(OUT_DIR, f"rc_ladder2_{stamp}.csv")
    png_path = os.path.join(OUT_DIR, f"rc_ladder2_{stamp}.png")

    adc = HW["ADS131"](port=HW["port"])
    print("ADC status:", adc.status(chip=ADC_CHIP))
    try:
        adc.load_cal()
    except Exception as e:  # no saved calibration yet
        print("No ADC offset calibration loaded:", e)
    adc.set_osr(chip=ADC_CHIP, osr=ADC_OSR)
    HW["dac_init"]()

    live = LivePlot(enabled=live_enabled)
    data = None
    try:
        discharge(adc)
        data = run_sequence(adc, live)
    finally:
        set_dacs(0.0, 0.0)                    # always leave the outputs at 0 V
        if data is not None:
            save_csv(csv_path, data)
            print("Saved", csv_path)
    live.close()
    return data, png_path


def main():
    parser = argparse.ArgumentParser(description="RC ladder + superposition demo")
    parser.add_argument("--no-live", action="store_true", help="disable the live plot")
    parser.add_argument("--from-csv", metavar="FILE", help="re-fit and re-plot a saved run")
    args = parser.parse_args()

    g = dc_gains()
    tau_nom = time_constants(R2, R3, C_A, C_B)
    print(f"Nominal parts: C_A = {C_A * 1e6:.1f} uF, C_B = {C_B * 1e6:.1f} uF")
    print(f"Expected DC: V_A = {g[0, 0]:.3f} V1" + (f" + {g[0, 1]:.3f} V2" if USE_DAC2 else "")
          + f",  V_B = {g[1, 0]:.3f} V1" + (f" + {g[1, 1]:.3f} V2" if USE_DAC2 else ""))
    print(f"Expected tau: {tau_nom[0]:.2f} s and {tau_nom[1]:.2f} s; hold {HOLD:.0f} s per step; "
          f"run time about {PRE_ROLL + len(SEQUENCE) * HOLD:.0f} s")

    if args.from_csv:
        data = load_csv(args.from_csv)
        png_path = os.path.splitext(args.from_csv)[0] + "_refit.png"
    else:
        data, png_path = measure(live_enabled=not args.no_live)
    analyze(data, png_path)


if __name__ == "__main__":
    main()
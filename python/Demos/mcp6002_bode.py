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
"""MCP6002 Bode plot with the test station + NI USB-6212, with adaptive (BO) refinement.

    python mcp6002_bode.py            run on the bench
    python mcp6002_bode.py --sim      simulated amplifier (no hardware)
    python mcp6002_bode.py --dc       also sweep the DC transfer curve (rail-to-rail)
    python mcp6002_bode.py --dense    also run a 40-point dense sweep for comparison

Circuit (one half of the MCP6002, single +5 V supply)
-----------------------------------------------------
    NI AO1 --Ra 10k--+-- IN+ (pin 3)                NI ai0 <- OUT (pin 1)   (RSE, AI GND = board GND)
                     |
                    Rb 100                     Only OUT is measured: the AI is clocked by the AO
                     |                         update clock, so the input is the sine AO1 was
                  DAC 1_1  (bias, 2.5 V)       told to play. With a spare AI, set AI_IN (e.g. 1),
                                               wire it to AO1, and the input is measured instead.

    IN- (pin 2) --R1 1k--- DAC 1_2  (bias, trimmed so OUT sits at 2.5 V)
    IN- (pin 2) --R2 100k- OUT (pin 1)
    VDD (pin 8) = +5 V (USB-6212 +5V terminal or board 5 V) with 100 nF to GND; VSS (pin 4) = GND.
    Do not power the op amp from a DAC80508 output: the 100 nF decoupling cap is far
    above the DAC's capacitive-load limit.

Gain 1 + R2/R1 = 101 (40.1 dB). MCP6002 GBW = 1 MHz typ, so f-3dB ~ 1 MHz / 101 ~ 9.9 kHz,
inside what the USB-6212 can measure (AO 250 kS/s, AI 400 kS/s aggregate). Rb/(Ra+Rb) = 1/101
turns the 1 V AO sine into ~10 mV at IN+, so OUT swings ~1 V around 2.5 V without clipping.

Stages (same flow as the LM741 capstone sweep)
----------------------------------------------
  0  bias:       DAC 1_1 = DAC 1_2 = 2.5 V, then DAC 1_2 trimmed to cancel the op-amp offset (x101)
  1  passband:   100 / 200 / 500 Hz -> G0, target = G0 - 3 dB
  2  coarse:     log sweep 1 kHz - 60 kHz
  3  bracket:    the two coarse points around the target
  4  adaptive:   Ax / BoTorch (as in adaptivesweep.py) if installed, else a built-in GP that
                 picks the next frequency by  sigma(f)/sigma_max + lambda * closeness(mu(f), target)
  5  analysis:   GP posterior -> f-3dB with a 95% interval; single-pole fit -> f_p, GBW
"""

import argparse
import csv
import math
import os
import sys
import time
from datetime import datetime

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # python/ folder

# ── settings ────────────────────────────────────────────────────
AO_CH = 1                                 # NI AO that plays the sine (through Ra)
AI_OUT = 0                                # NI AI on the op-amp output
AI_IN = None                              # NI AI on the AO pin, or None to use the commanded sine
BIAS_DAC, TRIM_DAC = (1, 1), (1, 2)       # TRIM_DAC = None: R1 goes to the bias DAC, no trim
V_BIAS = 2.5
AO_AMPLITUDE = 1.0                        # V peak at AO1 -> ~1 V peak at OUT in the passband
R1, R2, RA, RB = 1e3, 100e3, 10e3, 100.0
GBW_DATASHEET = 1e6
AI_RANGE = (-5.0, 5.0)
CONV_RATE = 400e3                         # two-channel mode: AI_OUT is sampled 2.5 us after AI_IN
PASSBAND_HZ = (100.0, 200.0, 500.0)
COARSE_HZ = (1e3, 60e3, 10)
BO_MEASUREMENTS = 10
LAMBDA = 1.0                              # weight of "close to target" vs "uncertain"
MIN_SPACING_DEC = 0.012                   # no two adaptive points closer than ~3% in frequency
DENSE_HZ = (100.0, 60e3, 40)
RESULTS = os.path.join(HERE, "results")

DIVIDER = RB / (RA + RB)
G_NOMINAL = 1 + R2 / R1


# ════════════════════════════════════════════════════════════════
# Measurement
# ════════════════════════════════════════════════════════════════

def plan(f_req):
    """AO sample rate and buffer for one frequency. The AO buffer holds a whole number of
    cycles, so the real frequency is m * fs_ao / n_ao (exact: every clock comes from the
    device timebase)."""
    fs_ao = min(250e3, max(1e3, f_req * 2000))
    m = max(1, int(4000 * f_req / fs_ao))
    n_ao = max(int(round(m * fs_ao / f_req)), 4)
    return fs_ao, m, n_ao


def capture_len(f, fs):
    """(samples to skip while the output settles, samples to fit)."""
    cycles = 20 if f >= 500 else 8
    n_fit = int(min(max(cycles / f * fs, 2000), 100_000))
    n_skip = int(max(0.03, 10 / f) * fs)
    return n_skip, n_fit


def fit_sine(t, y, f):
    """Least-squares a*sin + b*cos + c at a known frequency (as in adaptivesweep.py)."""
    w = 2 * np.pi * f
    x = np.column_stack((np.sin(w * t), np.cos(w * t), np.ones_like(t)))
    (a, b, c), *_ = np.linalg.lstsq(x, y, rcond=None)
    fit = x @ (a, b, c)
    ss_tot = np.sum((y - y.mean()) ** 2)
    r2 = 1 - np.sum((y - fit) ** 2) / ss_tot if ss_tot > 0 else 0.0
    return math.hypot(a, b), math.degrees(math.atan2(b, a)), c, r2


def wrap(deg):
    return (deg + 180.0) % 360.0 - 180.0


def result(f, a_in, p_in, r2_in, a_out, p_out, dc_out, r2_out):
    gain = a_out / (a_in * DIVIDER)
    return dict(frequency_hz=f, gain_db=20 * math.log10(gain), gain_vv=gain, phase_raw_deg=wrap(p_out - p_in),
                phase_deg=wrap(p_out - p_in), amp_in_v=a_in, amp_out_v=a_out, dc_out_v=dc_out,
                r2_in=r2_in, r2_out=r2_out)


def analyze_two(f, t, x_in, x_out, skew):
    """Input measured on AI_IN, output on AI_OUT (sampled `skew` later in the same scan)."""
    a_in, p_in, _, r2_in = fit_sine(t, x_in, f)
    a_out, p_out, dc_out, r2_out = fit_sine(t + skew, x_out, f)
    return result(f, a_in, p_in, r2_in, a_out, p_out, dc_out, r2_out)


def analyze_single(f, k, x_out, fs):
    """Only OUT is measured. AI sample k is taken on AO update k (shared sample clock), so
    the input is what AO was told to play: AO_AMPLITUDE * sin(2 pi f k / fs). The DAC holds
    each value for one sample (zero-order hold), which scales the sine by sinc(f/fs) and
    delays it by half a sample; both are corrected here. A remaining fixed timing offset
    (ADC delay after the clock edge, < 1 us) is fitted and removed in the analysis."""
    a_out, p_out, dc_out, r2_out = fit_sine(k / fs, x_out, f)
    a_in = AO_AMPLITUDE * np.sinc(f / fs)
    p_in = -180.0 * f / fs
    return result(f, a_in, p_in, 1.0, a_out, p_out, dc_out, r2_out)


class NIBench:
    """NI USB-6212: AO_CH plays the sine; AI_OUT reads OUT (and AI_IN the input, if set)."""

    def __init__(self):
        import nidaqmx
        from nidaqmx.constants import AcquisitionType, TerminalConfiguration
        from config import DEVICE
        self.nidaqmx, self.acq, self.dev = nidaqmx, AcquisitionType, DEVICE
        self.rse = TerminalConfiguration.RSE

    def _channels(self):
        chans = [AI_OUT] if AI_IN is None else [AI_IN, AI_OUT]
        return ", ".join(f"{self.dev}/ai{c}" for c in chans)

    def _add_ai(self, task):
        task.ai_channels.add_ai_voltage_chan(self._channels(), min_val=AI_RANGE[0], max_val=AI_RANGE[1],
                                             terminal_config=self.rse)

    def _add_ao(self, task):
        task.ao_channels.add_ao_voltage_chan(f"{self.dev}/ao{AO_CH}", min_val=0.0, max_val=5.0)

    def idle(self):
        """AO -> bias (DC), so the amplifier sits at its operating point."""
        with self.nidaqmx.Task() as ao:
            self._add_ao(ao)
            ao.write(V_BIAS)

    def read_dc(self, seconds=0.1):
        """(input DC or None, OUT DC)"""
        with self.nidaqmx.Task() as ai:
            n = int(10e3 * seconds)
            self._add_ai(ai)
            ai.timing.cfg_samp_clk_timing(10e3, sample_mode=self.acq.FINITE, samps_per_chan=n)
            d = np.atleast_2d(np.asarray(ai.read(number_of_samples_per_channel=n, timeout=5.0)))
        return (None if AI_IN is None else float(d[0].mean())), float(d[-1].mean())

    def measure(self, f_req):
        fs, m, n_ao = plan(f_req)
        with self.nidaqmx.Task() as ao, self.nidaqmx.Task() as ai:
            self._add_ao(ao)
            ao.timing.cfg_samp_clk_timing(fs, sample_mode=self.acq.CONTINUOUS, samps_per_chan=n_ao)
            fs = ao.timing.samp_clk_rate                       # coerced to the timebase
            f = m * fs / n_ao
            k = np.arange(n_ao)
            ao.write(V_BIAS + AO_AMPLITUDE * np.sin(2 * np.pi * m * k / n_ao), auto_start=False)
            self._add_ai(ai)
            if AI_IN is None:
                # AI clocked by the AO update clock, armed before AO starts: sample k <-> update k
                n_skip, n_fit = capture_len(f, fs)
                ai.timing.cfg_samp_clk_timing(fs, source=f"/{self.dev}/ao/SampleClock",
                                              sample_mode=self.acq.FINITE, samps_per_chan=n_skip + n_fit)
                ai.start()
                ao.start()
                d = np.asarray(ai.read(number_of_samples_per_channel=n_skip + n_fit,
                                       timeout=(n_skip + n_fit) / fs + 5)).ravel()
                ao.stop()
                return analyze_single(f, np.arange(n_skip, n_skip + n_fit), d[n_skip:], fs)
            fs_ai = min(200e3, max(2e3, f * 100))
            n_skip, n_fit = capture_len(f, fs_ai)
            ai.timing.cfg_samp_clk_timing(fs_ai, sample_mode=self.acq.FINITE, samps_per_chan=n_fit)
            ai.timing.ai_conv_rate = CONV_RATE
            fs_ai, conv = ai.timing.samp_clk_rate, ai.timing.ai_conv_rate
            ao.start()
            time.sleep(n_skip / fs_ai)                          # let the output settle
            d = np.asarray(ai.read(number_of_samples_per_channel=n_fit, timeout=n_fit / fs_ai + 5))
            ao.stop()
        return analyze_two(f, np.arange(n_fit) / fs_ai, d[0], d[1], 1.0 / conv)


class SimBench:
    """Single-pole MCP6002 model (GBW 1.05 MHz, 3 mV offset, resistor tolerances, AI noise,
    DAC zero-order hold and a 0.4 us ADC delay in single-channel mode)."""

    def __init__(self):
        self.g = (1 + R2 * 1.004 / (R1 * 0.997))
        self.fp = 1.05e6 / self.g
        self.vos, self.trim = 3e-3, 0.0
        self.dac11 = V_BIAS
        self.delay = 0.4e-6
        self.rng = np.random.default_rng(1)

    def h(self, f):
        return self.g / ((1 + 1j * f / self.fp) * (1 + 1j * f / 4e6))

    def out_dc(self, vplus):
        # OUT = (V+ + Vos)(1+k) - V_R1 k with V_R1 = bias + trim; rail-to-rail 0.02..4.98 V
        k = self.g - 1
        return float(np.clip((vplus + self.vos) * self.g - (V_BIAS + self.trim) * k, 0.02, 4.98))

    def idle(self):
        pass

    def read_dc(self, seconds=0.1):
        vplus = V_BIAS * DIVIDER + self.dac11 * (1 - DIVIDER)
        return (None if AI_IN is None else V_BIAS), self.out_dc(vplus) + self.rng.normal(0, 2e-4)

    def measure(self, f_req):
        fs, m, n_ao = plan(f_req)
        f = m * fs / n_ao
        dc = self.out_dc(V_BIAS)
        time.sleep(0.05)
        if AI_IN is None:
            n_skip, n_fit = capture_len(f, fs)
            k = np.arange(n_skip, n_skip + n_fit)
            hz = np.sinc(f / fs) * np.exp(-1j * np.pi * f / fs) * self.h(f) * DIVIDER * AO_AMPLITUDE
            x = dc + abs(hz) * np.sin(2 * np.pi * f * (k / fs + self.delay) + np.angle(hz))
            return analyze_single(f, k, x + self.rng.normal(0, 3e-4, n_fit), fs)
        fs_ai = min(200e3, max(2e3, f * 100))
        _, n_fit = capture_len(f, fs_ai)
        t = np.arange(n_fit) / fs_ai
        th, h = self.rng.uniform(0, 2 * np.pi), self.h(f)
        x_in = V_BIAS + AO_AMPLITUDE * np.sin(2 * np.pi * f * t + th) + self.rng.normal(0, 3e-4, n_fit)
        x_out = (dc + AO_AMPLITUDE * DIVIDER * abs(h) * np.sin(2 * np.pi * f * (t + 1 / CONV_RATE) + th + np.angle(h))
                 + self.rng.normal(0, 3e-4, n_fit))
        return analyze_two(f, t, x_in, x_out, 1 / CONV_RATE)


# ════════════════════════════════════════════════════════════════
# Station bias (DAC80508 over the STM32)
# ════════════════════════════════════════════════════════════════

class StationBias:
    def __init__(self, sim, bench):
        self.sim, self.bench = sim, bench
        if not sim:
            from hardware.stm_dac80508 import initialize, set_voltage
            self.set_voltage = set_voltage
            initialize()

    def set(self, dac, v):
        if self.sim:
            if dac == BIAS_DAC:
                self.bench.dac11 = v
            elif dac == TRIM_DAC:
                self.bench.trim = v - V_BIAS
        else:
            self.set_voltage(dac[0], dac[1], v)

    def setup(self):
        self.set(BIAS_DAC, V_BIAS)
        if TRIM_DAC:
            self.set(TRIM_DAC, V_BIAS)
        self.bench.idle()
        time.sleep(0.2)
        _, out0 = self.bench.read_dc()
        print(f"  OUT at DC before trim: {out0:.4f} V  (input offset ~ {(out0 - V_BIAS) / G_NOMINAL * 1e3:+.2f} mV)")
        if TRIM_DAC:
            v_trim = V_BIAS + (out0 - V_BIAS) / (R2 / R1)
            self.set(TRIM_DAC, v_trim)
            time.sleep(0.2)
            _, out1 = self.bench.read_dc()
            print(f"  DAC {TRIM_DAC[0]}_{TRIM_DAC[1]} -> {v_trim:.4f} V;  OUT now {out1:.4f} V")
            out0 = out1
        if not 0.8 < out0 < 4.2:
            raise RuntimeError(f"OUT sits at {out0:.2f} V: check the wiring and the +5 V supply before the AC sweep")
        return out0


def dc_transfer(bias, bench, span=0.04, n=81):
    """Sweep DAC 1_1 (moves IN+ through Ra) and read OUT: shows gain and rail-to-rail swing."""
    rows = []
    for v in np.linspace(V_BIAS - span, V_BIAS + span, n):
        bias.set(BIAS_DAC, float(v))
        time.sleep(0.005)
        _, out = bench.read_dc(0.02)
        vplus = V_BIAS * DIVIDER + v * (1 - DIVIDER)
        rows.append((vplus - V_BIAS, out))
    bias.set(BIAS_DAC, V_BIAS)
    return np.array(rows)


# ════════════════════════════════════════════════════════════════
# GP (numpy) and adaptive refinement
# ════════════════════════════════════════════════════════════════

class GP:
    """RBF Gaussian process on x = log10(f), hyper-parameters by marginal likelihood."""

    def __init__(self, x, y):
        self.x = np.asarray(x, float)
        self.mu0, self.sd0 = float(np.mean(y)), float(np.std(y) or 1.0)
        self.y = (np.asarray(y, float) - self.mu0) / self.sd0
        best = None
        for ell in np.geomspace(0.08, 2.0, 25):
            for noise in (1e-4, 1e-3, 1e-2):
                ll = self._loglik(ell, noise)
                if best is None or ll > best[0]:
                    best = (ll, ell, noise)
        _, self.ell, self.noise = best
        self._factor()

    def _k(self, a, b, ell):
        return np.exp(-0.5 * (a[:, None] - b[None, :]) ** 2 / ell ** 2)

    def _loglik(self, ell, noise):
        k = self._k(self.x, self.x, ell) + noise * np.eye(len(self.x))
        try:
            lo = np.linalg.cholesky(k)
        except np.linalg.LinAlgError:
            return -np.inf
        alpha = np.linalg.solve(lo.T, np.linalg.solve(lo, self.y))
        return -0.5 * self.y @ alpha - np.log(np.diag(lo)).sum()

    def _factor(self):
        k = self._k(self.x, self.x, self.ell) + self.noise * np.eye(len(self.x))
        self.lo = np.linalg.cholesky(k)
        self.alpha = np.linalg.solve(self.lo.T, np.linalg.solve(self.lo, self.y))

    def predict(self, xs, full_cov=False):
        ks = self._k(xs, self.x, self.ell)
        mu = ks @ self.alpha
        v = np.linalg.solve(self.lo, ks.T)
        if full_cov:
            cov = self._k(xs, xs, self.ell) - v.T @ v
            return self.mu0 + self.sd0 * mu, self.sd0 ** 2 * cov
        var = np.clip(1.0 - np.sum(v ** 2, axis=0), 1e-12, None)
        return self.mu0 + self.sd0 * mu, self.sd0 * np.sqrt(var)


def next_frequency_gp(rows, target, lo, hi):
    x = np.log10([r["frequency_hz"] for r in rows])
    gp = GP(x, [r["gain_db"] for r in rows])
    grid = np.linspace(np.log10(lo), np.log10(hi), 400)
    mu, sd = gp.predict(grid)
    closeness = np.exp(-0.5 * ((mu - target) / 1.0) ** 2)
    score = sd / sd.max() + LAMBDA * closeness
    too_close = np.min(np.abs(grid[:, None] - x[None, :]), axis=1) < MIN_SPACING_DEC
    score[too_close] = -np.inf                 # spread the points around the crossing
    return float(10 ** grid[np.argmax(score)])


def f3db_posterior(rows, target, lo=None, hi=None, samples=400):
    x = np.log10([r["frequency_hz"] for r in rows])
    gp = GP(x, [r["gain_db"] for r in rows])
    grid = np.linspace(x.min(), x.max(), 300)
    mu, cov = gp.predict(grid, full_cov=True)
    rng = np.random.default_rng(0)
    draws = rng.multivariate_normal(mu, cov + 1e-9 * np.eye(len(grid)), size=samples, method="cholesky")
    f3 = []
    for d in draws:
        idx = np.where((d[:-1] >= target) & (d[1:] < target))[0]
        if len(idx):
            i = idx[0]
            frac = (d[i] - target) / (d[i] - d[i + 1])
            f3.append(10 ** (grid[i] + frac * (grid[i + 1] - grid[i])))
    mean, sd = gp.predict(grid)
    return grid, mean, sd, np.array(f3)


def refine_ax(measure_fn, rows, target, lo, hi, n):
    """Same Ax setup as adaptivesweep.py: minimise (gain - target)^2 over log10(f)."""
    from ax.api.client import Client
    from ax.api.configs import RangeParameterConfig
    client = Client()
    client.configure_experiment(name=f"MCP6002_{datetime.now():%H%M%S}", parameters=[
        RangeParameterConfig(name="log10_frequency", parameter_type="float",
                             bounds=(float(np.log10(lo)), float(np.log10(hi))))])
    client.configure_optimization(objective="-1 * target_loss")
    for r in rows:
        if lo <= r["frequency_hz"] <= hi:
            idx = client.attach_trial(parameters={"log10_frequency": float(np.log10(r["frequency_hz"]))})
            client.complete_trial(trial_index=idx, raw_data={"target_loss": float((r["gain_db"] - target) ** 2)})
    for i in range(n):
        trials = client.get_next_trials(max_trials=1)
        if not trials:
            break
        idx, params = next(iter(trials.items()))
        r = measure_fn(10 ** float(params["log10_frequency"]), "adaptive")
        client.complete_trial(trial_index=idx, raw_data={"target_loss": float((r["gain_db"] - target) ** 2)})


def refine_gp(measure_fn, rows, target, lo, hi, n):
    for i in range(n):
        measure_fn(next_frequency_gp(rows, target, lo, hi), "adaptive")


# ════════════════════════════════════════════════════════════════
# Run, plot, save
# ════════════════════════════════════════════════════════════════

def single_pole_fit(rows, fit_delay):
    """G / (1 + j f/f_p), times exp(j 2 pi f tau) when the phase carries an unknown fixed
    timing offset tau (single-channel mode). Returns G, f_p, tau."""
    from scipy.optimize import least_squares
    f = np.array([r["frequency_hz"] for r in rows])
    h = np.array([r["gain_vv"] * np.exp(1j * np.radians(r["phase_raw_deg"])) for r in rows])

    def res(p):
        model = p[0] / (1 + 1j * f / 10 ** p[1])
        if fit_delay:
            model = model * np.exp(2j * np.pi * f * p[2] * 1e-6)
        e = (model - h) / np.abs(h)
        return np.concatenate([e.real, e.imag])

    p0 = [abs(h[0]), np.log10(1e4)] + ([0.0] if fit_delay else [])
    sol = least_squares(res, p0)
    tau = sol.x[2] * 1e-6 if fit_delay else 0.0
    return float(sol.x[0]), float(10 ** sol.x[1]), float(tau)


def remove_delay(rows, tau):
    for r in rows:
        r["phase_deg"] = wrap(r["phase_raw_deg"] - 360.0 * r["frequency_hz"] * tau)


def run(args):
    sim = args.sim
    bench = SimBench() if sim else NIBench()
    print("Stage 0: bias from the station DACs")
    bias = StationBias(sim, bench)
    bias.setup()
    dc_rows = None
    if args.dc:
        print("DC transfer sweep (DAC 1_1 moves IN+ by ±40 mV)...")
        dc_rows = dc_transfer(bias, bench)
        bias.setup()

    rows = []

    def measure(f, stage):
        r = bench.measure(f)
        r.update(stage=stage, n=len(rows) + 1)
        rows.append(r)
        print(f"  {stage:9s} {r['frequency_hz']:10.1f} Hz  gain {r['gain_db']:7.3f} dB  phase {r['phase_deg']:8.2f} deg"
              f"  OUT {r['amp_out_v']:.3f} Vpk  r2 {min(r['r2_in'], r['r2_out']):.4f}")
        if min(r["r2_in"], r["r2_out"]) < 0.98:
            print("    warning: poor sine fit (noise, clipping or a loose wire?)")
        return r

    print("Stage 1: passband")
    for f in PASSBAND_HZ:
        measure(f, "passband")
    g0 = float(np.mean([r["gain_db"] for r in rows]))
    target = g0 - 3.0
    print(f"  passband gain {g0:.3f} dB ({10 ** (g0 / 20):.2f} V/V, nominal {G_NOMINAL:.0f}); target {target:.3f} dB")

    print("Stage 2: coarse log sweep")
    for f in np.geomspace(*COARSE_HZ):
        measure(float(f), "coarse")

    print("Stage 3: bracket")
    pts = sorted(rows, key=lambda r: r["frequency_hz"])
    lo, hi = COARSE_HZ[0], COARSE_HZ[1]
    for a, b in zip(pts, pts[1:]):
        if a["gain_db"] >= target > b["gain_db"]:
            lo, hi = a["frequency_hz"] / 1.3, b["frequency_hz"] * 1.3
            break
    print(f"  -3 dB crossing between {lo:.0f} and {hi:.0f} Hz")

    use_ax = args.refiner == "ax"
    if args.refiner == "auto":
        try:
            import ax  # noqa: F401
            use_ax = True
        except Exception:
            use_ax = False
    print(f"Stage 4: adaptive refinement with {'Ax / BoTorch' if use_ax else 'built-in GP (sigma + lambda*closeness)'}"
          f", {BO_MEASUREMENTS} measurements")
    (refine_ax if use_ax else refine_gp)(measure, rows, target, lo, hi, BO_MEASUREMENTS)

    print("Stage 5: analysis")
    grid, mean, sd, f3 = f3db_posterior(rows, target)
    g_fit, fp, tau = single_pole_fit(rows, AI_IN is None)
    remove_delay(rows, tau)
    summary = dict(g0_db=g0, target_db=target, f3db_hz=float(np.median(f3)), f3db_lo=float(np.percentile(f3, 2.5)),
                   f3db_hi=float(np.percentile(f3, 97.5)), fp_hz=fp, gain_fit=g_fit, gbw_hz=g_fit * fp,
                   delay_us=tau * 1e6, n=len(rows), refiner="Ax/BoTorch" if use_ax else "built-in GP",
                   mode="AO commanded input" if AI_IN is None else "measured input")
    print(f"  f-3dB = {summary['f3db_hz'] / 1e3:.3f} kHz  (95%: {summary['f3db_lo'] / 1e3:.3f} - "
          f"{summary['f3db_hi'] / 1e3:.3f} kHz) from {len(rows)} measurements")
    print(f"  single-pole fit: G = {g_fit:.2f} V/V, f_p = {fp / 1e3:.3f} kHz  ->  GBW = {g_fit * fp / 1e6:.3f} MHz "
          f"(datasheet 1 MHz typ)")
    if AI_IN is None:
        print(f"  single-channel mode: ADC timing offset {tau * 1e6:.2f} us fitted and removed from the phase")

    dense = None
    if args.dense:
        print("Dense reference sweep...")
        dense = [bench.measure(float(f)) for f in np.geomspace(*DENSE_HZ)]
        remove_delay(dense, tau)
    bench.idle()
    return rows, dense, dc_rows, (grid, mean, sd, f3), summary


def plot(rows, dense, dc_rows, post, s, path, sim):
    import matplotlib
    if not os.environ.get("DISPLAY") and sys.platform.startswith("linux"):
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    grid, mean, sd, f3 = post
    colors = {"passband": "#7f7f7f", "coarse": "#1f77b4", "adaptive": "#ff7f0e"}
    ncol = 2 if dc_rows is not None else 1
    fig = plt.figure(figsize=(13 if ncol == 2 else 9.5, 9))
    gs = fig.add_gridspec(3, ncol, height_ratios=[3, 2, 1.3], width_ratios=[2.2, 1] if ncol == 2 else [1],
                          hspace=0.12, wspace=0.22)
    axg = fig.add_subplot(gs[0, 0])
    axp = fig.add_subplot(gs[1, 0], sharex=axg)
    axh = fig.add_subplot(gs[2, 0], sharex=axg)
    fg = 10 ** grid
    fp_model = s["gain_fit"] / (1 + 1j * fg / s["fp_hz"])

    if dense:
        axg.plot([d["frequency_hz"] for d in dense], [d["gain_db"] for d in dense], "-", color="#cccccc", lw=4,
                 label=f"dense sweep ({len(dense)} pts)", zorder=1)
        axp.plot([d["frequency_hz"] for d in dense], [d["phase_deg"] for d in dense], "-", color="#cccccc", lw=4, zorder=1)
    axg.fill_between(fg, mean - 1.96 * sd, mean + 1.96 * sd, color="#ff7f0e", alpha=0.15, label="GP 95% band")
    axg.plot(fg, mean, color="#ff7f0e", lw=1.5, label="GP mean")
    axg.plot(fg, 20 * np.log10(np.abs(fp_model)), ":", color="k", lw=1.3, label="single-pole fit")
    axp.plot(fg, np.degrees(np.angle(fp_model)), ":", color="k", lw=1.3)
    for stage, c in colors.items():
        sel = [r for r in rows if r["stage"] == stage]
        if sel:
            axg.plot([r["frequency_hz"] for r in sel], [r["gain_db"] for r in sel], "o", color=c, ms=6,
                     mec="white", mew=0.8, label=f"{stage} ({len(sel)})", zorder=5)
            axp.plot([r["frequency_hz"] for r in sel], [r["phase_deg"] for r in sel], "o", color=c, ms=5,
                     mec="white", mew=0.8, zorder=5)
    axg.axhline(s["target_db"], color="#d62728", ls="--", lw=1)
    axg.text(fg[0] * 1.1, s["target_db"] - 1.2, f"target G0 - 3 dB = {s['target_db']:.2f} dB", color="#d62728",
             fontsize=9, va="top")
    for ax in (axg, axp):
        ax.axvspan(s["f3db_lo"], s["f3db_hi"], color="#d62728", alpha=0.12)
        ax.axvline(s["f3db_hz"], color="#d62728", lw=1)
    axg.set_xscale("log")
    axg.set_ylabel("Gain (dB)")
    axp.set_ylabel("Phase (deg)")
    axp.axhline(-45, color="#999999", lw=0.8, ls="--")
    axg.legend(loc="lower left", fontsize=8, ncol=2)
    title = (f"MCP6002 non-inverting, G = 1 + R2/R1 = {G_NOMINAL:.0f}"
             f"{'  [simulated]' if sim else ''}\n"
             f"f-3dB = {s['f3db_hz'] / 1e3:.2f} kHz (95% {s['f3db_lo'] / 1e3:.2f}-{s['f3db_hi'] / 1e3:.2f} kHz) from "
             f"{s['n']} measurements ({s['refiner']}),  GBW = {s['gbw_hz'] / 1e6:.2f} MHz"
             + (f"\nAO{AO_CH} drive, OUT on ai{AI_OUT} only; phase: {s['delay_us']:.2f} us ADC offset removed"
                if AI_IN is None else f"\nAO{AO_CH} drive, input on ai{AI_IN}, OUT on ai{AI_OUT}"))
    axg.set_title(title, fontsize=11)
    for r in rows:
        axh.plot(r["frequency_hz"], r["n"], "o", color=colors[r["stage"]], ms=5)
    axh.axvline(s["f3db_hz"], color="#d62728", lw=1)
    axh.set_ylabel("measurement #")
    axh.set_xlabel("Frequency (Hz)")
    axh.invert_yaxis()
    for ax in (axg, axp, axh):
        ax.grid(True, which="both", alpha=0.25)
    plt.setp(axg.get_xticklabels(), visible=False)
    plt.setp(axp.get_xticklabels(), visible=False)

    if dc_rows is not None:
        axd = fig.add_subplot(gs[:, 1])
        dx, dy = dc_rows[:, 0] * 1e3, dc_rows[:, 1]
        lin = (dy > 0.5) & (dy < 4.5)
        k, b = np.polyfit(dx[lin] / 1e3, dy[lin], 1)
        axd.plot(dx, dy, "o-", color="#2ca02c", ms=3, lw=1)
        axd.plot(dx[lin], k * dx[lin] / 1e3 + b, "k:", lw=1.2)
        axd.set_xlabel("IN+ - bias (mV)")
        axd.set_ylabel("OUT (V)")
        axd.set_title(f"DC transfer: slope {k:.1f} V/V\nswing {dy.min():.2f} - {dy.max():.2f} V (rail-to-rail)",
                      fontsize=11)
        axd.grid(True, alpha=0.25)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    print(f"Saved {path}")
    if os.environ.get("DISPLAY") or not sys.platform.startswith("linux"):
        plt.show()


def save_csv(rows, s, path):
    keys = ["n", "stage", "frequency_hz", "gain_db", "gain_vv", "phase_deg", "phase_raw_deg", "amp_in_v",
            "amp_out_v", "dc_out_v",
            "r2_in", "r2_out"]
    with open(path, "w", newline="") as f:
        f.write("# MCP6002 Bode: " + "; ".join(f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}"
                                              for k, v in s.items()) + "\n")
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sim", action="store_true", help="simulated amplifier, no hardware")
    ap.add_argument("--dc", action="store_true", help="also sweep the DC transfer curve")
    ap.add_argument("--dense", action="store_true", help="also run a dense reference sweep")
    ap.add_argument("--refiner", choices=("auto", "ax", "gp"), default="auto",
                    help="adaptive step: Ax/BoTorch (as in the capstone) or the built-in GP")
    args = ap.parse_args()
    os.makedirs(RESULTS, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    rows, dense, dc_rows, post, s = run(args)
    base = os.path.join(RESULTS, f"mcp6002_bode_{stamp}")
    save_csv(rows, s, base + ".csv")
    plot(rows, dense, dc_rows, post, s, base + ".png", args.sim)


if __name__ == "__main__":
    main()

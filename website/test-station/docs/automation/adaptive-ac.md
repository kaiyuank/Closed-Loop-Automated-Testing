---
id: adaptive-ac
title: Adaptive AC Analysis
sidebar_label: Adaptive AC Analysis
sidebar_position: 3
---

# Adaptive AC Analysis

## Overview

A fixed dense sweep spends most of its points where the response is flat. The adaptive sweep instead fits a Gaussian-process (GP) model of gain versus log-frequency, built with [Ax](https://ax.dev/), and uses the measurements taken so far to choose each new frequency. New measurements concentrate around the amplifier's −3 dB crossing, which is the quantity the sweep is meant to find.

The method is target-guided: the −3 dB target sets where to search, and within that region the next frequency is the one where the model is least certain and the gain is changing fastest.

![Adaptive sweep in progress](/img/capstone/adaptive_gp_snapshot.png)

*Adaptive sweep in progress: measured points (orange) cluster at the −3 dB target (dashed). GP mean and 95% interval in blue; the dotted line is the next frequency chosen.*

## Demonstration setup

| Item | Value |
| --- | --- |
| Device | LM741 non-inverting amplifier, Rg = 1 kΩ, Rf = 10 kΩ |
| Nominal closed-loop gain | 11 V/V (20.83 dB) |
| Frequency range | 100 Hz to 1 MHz |
| Stimulus | External function generator under Python control |
| Reference | Dense logarithmic sweep under the same conditions |

The LM741 served as the initial validation device before the target DUTs.

## How the sweep works

1. **Measure the passband and set the −3 dB target.** Three passband measurements establish the nominal gain.
2. **Short coarse sweep.** Ten points locate the cutoff region and define the search window.
3. **GP adds points near the crossing.** Eighteen frequencies are chosen one at a time by the selection rule below.
4. **Verify the crossing with a local sweep.** Seven local measurements confirm the final −3 dB frequency.

The four stages use **3 + 10 + 18 + 7 = 38** physical measurements. Each GP step is one turn of a closed loop:

**Propose frequency → Measure response → Update model → Select next frequency**

![Adaptive Bayesian sweep selecting frequency points](/img/adaptive-ac/adaptive_ac_replay.gif)

## Selection rule

Gain is modeled as a function of `u = log10 f`:

```text
Model:       g(u) | Dₙ ~ N( μₙ(u), σₙ²(u) ),   u = log10 f

Next point:  uₙ₊₁ = argmax [ σₙ(u) + λ·cₙ(u) ]
             over u near the −3 dB crossing

  σₙ(u)  model uncertainty (GP standard deviation)
  cₙ(u)  local response change, |dμₙ/du|
  Both terms are normalized; λ sets their balance.
```

The −3 dB target sets where to search; uncertainty and response change pick the point within that region. In Ax terms, frequency (on a log scale) is the experiment parameter: Ax proposes a frequency, the test system measures gain and phase, the result returns to Ax, and the model is updated before the next proposal. The GP stage stops when the bandwidth estimate becomes stable, and the local sweep then verifies the crossing.

## Results

| Metric | Dense sweep | Adaptive sweep | Difference |
| --- | ---: | ---: | ---: |
| Physical measurements | 100 | 38 | 62.0% fewer |
| Acquisition time | 43.75 s | 17.11 s | 60.9% less (2.56× faster) |
| Passband gain | 20.889 dB | 20.892 dB | 0.003 dB |
| −3 dB bandwidth | 74.925 kHz | 75.020 kHz | 0.127% |
| Phase at bandwidth | −46.378° | −46.348° | 0.030° |

The values use the matched 100 Hz to 1 MHz comparison range. The GP's own bandwidth estimate was 75.135 kHz (median), with a 95% interval of 74.820 to 75.450 kHz; the verified crossing of 75.020 kHz lies inside that interval.

![Dense and adaptive AC sweep comparison](/img/adaptive-ac/dense_vs_adaptive_bode.png)

The adaptive sweep reduced both the number of measurements and the acquisition time by about 61–62%, while closely reproducing the dense-sweep gain, phase, and bandwidth.

## Bandwidth convergence

The model's bandwidth estimate settles near the independently verified −3 dB result as adaptive measurements are added.

![Adaptive bandwidth estimate convergence](/img/adaptive-ac/adaptive_bandwidth_convergence.png)

## Test Station Version

The same method also runs on the test station in the [Amplifier Bode](../gui/amplifier-bode) window. NI AO1 drives the sine and NI AI0 reads the output, so no function generator or oscilloscope is needed. The window uses a two-phase rule: it first places points where the model is most uncertain, then places points around the −3 dB crossing.

```text
Explore:      u = argmax [ σn/max σn · (1 + λ·|dμn/du| / max) ]       whole sweep
−3 dB focus:  u = argmax [ σn/max σn + γ·exp(−(μn − target)² / 2w²) ]  −3 dB bracket

Defaults: λ = 1, γ = 1, w = 1 dB
```

| Item | Value |
| --- | --- |
| Device | MCP6002 non-inverting amplifier, nominal gain 101 |
| Measurements | 3 passband + 10 coarse + 15 explore + 10 focus = 38 |
| −3 dB bandwidth | 10.21 kHz (95% interval 10.19 to 10.22 kHz) |

## Reuse

The same pipeline applies to other amplifiers and post-tapeout devices by changing the test configuration and search range. It can be run from the [Measurement Launcher GUI](./measurement-launcher) with bench instruments, or from the [Amplifier Bode](../gui/amplifier-bode) window on the test station. The next step is to apply the fixed and adaptive workflows to AC PSRR.

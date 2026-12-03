---
id: automation-overview
title: Automated Test Pipeline
sidebar_label: Automated Test Pipeline
sidebar_position: 1
---

# Automated Test Pipeline

## Overview

Every test is a reusable Python routine with the same structure, so it can be re-run on a new device by changing parameters only. The routines run on the [unified Python control layer](./python-control), which drives the test-station board and bench instruments from one script.

**Configure → Set bias + stimulus → Acquire → Analyze → Save data + plots**

1. **Configure:** choose the device, channels, limits, and sweep settings.
2. **Set bias + stimulus:** program the DACs and, where needed, the external function generator.
3. **Acquire:** read the ADCs, the TIA, the STM32 burst ADC, or a bench instrument.
4. **Analyze:** extract the device parameters and check them against the expected range.
5. **Save data + plots:** store raw data, a summary, and plots for every run.

## Test library

| Test | What it extracts | Status |
| --- | --- | --- |
| MOSFET | Transfer and output curves, Vth, gm, body diode | Implemented |
| Op-amp DC | Gain, offset, output swing, common-mode range, input bias current, DC PSRR | Implemented |
| Op-amp transient | Slew rate, rise time, overshoot, settling | Implemented |
| Op-amp AC | Adaptive Bode sweep: gain, phase, bandwidth | Implemented |
| Noise, AC PSRR | Noise density, supply rejection vs. frequency | In progress |

Scripts, extracted parameters, and output files for each routine are listed in [Measurements Overview](../measurements/measurements-overview).

## Closed-loop testing

Each result guides the next step. This happens at two levels:

| Level | What the earlier result sets | Status |
| --- | --- | --- |
| Within an AC sweep | The points already measured choose the next frequency ([Adaptive AC analysis](./adaptive-ac)) | Implemented |
| Across tests | A DC sweep finds the linear region, which sets the AC bias point and input amplitude; the measured bandwidth sets the frequency range and sampling for later transient and noise tests | In progress |

In the full sequence, safety checks run first and conservative limits apply throughout. An out-of-range or inconsistent result stops the sequence and keeps the data, rather than letting an unsafe configuration continue.

## Development status

| Capability | Status |
| --- | --- |
| DC characterization routines | Implemented |
| Transient characterization routines | Implemented |
| DC PSRR | Implemented |
| Adaptive AC frequency sweep | Implemented and compared with a dense sweep |
| Measurement Launcher GUI | Basic framework working |
| AC PSRR and noise workflows | In progress |
| Integrated multi-test closed-loop sequence | In progress |

## Next steps

- Finish the noise and AC PSRR workflows.
- Integrate all tests into one closed-loop sequence, so earlier results set later test conditions.
- Add plotting and presets to the [Measurement Launcher GUI](./measurement-launcher).

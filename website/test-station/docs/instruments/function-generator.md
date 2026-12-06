---
id: function-generator
title: Function Generator
sidebar_label: Function Generator
sidebar_position: 3
---

# Function Generator

## Overview

The function generator (AFG) provides the AC stimulus that the board does not: sine sweeps for Bode and AC PSRR tests, square and pulse edges for step-response tests, and arbitrary waveforms. Keeping the broadband source off the precision PCB also keeps its switching noise away from the analog layout.

## Basics

- **Amplitude and load.** The amplitude is set in Vpp *into the load the generator assumes*. The output has a 50 Ω source resistance. If the generator is set to 50 Ω but drives a high-impedance input (a DUT pin or a 1 MΩ scope input), the actual voltage is **twice** the set value. `initialize()` sets the load to **High Z**, so the set value is what appears at a high-impedance input. Use `set_load(50)` when the output drives a 50 Ω termination.
- **Offset** adds a DC level. The peak voltage, |offset| + Vpp/2, must stay inside the output limit; for the AFG2021 this is 20 Vpp and ±10 V into High Z, and the library checks it before sending.
- **Burst** plays N cycles, once or repeated at an interval. **Sweep** ramps the frequency linearly or logarithmically over a set time.
- **Arbitrary** waveforms are one period of samples, repeated at the set frequency.

## Supported Models

| Brand | Models |
| --- | --- |
| Tektronix | AFG1000, AFG2000, AFG3000, AFG31000 |
| Keysight / Agilent | 33500B, 33600A, EDU33210; 33210A / 33220A / 33250A |
| Rigol | DG800 to DG5000 |
| Siglent | SDG800 to SDG6000X |

One- and two-channel models are both supported; channels are numbered from 1. Bench use so far is on the **Tektronix AFG2021**.

## Python API

```python
import instruments as inst

afg = inst.connect("afg")

# 1 kHz sine, 1 Vpp, 0 V offset, output on
afg.sine(1e3, vpp=1.0, offset=0.0)

# Other shapes
afg.square(1e3, 2.0, duty=50)
afg.ramp(500, 1.0, symmetry=20)
afg.triangle(500, 1.0)
afg.pulse(1e3, 3.3, offset=1.65, width=50e-6)
afg.noise(0.5)
afg.dc(1.5)

# One period of your own waveform, repeated at 100 Hz
afg.arbitrary(samples, frequency=100, vpp=2.0)

# Burst: 5 cycles once, or 5 cycles every 10 ms
afg.sine(1e3, 1.0, cycles=5)
afg.sine(1e3, 1.0, cycles=5, interval=0.01)

# On for 2 s, then off
afg.sine(1e3, 1.0, duration=2.0)

# Log sweep from 100 Hz to 10 kHz in 1 s, then stop sweeping
afg.sweep(100, 10e3, time=1.0, spacing="log")
afg.sweep_off()

# Change one setting without changing the others
afg.set_frequency(2e3)
afg.set_amplitude(0.5)
afg.set_offset(0.1)
afg.set_phase(90)

# Load: "highz" or 50 ohm
afg.set_load("highz")
afg.set_load(50)

# Output on/off; all channels off
afg.output(True)
afg.output(False)
afg.all_off()

# Current settings of channel 1
print(afg.state(1))
```

Every waveform function takes `channel=` (default 1) and `on=` (default `True`).

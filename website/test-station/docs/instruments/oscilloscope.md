---
id: oscilloscope
title: Oscilloscope
sidebar_label: Oscilloscope
sidebar_position: 2
---

# Oscilloscope

## Overview

The oscilloscope captures signals that are too fast or too wide-band for the on-board ADCs, such as step responses, AC sweeps above the NI DAQ rate, and the output of the external function generator. The scope's own measurements (frequency, peak-to-peak, phase, and so on) are read as numbers, and full waveforms are read back as numpy arrays.

## Basics

- **Vertical:** V/div, offset or position, DC or AC coupling, probe attenuation, and an optional 20 MHz bandwidth limit that lowers noise on slow signals.
- **Horizontal:** s/div and record length set the sample rate. With 10 divisions on screen, sample rate = record length / (10 × s/div). A longer record keeps the sample rate high at slow time bases, but takes longer to transfer.
- **Trigger:** an edge trigger has a source, level, and slope. *Auto* mode keeps acquiring without a trigger; *Normal* waits for one.
- **Acquisition mode:** *Sample* stores raw points. *Average* averages repeated acquisitions of a repetitive signal. *High-res* averages neighboring samples within one acquisition for more vertical resolution at a lower bandwidth. *Peak detect* keeps narrow glitches at slow time bases.
- **Measurements** are computed by the scope from the acquired record. Reading a measurement is much faster than transferring a waveform. A value is only valid when enough of the signal is on screen, for example at least one full cycle for frequency.

## Supported Models

| Brand | Models |
| --- | --- |
| Tektronix | MDO3000 / MDO4000, MSO/DPO2000–4000, 3 Series MDO, TBS1000C / TBS2000 |
| Tektronix | 2 Series MSO, 4 / 5 / 6 Series MSO |
| Tektronix | TDS1000 / 2000 / 3000, TPS2000, TBS1000 / TBS1000B |
| Keysight / Agilent | InfiniiVision X-Series (EDUX1052, DSOX1000–4000) |
| Rigol | DS1000Z, DS2000, MSO5000, DS/MSO7000, MSO8000, DHO800–DHO4000 |
| Siglent | SDS800X HD, SDS1000X HD, SDS2000X Plus / HD, SDS3000X HD, SDS5000X, SDS6000 |
| Siglent | SDS1000X-E, SDS1000X, SDS2000X-E |

The three Tektronix rows and the two Siglent rows use different command sets; the library picks the right one from `*IDN?`. Bench use so far is on the **Tektronix MDO3024**.

## Python API

```python
import instruments as inst

scope = inst.connect("scope")

# Run, stop, autoset, or force a trigger
scope.run()
scope.stop()
scope.autoset()
scope.force_trigger()

# One acquisition: arm and wait for the trigger
scope.single()

# Channel 1: 0.5 V/div, DC coupling, 10x probe, 20 MHz bandwidth limit
scope.channel(1, scale=0.5, coupling="DC", probe=10, bandwidth="20M", on=True)

# 200 us/div with a 10k-point record
scope.timebase(scale=200e-6, record_length=10_000)

# Edge trigger on CH1 at 0 V, rising, auto mode
scope.trigger(source=1, level=0.0, slope="rise", mode="auto")

# Trigger level at 50 % of the signal
scope.trigger_level_50()

# Acquisition mode: "sample", "average", "hires", or "peak"
scope.acquisition("average", averages=16)

# One measurement (None if the scope has no value)
f = scope.measure("freq", 1)
vpp = scope.measure("pk2pk", 1)

# Two-channel measurement: phase between CH1 and CH2
ph = scope.measure("phase", 1, 2)

# Several measurements at once: freq, pk2pk, amplitude, mean, rms
values = scope.measure_all(1)

# Waveform of CH1: numpy arrays in s and V, t = 0 at the trigger
t, v = scope.read_waveform(1)

# CH1 and CH2 from the same acquisition, saved to CSV
waves = scope.capture([1, 2], single=True)
scope.save_capture("capture.csv", waves)

# Screen image and current settings
scope.screenshot("screen.png")
print(scope.state())
```

Measurement names: `freq`, `period`, `pk2pk`, `amplitude`, `mean`, `rms`, `crms`, `max`, `min`, `high`, `low`, `rise`, `fall`, `pduty`, `nduty`, `pwidth`, `nwidth`, `povershoot`, `novershoot`, `phase`, `delay`.

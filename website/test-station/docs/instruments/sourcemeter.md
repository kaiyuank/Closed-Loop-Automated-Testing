---
id: sourcemeter
title: SourceMeter (SMU)
sidebar_label: SourceMeter (SMU)
sidebar_position: 6
---

# SourceMeter (SMU)

## Overview

A SourceMeter (SMU) sources a voltage and measures the current, or sources a current and measures the voltage, in one instrument. It is used for I–V curves, leakage, and small bias currents. On this project the **Keithley 2450** is the current reference for the [TIA](../subsystems/tia/index.md) calibration in `hardware/tia.py`.

## Basics

- **Source and measure.** When sourcing voltage, the SMU measures current; when sourcing current, it measures voltage.
- **Limit (compliance).** The limit caps the measured quantity, for example at most 1 mA while sourcing 1 V. If the DUT reaches the limit, the SMU holds it there, which protects the DUT.
- **Four quadrants.** The SMU can source or sink power at either polarity, so it can also act as a load.
- **NPLC** sets the integration time, the same as on a [multimeter](./multimeter).

## Supported Models

| Brand | Models |
| --- | --- |
| Keithley | 2450, 2460, 2461, 2470 |
| Keithley | 2400 series (2400, 2401, 2410, 2420, 2430, 2440) |

The two rows use different limit commands; the library picks the right one from `*IDN?`. The 2450 must use the SCPI command set.

## Python API

```python
import numpy as np
import instruments as inst

smu = inst.connect("smu")

# Source 1 V with a 1 mA current limit, output on
smu.source_voltage(1.0, current_limit=1e-3)

# Measured current in A
i = smu.read()

# Change the source level
smu.set_level(2.0)

# Source 1 uA with a 5 V voltage limit, then read the voltage
smu.source_current(1e-6, voltage_limit=5)
v = smu.read()

# I-V sweep: 0 to 1 V in 21 steps; the output is turned off at the end
v, i = smu.iv_sweep(np.linspace(0, 1, 21), current_limit=1e-3)

# Output off and current settings
smu.output(False)
print(smu.state())
```

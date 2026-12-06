---
id: multimeter
title: Multimeter
sidebar_label: Multimeter
sidebar_position: 4
---

# Multimeter

## Overview

A bench multimeter (DMM) is the reference for slow, precise readings. On this project the **Keithley DAQ6510** checks the board when an on-board reading is near its noise limit; the [DAC characterization](../subsystems/dac/characterization) and [ADC characterization](../subsystems/adc/characterization) use it this way.

## Basics

- **NPLC** is the integration time in power-line cycles (1 PLC = 16.7 ms at 60 Hz). A longer integration lowers noise and rejects 60 Hz pickup, but each reading takes longer.
- **Range:** `AUTO` picks a range for each reading. A fixed range is faster and avoids range changes in the middle of a sweep.
- **4-wire resistance** uses separate sense leads, so lead and contact resistance drop out. Use it for low resistances.
- **Averaging** many readings lowers random noise further. `average()` returns the mean and standard deviation; `read_many()` returns every reading.

## Supported Models

| Brand | Models |
| --- | --- |
| Keithley | DMM6500, DAQ6510, DMM7510; 2000, 2001, 2010, 2100, 2110 |
| Keysight / Agilent | 34401A, 3441x, 3446x, 3447x, EDU34450A |
| Siglent | SDM3045X, SDM3055, SDM3065X |
| Tektronix | DMM4040, DMM4050 |
| Fluke | 8845A, 8846A |

## Python API

```python
import instruments as inst

dmm = inst.connect("dmm")

# One reading with auto range
v = dmm.measure_vdc()

# Fixed 10 V range, 10 PLC integration
v = dmm.measure_vdc(range=10, nplc=10)

# Other functions
dmm.measure_vac()
dmm.measure_idc()
dmm.measure_iac()
dmm.measure_resistance(four_wire=True)
dmm.measure_frequency()

# Configure once, then read many times
dmm.configure("vdc", range="AUTO", nplc=1)
v = dmm.read()

# 100 readings (numpy array), or the mean and standard deviation of 50
readings = dmm.read_many(100)
v_mean, v_std = dmm.average(50)

# Current function, unit, and settings
print(dmm.function(), dmm.unit())
print(dmm.state())
```

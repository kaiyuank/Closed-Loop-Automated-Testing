---
id: power-supply
title: Power Supply
sidebar_label: Power Supply
sidebar_position: 5
---

# Power Supply

## Overview

A programmable bench supply powers the DUT and reads back its voltage and current, so a script can set the supply rails, check the supply current, and step a rail for a DC PSRR test.

## Basics

- **Constant voltage / constant current.** The supply holds the set voltage until the load draws the current limit, then holds the current instead and lets the voltage drop. Setting the current limit just above the expected DUT current protects the DUT from a wiring mistake.
- **Channels.** Multi-output supplies are numbered CH1, CH2, CH3. Some have a fixed or switch-selected output that cannot be programmed (for example the SPD3303X CH3), so it is not counted.
- **Readback** is measured at the output terminals. The voltage at the DUT is lower by the drop across the leads at high current.

## Supported Models

| Brand | Models | Outputs |
| --- | --- | --- |
| Keysight / Agilent | E36300 series, EDU36311A, E3631A, E364x | 1–3 |
| Rigol | DP700, DP800, DP900 | 1–3 |
| Siglent | SPD3303X, SPD1000X | 1–2 |
| Keithley | 2220, 2230, 2231A | 2–3 |
| Tektronix | PWS2000, PWS4000 | 1 |

## Python API

```python
import instruments as inst

psu = inst.connect("psu")

# CH1: 5 V with a 100 mA current limit, output on
psu.set(5.0, current=0.1, channel=1, on=True)

# Change one setting of CH2
psu.set_voltage(3.3, 2)
psu.set_current(0.05, 2)

# Output on/off; all outputs off
psu.output(True, 1)
psu.output(False, 1)
psu.all_off()

# Readback at the output terminals (V, A, W)
v = psu.measure_voltage(1)
i = psu.measure_current(1)
p = psu.measure_power(1)

# Settings, output state, and readback of one output
print(psu.state(1))
```

`initialize()` does not switch the outputs, so connecting to a supply that already powers a DUT leaves the DUT on.

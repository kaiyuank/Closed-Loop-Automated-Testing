---
id: python-control
title: Unified Python Control
sidebar_label: Unified Python Control
sidebar_position: 2
---

# Unified Python Control

## Overview

Every part of a test runs from Python on the host PC. The test-station board connects over USB through either the **NI USB-6212** or the **STM32H743**, and bench instruments join the same script through **PyVISA** and **pySerial**. A test routine therefore sets bias, applies a stimulus, reads voltages and currents, and saves results without switching between instrument programs.

![Host PC running Python test scripts that control the test-station PCB and external instruments, both connected to the DUT](/img/capstone/python_control_flow.svg)

## What the board covers

The board is fully scripted in Python: bias, voltage and current readout, digital I/O, and transient capture. Putting these functions on one board reduces the bench instruments a test needs, for example fewer DMMs and bias sources, and makes setup faster.

| Function | Hardware | Python path |
| --- | --- | --- |
| Programmable bias | DAC80508 ×5 (40 outputs, 16-bit, 0–5 V) | NI USB-6212 or STM32, selected by jumper |
| Precision voltage | ADS131A04 ×2 (8 differential inputs, 24-bit) | STM32 → USB CDC |
| Current | OPA3S328 TIA, output read by the ADS131A04 | STM32 (gain select over GPIO) |
| Fast transient capture | STM32 internal ADC, burst to 3.2 MSPS | STM32 → USB CDC |
| Digital I/O | SN74LVC8T245 level translators | NI USB-6212 or STM32 |

See the [System overview](../subsystems/subsystems-overview) for the signal paths and the [Software setup](../getting-started/software-setup) for drivers and the Python environment.

## Bench instruments in the same script

When a test needs more than the board offers, such as higher-frequency signal generation and capture, the [instrument library](../instruments/instruments-overview) adds bench oscilloscopes, function generators, multimeters, power supplies, and SourceMeters to the same script. Connected instruments are detected automatically from their `*IDN?` reply, and each instrument type has the same functions for every supported brand (Tektronix, Keysight, Rigol, Siglent, Keithley).

The AC and PSRR stimulus comes from an external function generator rather than the board. The test station provides precision DC outputs but not a swept AC source, and keeping a broadband source off the precision PCB avoids adding switching noise to the analog layout. The same control layer drives both conventional and adaptive frequency sweeps.

A precision bench instrument, such as the Keithley DAQ6510, serves as the reference path when an on-board measurement is near its noise or bandwidth limit. The DAC and ADC characterizations use it this way.

## One interface for every backend

Each device driver exposes a small set of operations, such as *set a voltage*, *acquire channels*, *set the sample rate*, *generate a sine wave*, and *read a precision voltage*. Higher-level test routines call these operations without depending on a particular backend. As a result:

- the NI and STM32 control paths can run the same measurement routine,
- a bench DMM or DAQ can check an on-board reading point by point, and
- a new instrument can be added without rewriting the test routines.

The routines built on this layer are described in [Automated Test Pipeline](./automation-overview), and the [Measurement Launcher GUI](./measurement-launcher) runs them without editing code. The [Station GUI](../gui/gui-overview) uses the same drivers to control the board and bench instruments by hand.

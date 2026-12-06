---
id: instruments-overview
title: External Instruments
sidebar_label: Overview
sidebar_position: 1
---

# External Instruments

## Overview

The test-station board covers bias, precision DC measurement, digital I/O, and fast capture. A bench instrument is still needed for a swept AC stimulus, a wide-band capture, a precision reference reading, or a DUT supply. The `instruments` package in `python/instruments/` controls these instruments from Python with **one set of functions per instrument type**, so a script written for one oscilloscope also runs on a scope from another brand.

![Instrument library structure](/img/instruments/instruments_library.svg)

*A script or the [Station GUI](../gui/gui-overview) calls one class per instrument type. One file per brand holds that brand's SCPI commands, and PyVISA sends them over USB, LAN, or GPIB.*

## Instrument Types

| Type | Class | Used for |
| --- | --- | --- |
| [Oscilloscope](./oscilloscope) | `Scope` | Waveform capture; frequency, amplitude, and phase measurements |
| [Function generator](./function-generator) | `FunctionGenerator` | Sine, square, pulse, arbitrary, burst, and sweep stimulus |
| [Multimeter](./multimeter) | `Multimeter` | DC/AC voltage and current, resistance, frequency |
| [Power supply](./power-supply) | `PowerSupply` | DUT supplies with current limit and readback |
| [SourceMeter](./sourcemeter) | `SMU` | Source voltage and measure current (or the reverse), I–V sweeps |

Supported brands are Tektronix, Keysight / Agilent, Rigol, Siglent, and Keithley, plus Fluke multimeters. The model lists are on each type's page. An instrument the library does not know is listed as **Other** and can still be used with `write()` and `query()`.

## Detection

Every VISA instrument answers `*IDN?` with its maker and model. `detect()` asks each instrument, picks the matching driver, and prints a table. Serial (ASRL) ports are skipped, so the STM32 COM port is never touched.

From the `python/` folder:

```bash
python -m instruments
```

```text
Found 2 VISA instrument(s) via NI-VISA:
   #  kind                maker                  model        driver             address
   0  Oscilloscope        Tektronix              MDO3024      TekScope           USB0::0x0699::0x0408::C024161::INSTR
   1  Function generator  Tektronix              AFG2021      TekAFG             USB0::0x0699::0x0349::C012031::INSTR
```

## Python API

```python
import instruments as inst

# List every connected instrument: type, maker, model, driver, VISA address
inst.detect()

# Open and initialize every instrument that has a driver
bench = inst.initialize()
scope, afg = bench.scope, bench.afg      # None if not connected

# Or open one instrument by type, model, or VISA address
dmm = inst.connect("dmm")
scope = inst.connect("MDO3024")
smu = inst.connect("USB0::0x05E6::0x2450::04345889::INSTR")

# Closed automatically at the end of the block
with inst.connect("dmm") as dmm:
    print(dmm.measure_vdc())

# Raw SCPI for anything the library does not cover
scope.write("ACQuire:STATE RUN")
print(scope.query("*IDN?"))

# Error queue (list of messages), or raise if it is not empty
print(scope.errors())
scope.check()

# Close everything that was opened
bench.close()
```

`initialize()` puts each instrument in a known state: function generator outputs are turned **off** with the load set to High Z, and power supply outputs are left as they are so a powered DUT is not switched off.

## Setup

- Install the Python packages: `pip install pyvisa numpy`.
- Install a VISA library: NI-VISA, Keysight IO Libraries, or TekVISA. Without one, use `pip install pyvisa-py pyusb`.
- Keithley DAQ6510, DMM6500, DMM7510, and 2450 must use the **SCPI** command set (the default). If an instrument was switched to TSP, change it under *Menu → System → Settings → Command Set* and power-cycle it.
- For a LAN instrument that is not found automatically, pass its address, for example `inst.connect("TCPIP0::192.168.1.20::INSTR")`.

## Status

| Instruments | Status |
| --- | --- |
| Tektronix MDO3024 oscilloscope, AFG2021 function generator | Used on the bench through the Station GUI |
| Keithley DAQ6510, 2450 | Commands taken from the working DAC/ADC characterization and TIA calibration scripts |
| All other models | Written from the programmer manuals and checked against simulated instruments; not yet run on hardware |

If a model misbehaves, `errors()` and the manual's command list are the first things to check.

## Adding a Model or Brand

Subclass the type's class, give the `*IDN?` patterns it matches, and fill in the commands. Put the class in a brand file and import that file in `__init__.py`; `detect()` then uses it.

```python
from instruments.core import register
from instruments.psu import PowerSupply

@register
class MyPSU(PowerSupply):
    MAKER = r"ACME"                   # regex on the maker field of *IDN?
    MODELS = r"^PS30"                 # regex on the model field
    CHANNEL_RULES = ((r"^PS303", 3),)

    def output(self, on=True, channel=1):
        self.write(f"OUTP{channel} {'ON' if on else 'OFF'}")
        return on
```

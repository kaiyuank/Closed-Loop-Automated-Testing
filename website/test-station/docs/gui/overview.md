---
id: gui-overview
title: Station GUI
sidebar_label: Overview
sidebar_position: 1
---

# Station GUI

## Overview

The Station GUI (`python/station_gui/`) is one control panel for the whole test station. It connects to the STM32 and the NI USB-6212, sets any DAC80508 or NI AO output as a stimulus, plots every acquisition channel live, and reads and writes the digital I/O, without writing a script. Bench instruments and the adaptive Bode sweep open from the same window.

![Station GUI main window](/img/gui/station_gui_main.png)

*Main window: DAC 1_1 steps through an RC network while NI AO1 plays a triangle. Four ADS131A04 channels are plotted live; dashed traces are the commanded values.*

## Run

From the repository root:

```bash
cd python/station_gui
python run_station_gui.py          # real hardware
python run_station_gui.py --sim    # simulated STM32 and NI DAQ, no hardware needed
```

Close any other script that uses the STM32 COM port first; only one program can hold the port. If `nidaqmx` is missing, the NI controls are disabled and the STM32 side still works.

## Windows

| Window | What it does |
| --- | --- |
| Main window | Stimulus, live acquisition, digital I/O, and saving (this page) |
| [External instruments](./external-instruments) | Detects and controls bench oscilloscopes, function generators, and multimeters |
| [Amplifier Bode](./amplifier-bode) | Adaptive Bode sweep of an op-amp circuit, drawn live |
| [Measurement Launcher](../automation/measurement-launcher) | Runs a registered test script with its parameters and output folder, without editing code |

## Main Window

### Connect

Pick the STM32 COM port and the NI device (`Dev1`), then press **Connect**. *DACs to 0 V on connect* clears the DAC chain first. The status bar shows the update rate and loop time of each controller.

### Stimulus

- **DAC80508 controller:** STM32 or NI DAQ, matching the board jumper. Switching it asks to move the jumper, then rewrites every output through the new path.
- **Add a channel:** a DAC80508 output (chip 1–5, ch 1–8) or NI AO0–AO1.
- **Modes:** DC (value box, arrows, or slider); Sine, Square, Triangle, and Ramp (low, high, period or frequency, duty); and Steps (a list of levels, a dwell time, and repeats).
- **✕** sets that output to 0 V and removes it.

The waveforms are software-timed: one new DC value is written per update (for example 50 Hz). They are meant for slow signals; the [function generator](../instruments/function-generator) is used for AC.

### Acquisition and Live Plot

- **Channels:** ADS131A04 chip 1 and chip 2 (CH1–CH4), STM32 ADC (PA1–PA4), NI AI (ai0–ai7, polled or hardware-timed), and the TIA current I_B in µA (ranges ±100 µA, ±10 µA, ±1 µA). Each channel can have a legend name.
- **Settings:** ADS131A04 OSR per chip, an ADS offset-calibration file, and the NI AI rate.
- **Plot:** a time window or the whole record, auto or fixed Y, the stimulus on its own axis, and *Freeze view* to zoom and pan.

### Digital I/O

![Digital I/O tab](/img/gui/station_gui_digital_io.png)

*Digital I/O tab: STM32 PD pins on the left, NI USB-6212 port0 on the right.*

- **STM32:** PD0–PD7 are outputs; PD8, PD9, and PD12–PD15 can be set as inputs or outputs.
- **NI USB-6212:** port0 line0–line7, each IN or OUT. Line1–line3 are locked as SPI while the NI DAQ drives the DACs.
- **Read now** or **Auto-read (1 Hz)**; **All outputs low** resets the outputs.
- The SN74LVC8T245 translator jumpers set the level (1.8 / 3.3 / 5 V) and direction on the board; the GUI setting must match them.

### Saving and Safety

- **Save plot** writes PNG, PDF, or SVG. **Save data** writes a CSV (`time_s, trace, name, value, unit`) with the update rate, OSR, and each stimulus in the header.
- **All outputs 0 V** zeros the DAC chain and both NI AO channels and turns the function generator outputs off. Closing the GUI asks whether to do the same.
- Ports, channels, names, and stimulus blocks are saved on close. A restored block starts at 0 V until **Set** or **Apply** is pressed.

## Other Tests

The device tests run as Python scripts, started directly or from the [Measurement Launcher](../automation/measurement-launcher):

| Test | Scripts |
| --- | --- |
| MOSFET transfer and output curves, body diode | `MosTesting/MosTest12.py`, `MosTest3.py` |
| Op-amp DC: gain, offset, INL, output swing | `OPATesting/OPA_DC.py` |
| Op-amp common-mode range, DC PSRR, input bias current | `OPA_cmr.py`, `OPA_psrr.py`, `OPA_Ib.py` |
| Op-amp step response | `OPATesting/steptest.py` |
| Op-amp adaptive AC sweep | [Amplifier Bode](./amplifier-bode) window, or the launcher's adaptive AC script |

Results and extracted parameters are in [Measurements](../measurements/measurements-overview).

## RC Ladder Demo

`python rc_ladder_live.py` opens the same GUI set up for an RC ladder driven by two DAC channels. An extra tab shows the circuit with live node voltages, draws a model over the data, and fits the R and C values from a step sequence.

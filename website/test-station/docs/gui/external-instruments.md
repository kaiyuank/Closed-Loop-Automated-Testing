---
id: external-instruments
title: External Instruments Window
sidebar_label: External Instruments
sidebar_position: 2
---

# External Instruments Window

## Overview

**External instruments…** in the main window opens a window for bench instruments. The first time it opens, it scans every VISA resource (USB, LAN, GPIB), identifies each instrument with `*IDN?`, and connects the ones the [instrument library](../instruments/instruments-overview) knows. Each connected instrument gets its own tab. Serial ports are skipped, so the STM32 COM port is never touched.

![Oscilloscope tab of the External Instruments window](/img/gui/instruments_scope.png)

*Oscilloscope tab (Tektronix MDO3024): settings and measurements on the left, live waveform in the scope-screen view on the right.*

## Tabs

| Detected as | Controls |
| --- | --- |
| Oscilloscope | Run, Stop, Single, Autoset, Trigger 50 %; channel on/off, V/div, coupling, position; s/div, record length, edge trigger, Sample / Average / Hi-res; four measurements; **Live** view, **Read once**, **Single + read**; scope-screen or volts-vs-time view; **Save CSV** (CSV + PNG) |
| Function generator | Function (sine, square, ramp, pulse, DC, noise), frequency or period, amplitude (Vpp), offset, load (High Z / 50 Ω), ramp symmetry, pulse duty, **Output ON/OFF**, read back |
| Multimeter | DC/AC voltage, DC/AC current, 2-wire / 4-wire resistance, frequency; range and NPLC; single or continuous readings with mean, std, min, max; trend plot; **Save log** |
| Other (power supply, SMU, unknown) | Listed only, so they stay free for scripts; double-click opens a SCPI console |

Every tab also has a SCPI console (**Write** / **Query**). The record lengths and measurement list come from the connected scope's driver, so they match that model.

![Function generator tab](/img/gui/instruments_afg.png)

*Function generator tab (Tektronix AFG2021): frequency and period boxes are linked; amplitude and offset are checked against the output limits before anything is sent.*

## Working with the Main Window

- **To main plot:** multimeter readings and scope voltage measurements can be added to the main live plot and the saved CSV, next to the board's own channels.
- **Live view:** the scope keeps running while the shown channels are read back about 20 times per second over USB (8-bit transfer). **Read once** and **Single + read** use the full 16-bit transfer.
- **Safety:** *All outputs 0 V* in the main window also turns the function generator outputs off. Applying new AFG settings does not change the output on/off state.
- **Connections:** instruments stay connected when the window is closed. **Disconnect all**, or double-clicking a row, releases them for other scripts. Each instrument runs in its own thread, so a slow instrument does not hold up the others.
- **LAN instruments:** enter the address (for example `TCPIP0::192.168.1.20::INSTR`) and press **Add + scan**.

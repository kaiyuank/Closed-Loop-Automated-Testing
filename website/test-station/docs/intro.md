---
id: intro
title: Introduction
sidebar_label: Introduction
sidebar_position: 1
---

# Automated and Closed-Loop Testing Platform for Analog ICs

**ESE 4970 Capstone Design · Fall 2026**  
**Washington University in St. Louis**  
**Team:** Sam Kang · Alson Yau · Simon He  
**Faculty advisor:** Professor Shantanu Chakrabartty

## Project overview

Testing an analog integrated circuit after tape-out usually takes a bench of standalone instruments, each with its own software, rewired and reconfigured by hand for every device. DC behavior, AC response, transient performance, power-supply rejection (PSRR), and noise are often measured with separate setups, and the operator decides by hand how one result should change the next test. The process is slow and hard to reproduce.

This capstone combines three parts in one automated workflow:

1. **Programmable hardware.** A custom test-station PCB with STM32 firmware: precision DACs for bias, precision and high-speed ADCs for acquisition.
2. **Python automation.** One Python layer runs the board and bench instruments through reusable test routines. A shared instrument library controls oscilloscopes, function generators, multimeters, power supplies, and SourceMeters from five brands with the same functions, and the Station GUI runs the board and these instruments from one window.
3. **Adaptive characterization.** A Gaussian-process model picks each next test frequency from earlier results, concentrating measurements near the −3 dB crossing.

Commercial operational amplifiers are the demonstration devices, with the goal of applying the same workflow to post-tapeout analog ICs.

![Conventional bench with many standalone instruments](/img/capstone/conventional_bench.jpg)

*A conventional bench: many instruments and separate software. This project replaces much of that setup with one programmable board and one Python workflow.*

![Station GUI main window](/img/gui/station_gui_main.png)

*The Station GUI: stimulus on the left, every acquisition channel plotted live on the right. Bench instruments and the adaptive Bode sweep open from the toolbar.*

## Highlights

| Area | Result |
| --- | --- |
| Adaptive AC sweep (LM741, gain 11 V/V) | **38 vs. 100** measurements, **60.9%** less acquisition time, **0.127%** difference in −3 dB bandwidth |
| DAC (DAC80508 + ADR4525, 100 Ω / 1 µF filter) | 0.097 LSB maximum sampled interior best-fit residual |
| ADC (ADS131A04) | about 7.1 µV RMS noise at 7.8125 kS/s |
| MCP6241 unity-gain follower | DC gain 1.00044 V/V, tracking error 4.12 mV RMS, slew rate +0.60 / −0.69 V/µs |

These figures describe specific demonstrations, not a guaranteed result for every device.

## Where to read next

| Topic | Page |
| --- | --- |
| Hardware: two control paths, DAC, ADC, TIA, STM32 | [System overview](./subsystems/subsystems-overview) |
| One Python layer for the board and bench instruments | [Unified Python control](./automation/python-control) |
| Bench instruments: types, supported models, Python API | [External instruments](./instruments/instruments-overview) |
| Running the station from one window | [Station GUI](./gui/gui-overview) · [External instruments window](./gui/external-instruments) · [Amplifier Bode](./gui/amplifier-bode) |
| Reusable test routines and closed-loop testing | [Automated test pipeline](./automation/automation-overview) |
| Target-guided Gaussian-process frequency selection | [Adaptive AC analysis](./automation/adaptive-ac) |
| Running tests without editing code | [Measurement Launcher GUI](./automation/measurement-launcher) |
| Board-level results | [DAC characterization](./subsystems/dac/characterization) · [ADC characterization](./subsystems/adc/characterization) |
| Device-level results | [MCP6241 follower](./measurements/opamp/mcp6241-follower) · [Op-amp measurements](./measurements/opamp/opamp-overview) · [MOSFET measurements](./measurements/mosfet/mosfet-overview) |
| Setting up the board and software | [Hardware setup](./getting-started/hardware-setup) · [Software setup](./getting-started/software-setup) |
| PCB design files | [PCB overview](./pcb-design/pcb-overview) |

## Status and next steps

| Capability | Status |
| --- | --- |
| Test-station PCB, firmware, and Python drivers | Working |
| MOSFET, op-amp DC, transient, and DC PSRR routines | Implemented |
| Adaptive AC Bode sweep | Implemented and compared with a dense sweep |
| Station GUI: stimulus, live acquisition, digital I/O | Working on the bench |
| Amplifier Bode window (adaptive sweep on the station) | Working on the bench (MCP6002) |
| Instrument library: 5 instrument types, 5 brands | Tektronix MDO3024 and AFG2021 used on the bench; other models written from the programmer manuals |
| Measurement Launcher GUI | Basic framework working |
| Noise and AC PSRR workflows | In progress |
| Integrated multi-test closed-loop sequence | In progress |

Next, the team will finish the noise and AC PSRR workflows, integrate all tests into one closed-loop sequence in which earlier results set later test conditions, and add plotting and presets to the GUI.

## Relationship to the RCN Test Station

This capstone is a natural extension of the **[Automated Analog and Neuromorphic Integrated Circuits Test-Station](https://aimlab-wustl.github.io/RCNteststation/)** (RCN Test Station), **independently developed by Kaiyuan (Sam) Kang** at AIMLAB, Washington University in St. Louis. The hardware, firmware, and Python drivers are shared between the two projects, so the subsystem, setup, and PCB pages here follow the RCN Test Station documentation. The capstone adds the automated test pipeline, the bench-instrument library, the Station GUI and Measurement Launcher, and adaptive testing.

## Acknowledgements

We thank our advisor, Prof. Shantanu Chakrabartty, and the AIM Lab at Washington University in St. Louis. The underlying RCN Test Station research was supported in part by **NSF Research Coordination Network (NICE-RCN) grant 2332166**. Reused materials retain the original attribution and applicable [CC BY-NC 4.0 license](https://github.com/aimlab-wustl/RCNteststation/blob/main/LICENSE).

**Source repositories:** [Capstone project](https://github.com/kaiyuank/Closed-Loop-Automated-Testing) · [RCN Test Station](https://github.com/aimlab-wustl/RCNteststation)

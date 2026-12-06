# Closed-Loop Automated Testing for Analog ICs

**ESE 4970 Capstone Design · Fall 2026**  
**Washington University in St. Louis**

**Team:** Sam Kang · Alson Yau · Simon He  
**Faculty advisor:** Professor Shantanu Chakrabartty

[Project website](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/) · [Documentation](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/intro) · [RCN Test Station](https://aimlab-wustl.github.io/RCNteststation/)

## Overview

Testing an analog IC after tape-out usually takes a bench of standalone instruments, each with its own software, rewired and reconfigured by hand for every device. This project combines three parts in one reproducible workflow:

1. **Programmable hardware:** a custom test-station PCB with STM32 firmware, precision DACs for bias, and precision and high-speed ADCs for acquisition.
2. **Python automation:** one Python layer for the board and bench instruments, with reusable test routines, a multi-brand instrument library, and GUIs.
3. **Adaptive characterization:** a Gaussian-process model chooses each next test frequency from earlier results, so measurements concentrate near the −3 dB crossing.

Commercial op-amps are the demonstration devices; the goal is to apply the same workflow to post-tapeout analog ICs.

## Highlights

| Area | Result |
| --- | --- |
| Adaptive AC sweep (LM741, gain 11 V/V) | 38 vs. 100 measurements, 60.9% less acquisition time, 0.127% difference in −3 dB bandwidth |
| DAC (DAC80508 + ADR4525, 100 Ω / 1 µF filter) | 0.097 LSB maximum sampled interior best-fit residual |
| ADC (ADS131A04) | About 7.1 µV RMS noise at 7.8125 kS/s |
| MCP6241 unity-gain follower | DC gain 1.00044 V/V, slew rate +0.60 / −0.69 V/µs |

These figures describe specific demonstrations, not a guaranteed result for every device.

## Hardware

| Component | Role |
| --- | --- |
| DAC80508 ×5 | 40 programmable DC bias outputs, 16-bit, 0–5 V |
| ADS131A04 ×2 | 8 differential precision inputs, 24-bit |
| OPA3S328 TIA | Current measurement with switchable gain |
| STM32H743 | USB control, digital I/O, fast transient capture (internal ADC, up to 3.2 MSPS) |
| NI USB-6212 | Second control path, analog I/O, digital I/O |
| Bench instruments | Oscilloscope, function generator, multimeter, power supply, SourceMeter over VISA |

The DAC chain can be driven by either the NI USB-6212 or the STM32, selected by a jumper.

## Repository

```text
firmware/test_station_fw/   STM32H743 firmware (STM32CubeIDE project)
pcb/altium/                 Altium design files (motherboard and daughterboard)
pcb/fabrication/            Gerber files
python/
  config.py                 NI device name, STM32 COM port, DAC version
  hardware/                 Board drivers: DAC80508 (NI or STM32 path), ADS131A04, TIA,
                            STM32 ADC and DIO, NI AI / AO / DIO / PFI
  instruments/              Bench instrument library (scope, function generator, multimeter,
                            power supply, SMU; Tektronix, Keysight, Rigol, Siglent, Keithley)
  station_gui/              Station GUI, External Instruments window, Amplifier Bode window
  MosTesting/               MOSFET transfer, output, and body-diode tests
  OPATesting/               Op-amp DC, common-mode range, DC PSRR, input bias current, step response
  Demos/                    MCP6002 Bode script, RC divider and RC ladder demos
website/test-station/       Docusaurus website, deployed to GitHub Pages on every push to main
```

## Quick Start

Install NI-DAQmx and a VISA library (NI-VISA, Keysight IO Libraries, or TekVISA), flash the firmware, and set `DEVICE` and `STM_COM_PORT` in `python/config.py`. Full steps are in [Software Setup](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/getting-started/software-setup).

```bash
conda create -n test-station python=3.13
conda activate test-station
cd python
pip install -r requirements.txt

# List the connected bench instruments and the driver each one gets
python -m instruments

# Start the Station GUI (add --sim to try it without hardware)
cd station_gui
python run_station_gui.py
```

Bench instruments from a script:

```python
import instruments as inst

afg = inst.connect("afg")
scope = inst.connect("scope")

afg.sine(1e3, vpp=1.0)                # 1 kHz, 1 Vpp, output on
print(scope.measure("pk2pk", 1))      # V
t, v = scope.read_waveform(1)         # numpy arrays in s and V

afg.all_off()
```

The same functions work for every supported brand. The supported models and the full API are in [External Instruments](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/instruments/instruments-overview).

## Station GUI

The Station GUI connects to the STM32 and the NI USB-6212, sets any DAC or NI AO output as a stimulus (DC, sine, square, triangle, ramp, or steps), plots every ADC, TIA, and NI channel live, and reads and writes the digital I/O. From the same window:

- **External instruments** detects bench instruments and gives each one a tab, including a live scope view.
- **Amplifier Bode** runs the adaptive Bode sweep on the station itself and draws every point live.

See [Station GUI](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/gui/gui-overview). The scripted tests can also be run from the [Measurement Launcher](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/automation/measurement-launcher).

## Status

| Capability | Status |
| --- | --- |
| Test-station PCB, firmware, and Python drivers | Working |
| MOSFET, op-amp DC, transient, and DC PSRR routines | Implemented |
| Adaptive AC Bode sweep | Implemented and compared with a dense sweep |
| Station GUI and Amplifier Bode window | Working on the bench |
| Instrument library | Tektronix MDO3024 and AFG2021 used on the bench; other models written from the programmer manuals, not yet run on hardware |
| Measurement Launcher GUI | Basic framework working |
| Noise and AC PSRR workflows | In progress |
| Integrated multi-test closed-loop sequence | In progress |

## Documentation

| Topic | Page |
| --- | --- |
| Project introduction | [Introduction](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/intro) |
| Setup | [Hardware setup](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/getting-started/hardware-setup) · [Software setup](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/getting-started/software-setup) |
| Board subsystems | [System overview](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/subsystems/subsystems-overview) |
| Bench instruments | [External instruments](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/instruments/instruments-overview) |
| GUIs | [Station GUI](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/gui/gui-overview) |
| Test routines | [Automated test pipeline](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/automation/automation-overview) · [Measurements](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/measurements/measurements-overview) |
| Adaptive testing | [Adaptive AC analysis](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/automation/adaptive-ac) |
| PCB | [PCB overview](https://kaiyuank.github.io/Closed-Loop-Automated-Testing/docs/pcb-design/pcb-overview) |

## Relationship to the RCN Test Station

This capstone builds on the [Automated Analog and Neuromorphic Integrated Circuits Test Station](https://aimlab-wustl.github.io/RCNteststation/) (RCN Test Station), independently developed by Kaiyuan (Sam) Kang at AIMLAB, Washington University in St. Louis. The hardware, firmware, and board drivers are shared between the two projects ([original repository](https://github.com/aimlab-wustl/RCNteststation)). The capstone adds the automated test pipeline, the bench-instrument library, the Station GUI and Measurement Launcher, and adaptive testing.

The RCN Test Station is supported in part by NSF Research Coordination Network (NICE-RCN) award 2332166. This acknowledgment refers to the underlying research platform and does not imply separate NSF sponsorship of the capstone.

## Acknowledgements

We thank our advisor, Prof. Shantanu Chakrabartty, and the AIM Lab, Department of Electrical and Systems Engineering, Washington University in St. Louis.

## License

Licensed under [Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)](LICENSE). Reused RCN Test Station material keeps its original attribution, and source files carry the license header. Commercial use requires a separate license from the copyright holder.

**Safety:** check DUT supply limits, current limits, wiring, and instrument settings before running automated tests. The measurement paths have different voltage, current, noise, and bandwidth limits.

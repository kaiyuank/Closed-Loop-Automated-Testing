---
id: measurement-launcher
title: Measurement Launcher GUI
sidebar_label: Measurement Launcher GUI
sidebar_position: 4
---

# Measurement Launcher GUI

## Overview

The Measurement Launcher selects a registered test script, sets its parameters and output folder, and runs it in a separate process. The same test pipeline is reused without editing code, so a user who has not written the scripts can still run a full measurement.

![Measurement Launcher window](/img/capstone/gui_launcher.png)

*Main window: choose a registered script and an output folder, configure it, and run it.*

## Using the launcher

1. **Select the script.** The script is the backend the GUI runs, for example the LM741 adaptive AC characterization.
2. **Set the parameters.** Each script exposes the settings it needs. For the adaptive AC script these include the test name, input amplitude and offset, minimum and maximum frequency, and the number of coarse-sweep points.
3. **Choose the output folder.** Data files and plots are written to this path.
4. **Run.** The script runs in a separate process; it can be stopped from the window.

![Parameter tabs of the launcher](/img/capstone/gui_parameters.png)

*Parameter tabs for the adaptive AC script (Basic, Adaptive Sweep, Verification, Advanced).*

## Status and planned features

The basic framework works. Planned additions:

- a plotting view for results,
- sliders as an alternative to typed values,
- saved parameter presets, and
- repeated runs of the same script, loops, and automatic saving.

See [Automated Test Pipeline](./automation-overview) for the routines the launcher runs.

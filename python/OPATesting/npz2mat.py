# Project: Automated Analog and Neuromorphic Integrated Circuits Test Station
# Author: Kaiyuan (Sam) Kang
#
# Licensing Terms: This program is licensed under the Creative Commons
# Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0).
# You are free to share and adapt this program for noncommercial purposes,
# provided that appropriate credit is given, a link to the license is provided,
# and any modifications are indicated. Commercial use requires a separate
# license from the copyright holder. See the LICENSE file for the complete
# license terms.
#
# NO WARRANTY: BECAUSE THE PROGRAM IS LICENSED FREE OF CHARGE, THERE IS NO
# WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY APPLICABLE LAW.
# EXCEPT WHEN OTHERWISE STATED IN WRITING, THE COPYRIGHT HOLDERS AND/OR
# OTHER PARTIES PROVIDE THE PROGRAM "AS IS" WITHOUT WARRANTY OF ANY KIND,
# EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
# WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE. THE
# ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE OF THE PROGRAM IS WITH YOU.
# SHOULD THE PROGRAM PROVE DEFECTIVE, YOU ASSUME THE COST OF ALL NECESSARY
# SERVICING, REPAIR, OR CORRECTION. IN NO EVENT, UNLESS REQUIRED BY
# APPLICABLE LAW OR AGREED TO IN WRITING, WILL ANY COPYRIGHT HOLDER OR ANY
# OTHER PARTY WHO MAY MODIFY AND/OR REDISTRIBUTE THE PROGRAM BE LIABLE TO
# YOU FOR DAMAGES, INCLUDING ANY GENERAL, SPECIAL, INCIDENTAL, OR
# CONSEQUENTIAL DAMAGES ARISING OUT OF THE USE OR INABILITY TO USE THE
# PROGRAM (INCLUDING, BUT NOT LIMITED TO, LOSS OF DATA, DATA BEING
# RENDERED INACCURATE, LOSSES SUSTAINED BY YOU OR THIRD PARTIES, OR A
# FAILURE OF THE PROGRAM TO OPERATE WITH ANY OTHER PROGRAMS), EVEN IF SUCH
# HOLDER OR OTHER PARTY HAS BEEN ADVISED OF THE POSSIBILITY OF SUCH
# DAMAGES.
#
import numpy as np
import matplotlib.pyplot as plt
import sys

# Usage:
# python plot_adc_npz.py your_capture.npz

path = sys.argv[1] if len(sys.argv) > 1 else "ads131_30s_ch1_precise.npz"

data = np.load(path, allow_pickle=True)

print("Keys in npz:")
for k in data.files:
    arr = data[k]
    print(f"  {k}: shape={getattr(arr, 'shape', None)}, dtype={getattr(arr, 'dtype', None)}")

# Try common names first
if "raw" in data.files:
    raw = data["raw"]
elif "adc" in data.files:
    raw = data["adc"]
elif "samples" in data.files:
    raw = data["samples"]
else:
    # fallback: first 1D numeric array
    raw = None
    for k in data.files:
        arr = data[k]
        if isinstance(arr, np.ndarray) and arr.ndim == 1 and np.issubdtype(arr.dtype, np.number):
            raw = arr
            print(f"Using array: {k}")
            break
    if raw is None:
        raise ValueError("No 1D numeric ADC array found in npz.")

raw = np.asarray(raw)

# Try to get rate_hz if saved
if "rate_hz" in data.files:
    rate_hz = float(data["rate_hz"])
    t = np.arange(len(raw)) / rate_hz
    x = t * 1000  # ms
    xlabel = "Time (ms)"
else:
    x = np.arange(len(raw))
    xlabel = "Sample index"

plt.figure()
plt.plot(x, raw, marker=".", markersize=2, linewidth=0.8)
plt.xlabel(xlabel)
plt.ylabel("ADC raw code")
plt.title(f"ADC capture: {path}")
plt.grid(True)

print("\nInteractive controls:")
print("  Zoom: magnifying glass icon")
print("  Pan: hand icon")
print("  Reset: home icon")
print("  You can also drag-select zoom depending on backend.")

plt.show()
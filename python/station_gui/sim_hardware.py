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
"""Simulated STM32 board and NI USB-6212, for trying the GUI without hardware.

    python run_station_gui.py --sim

install() puts fake `serial` and `nidaqmx` modules in sys.modules *before* the
drivers in ../hardware are imported, so the real drivers run unchanged against
an emulated firmware (same ASCII commands and replies as cmd_parser.c).

Simulated wiring (the RC ladder demo plus a few extras):
  DAC 1_1 -100k- node A (11 uF) -100k- node B (9.4 uF) -200k- GND,  DAC 1_3 -200k- node B
  ADS chip 1: CH1 = DAC 1_1, CH2 = node A, CH3 = node B, CH4 = DAC 1_3
  ADS chip 2: CH1 = DAC 2_1 through a 1 s RC, CH2-CH4 ~ 0 V
  STM32 ADC:  PA1 = DAC 1_2, PA2 = node A, PA3/PA4 ~ 0 V
  NI AI:      ai0 = AO0 through a 0.2 s RC, ai1 = AO1, ai2 = node A, others ~ 0 V
  STM32 DIO:  PD8 reads PD0 and PD9 reads PD1 when set to IN
  NI DIO:     lines 4-7 read lines 0-3 (when those are outputs)
  DAC80508:   accepts DAC_SET from the STM32 *and* the bit-banged SPI on NI
              port0 line1-3 (decoded bit by bit), so both controller paths work
  TIA Amp B:  DAC 2_2 -> 100k -> -INB (virtual ground at 2.5 V REGREF);
              ADS chip 2 CH4 = -I * Rf  (TIA_GAIN B 20K / 200K / 2M)
  TIA Amp A:  DAC 2_3 -> 10k -> -INA, Rf = 2k; ADS chip 2 CH3
"""

import collections
import math
import os
import re
import sys
import threading
import time
import types

import numpy as np

perf = time.perf_counter
DAC_WRITE_S = float(os.environ.get("SIM_DAC_MS", "18")) / 1e3   # measured on the real board
READ_S = 0.0014
NI_DO_WRITE_S = float(os.environ.get("SIM_NI_DO_MS", "0.5")) / 1e3   # per on-demand DO write
SIM_PORTS = ("COM4", "/dev/ttyACM0")
TIA_RF = {"20K": 20e3, "200K": 200e3, "2M": 2e6}


class Bench:
    R1, R2, R3, R4 = 100e3, 100e3, 200e3, 200e3
    CA, CB = 11e-6, 9.4e-6

    def __init__(self):
        self.lock = threading.RLock()
        self.dac = np.zeros((5, 8))
        self.ao = [0.0, 0.0]
        self.x = np.zeros(2)            # node A, node B
        self.lp_ads21 = 0.0
        self.lp_ai0 = 0.0
        self.t = perf()
        self.rng = np.random.default_rng()
        self.pd_out = {p: 0 for p in list(range(10)) + [12, 13, 14, 15]}
        self.pd_dir = {8: "IN", 9: "IN", 12: "OUT", 13: "OUT", 14: "OUT", 15: "OUT"}
        self.ni_do = {}                 # NI line -> value, for lines driven by a DO task
        self.tia_rf_b = 20e3
        self.spi = {"sck": False, "csn": True, "bits": [], "writes": 0}

    def spi_write(self, sdi, sck, csn):
        """NI bit-banged SPI to the DAC80508 chain (see hardware/dac_dac80508.py)."""
        st = self.spi
        st["writes"] += 1
        if st["csn"] and not csn:                       # CSn falling: start of frame
            st["bits"] = []
        if not csn and st["sck"] and not sck:           # SCK falling edge: DAC latches SDI
            st["bits"].append(1 if sdi else 0)
        if not st["csn"] and csn:                       # CSn rising: shift register -> DACs
            bits = st["bits"]
            if len(bits) == 120:
                with self.lock:
                    self.advance()
                    for k in range(5):                  # first word clocked out -> DAC5
                        word = int("".join(map(str, bits[24 * k:24 * k + 24])), 2)
                        chip, addr, data = 5 - k, (word >> 16) & 0x0F, word & 0xFFFF
                        if 0x08 <= addr <= 0x0F:
                            self.dac[chip - 1, addr - 8] = data / 65535 * 5.0
                        elif addr == 0x05 and data == 0x000A:   # software reset
                            self.dac[chip - 1, :] = 0.0
            time.sleep(st["writes"] * NI_DO_WRITE_S)   # USB-6212 on-demand writes are slow
            st["writes"] = 0
        st["sck"], st["csn"] = sck, csn

    def advance(self):
        with self.lock:
            now = perf()
            dt = now - self.t
            self.t = now
            if dt <= 0:
                return
            n = min(int(math.ceil(dt / 1e-3)), 20000)
            h = dt / n
            a, b = self.x
            v1, v2 = self.dac[0, 0], self.dac[0, 2]
            for _ in range(n):
                da = ((v1 - a) / self.R1 - (a - b) / self.R2) / self.CA
                db = ((a - b) / self.R2 - b / self.R3 + (v2 - b) / self.R4) / self.CB
                a += h * da
                b += h * db
            self.x[:] = a, b
            self.lp_ads21 += (self.dac[1, 0] - self.lp_ads21) * (1 - math.exp(-dt / 1.0))
            self.lp_ai0 += (self.ao[0] - self.lp_ai0) * (1 - math.exp(-dt / 0.2))

    def noise(self, sigma):
        return float(self.rng.normal(0, sigma))

    def ads(self, chip, ch):
        self.advance()
        if chip == 1:
            v = (self.dac[0, 0], self.x[0], self.x[1], self.dac[0, 2])[ch - 1]
        elif ch == 1:
            v = self.lp_ads21
        elif ch == 3:                                   # TIA Amp A out - REGREF
            v = -(self.dac[1, 2] - 2.5) / 10e3 * 2e3
        elif ch == 4:                                   # TIA Amp B out - REGREF
            v = -(self.dac[1, 1] - 2.5) / 100e3 * self.tia_rf_b + 1.2e-3
        else:
            v = 0.0
        return min(max(v, -2.44), 2.44) + self.noise(40e-6)

    def stm_adc(self, ch):
        self.advance()
        v = (self.dac[0, 1], self.x[0], 0.0, 0.0)[ch - 1]
        return min(max(v + self.noise(0.8e-3), 0.0), 3.3)

    def ni_ai(self, ch):
        self.advance()
        v = {0: self.lp_ai0, 1: self.ao[1], 2: self.x[0]}.get(ch, 0.0)
        return v + self.noise(0.3e-3)

    def pd_read(self, pin):
        if pin in (8, 9) and self.pd_dir[pin] == "IN":
            return self.pd_out[pin - 8]
        if pin in self.pd_dir and self.pd_dir[pin] == "IN":
            return 0
        return self.pd_out[pin]

    def ni_di(self, line):
        if line in self.ni_do:
            return self.ni_do[line]
        if 4 <= line <= 7:
            return self.ni_do.get(line - 4, False)
        return False


BENCH = None


# ════════════════════════════════════════════════════════════════
# Fake pyserial: STM32 firmware emulator
# ════════════════════════════════════════════════════════════════

class FakeSerial:
    def __init__(self, port=None, baudrate=115200, timeout=None, **_):
        if port not in SIM_PORTS:
            raise sys.modules["serial"].SerialException(
                f"could not open port '{port}': FileNotFoundError (simulated board is on {SIM_PORTS[0]})")
        self.port, self.baudrate, self.timeout = port, baudrate, timeout
        self.is_open = True
        self._rx = collections.deque()

    def write(self, data):
        for line in data.decode("ascii").splitlines():
            if line.strip():
                reply = self._handle(line.strip())
                self._rx.append((reply + "\r\n").encode("ascii"))
        return len(data)

    def readline(self):
        if self._rx:
            return self._rx.popleft()
        time.sleep(min(self.timeout or 0.05, 0.05))
        return b""

    @property
    def in_waiting(self):
        return sum(len(x) for x in self._rx)

    def flush(self):
        pass

    def reset_input_buffer(self):
        self._rx.clear()

    def close(self):
        self.is_open = False

    # ── command dispatch (mirrors cmd_parser.c replies) ─────────
    def _handle(self, cmd):
        b = BENCH
        tok = cmd.split()
        op = tok[0].upper()
        try:
            if op == "IDENTIFY":
                return "OK:AIMLAB_TESTSTATION_V3_SIM"
            if op == "DAC_SET":
                chip, ch, v = int(tok[1]), int(tok[2]), float(tok[3])
                time.sleep(DAC_WRITE_S)
                if not (1 <= chip <= 5 and 1 <= ch <= 8):
                    return "ERR:DAC_RANGE"
                b.advance()
                b.dac[chip - 1, ch - 1] = min(max(v, 0.0), 5.0)
                return f"OK:DAC_C{chip}_CH{ch}={round(v * 1e4)}mV"
            if op == "DAC_SET_ALL":
                time.sleep(DAC_WRITE_S)
                b.advance()
                b.dac[:] = min(max(float(tok[1]), 0.0), 5.0)
                return f"OK:DAC_ALL={round(float(tok[1]) * 1e4)}mV"
            if op == "DAC_CLEAR":
                time.sleep(DAC_WRITE_S)
                b.advance()
                b.dac[:] = 0.0
                return "OK:DAC_ALL=0.0000V"
            if op == "ADS_READ":
                time.sleep(READ_S)
                if tok[1].upper() == "ALL":
                    keys = [(c, n) for c in (1, 2) for n in (1, 2, 3, 4)]
                elif len(tok) > 2:
                    keys = [(int(tok[1]), int(tok[2]))]
                else:
                    keys = [(int(tok[1]), n) for n in (1, 2, 3, 4)]
                return "DATA:" + ",".join(f"C{c}CH{n}={round(b.ads(c, n) * 1e4)}" for c, n in keys)
            if op == "ADS_CONFIG":
                return f"OK:ADS{tok[1]} OSR={tok[2]}"
            if op == "ADS_STATUS":
                return f"OK:ADS{tok[1]} ID=0x04 STAT=0x00 CLK1=0x02 CLK2=0x26 ENA=0x0F"
            if op == "STMADC":
                time.sleep(READ_S)
                chans = (1, 2, 3, 4) if tok[1].upper() == "ALL" else (int(tok[1]),)
                return "DATA:" + ",".join(f"ch{c}={round(b.stm_adc(c) * 1e4)}" for c in chans)
            if op == "STMDIO_WRITE_PIN":
                pin, s = int(tok[1]), int(tok[2])
                b.pd_out[pin] = 1 if s else 0
                return f"OK:PD{pin}={b.pd_out[pin]}"
            if op == "STMDIO_WRITE":
                mask = int(tok[1], 16)
                for p in range(8):
                    b.pd_out[p] = (mask >> p) & 1
                return f"OK:DIO=0x{mask:04X}"
            if op == "STMDIO_READ":
                byte = sum(b.pd_read(p) << p for p in range(8))
                rest = ",".join(f"PD{p}={b.pd_read(p)}" for p in (8, 9, 12, 13, 14, 15))
                return f"OK:PD0-7=0x{byte:02X},{rest}"
            if op == "STMDIO_READ_PIN":
                pin = int(tok[1])
                return f"OK:PIN{pin}={b.pd_read(pin)}"
            if op == "TIA_GAIN":
                amp, gain = tok[1].upper(), tok[2].upper()
                if amp == "B" and gain in TIA_RF:
                    b.tia_rf_b = TIA_RF[gain]
                return f"OK:TIA_{amp}={gain}"
            if op == "STMDIO_DIR":
                pin, d = int(tok[1]), tok[2].upper()
                b.pd_dir[pin] = d
                return f"OK:PD{pin}_DIR={d}"
        except (IndexError, ValueError, KeyError):
            return f"ERR:BAD_ARGS {cmd}"
        return f"ERR:UNKNOWN_CMD {op}"


def _fake_serial_module():
    serial = types.ModuleType("serial")
    serial.Serial = FakeSerial
    serial.SerialException = type("SerialException", (IOError,), {})
    tools = types.ModuleType("serial.tools")
    list_ports = types.ModuleType("serial.tools.list_ports")
    PortInfo = collections.namedtuple("PortInfo", "device description")
    list_ports.comports = lambda: [PortInfo("COM4", "STM32 Virtual ComPort (simulated)")]
    tools.list_ports = list_ports
    serial.tools = tools
    return {"serial": serial, "serial.tools": tools, "serial.tools.list_ports": list_ports}


# ════════════════════════════════════════════════════════════════
# Fake nidaqmx
# ════════════════════════════════════════════════════════════════

def _parse_phys(spec):
    """'Dev1/ai0, Dev1/ai2' -> [('ai',0),('ai',2)];  'Dev1/port0/line0:3' -> lines 0..3"""
    out = []
    for part in str(spec).split(","):
        last = part.strip().split("/")[-1]
        m = re.match(r"([a-z]+)(\d+)(?::(\d+))?$", last)
        if not m:
            continue
        lo = int(m.group(2))
        hi = int(m.group(3)) if m.group(3) else lo
        out += [(m.group(1), i) for i in range(lo, hi + 1)]
    return out


SPI_LINES = [1, 2, 3]            # config.py DAC80508_PIN_SDI, _SCK, _CSN


def _fake_nidaqmx_modules(available=True):
    nidaqmx = types.ModuleType("nidaqmx")
    constants = types.ModuleType("nidaqmx.constants")
    system = types.ModuleType("nidaqmx.system")

    class _Enum:
        def __init__(self, name):
            self._name = name

        def __getattr__(self, attr):
            if attr.startswith("__"):
                raise AttributeError(attr)
            return f"{self._name}.{attr}"

    constants.__getattr__ = lambda name: _Enum(name)     # any enum the drivers ask for
    constants.READ_ALL_AVAILABLE = -1

    class _Chans:
        def __init__(self, task, kind):
            self.task, self.kind = task, kind

        def _add(self, physical, **kw):
            self.task.kind = self.kind
            self.task.chans += [i for _, i in _parse_phys(physical)]
            self.task.grouping = kw.get("line_grouping")

        add_ai_voltage_chan = add_ao_voltage_chan = _add
        add_do_chan = add_di_chan = _add

    class _Timing:
        def __init__(self, task):
            self.task = task

        def cfg_samp_clk_timing(self, rate, sample_mode=None, samps_per_chan=1000, **_):
            self.task.rate, self.task.mode, self.task.samps = float(rate), str(sample_mode), samps_per_chan

    class Task:
        def __init__(self, new_task_name=""):
            if not available:
                raise RuntimeError("NI-DAQmx (nidaqmx) is not installed")
            self.kind, self.chans, self.grouping = None, [], None
            self.rate = self.mode = self.samps = None
            self.t_start, self.n_read = None, 0
            self.ai_channels = _Chans(self, "ai")
            self.ao_channels = _Chans(self, "ao")
            self.do_channels = _Chans(self, "do")
            self.di_channels = _Chans(self, "di")
            self.timing = _Timing(self)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.close()

        def start(self):
            self.t_start, self.n_read = perf(), 0

        def stop(self):
            self.t_start = None

        def close(self):
            if self.kind == "do":
                for line in self.chans:
                    BENCH.ni_do.pop(line, None)     # lines float when the task is cleared

        def _port_style(self):
            return self.grouping is not None and "ALL_LINES" in str(self.grouping)

        def read(self, number_of_samples_per_channel=None, timeout=10.0):
            if self.kind == "di":
                vals = [BENCH.ni_di(x) for x in self.chans]
                if self._port_style():
                    return sum(int(v) << i for i, v in enumerate(vals))
                return vals[0] if len(vals) == 1 else vals
            if self.rate is None:                                 # on-demand single scan
                vals = [BENCH.ni_ai(c) for c in self.chans]
                return vals[0] if len(vals) == 1 else vals
            if self.t_start is None:
                self.start()
            if number_of_samples_per_channel in (None, -1):
                n = int((perf() - self.t_start) * self.rate) - self.n_read
            else:
                n = int(number_of_samples_per_channel)
                time.sleep(max(0.0, (self.n_read + n) / self.rate - (perf() - self.t_start)))
            self.n_read += n
            data = [[BENCH.ni_ai(c) + BENCH.noise(0.3e-3) for _ in range(n)] for c in self.chans]
            return data[0] if len(data) == 1 else data

        def write(self, data, auto_start=True, timeout=10.0):
            if self.kind == "ao":
                vals = data if isinstance(data, (list, tuple)) else [data]
                BENCH.advance()
                for c, v in zip(self.chans, vals):
                    BENCH.ao[c] = float(v)
            elif self.kind == "do":
                if self.chans == SPI_LINES and isinstance(data, (list, tuple)):
                    BENCH.spi_write(*data)
                    return
                if self._port_style():
                    for i, line in enumerate(self.chans):
                        BENCH.ni_do[line] = bool((int(data) >> i) & 1)
                else:
                    vals = data if isinstance(data, (list, tuple)) else [data]
                    for line, v in zip(self.chans, vals):
                        BENCH.ni_do[line] = bool(v)

    class _Devices(list):
        def __getitem__(self, key):
            if isinstance(key, str):
                return next(d for d in self if d.name == key)
            return list.__getitem__(self, key)

    class _Device:
        def __init__(self, name):
            self.name, self.product_type = name, "USB-6212 (simulated)"

    class System:
        devices = _Devices()

        @staticmethod
        def local():
            s = System()
            s.devices = _Devices([_Device("Dev1")] if available else [])
            return s

    nidaqmx.Task = Task
    nidaqmx.constants = constants
    nidaqmx.system = system
    system.System = System
    return {"nidaqmx": nidaqmx, "nidaqmx.constants": constants, "nidaqmx.system": system}


def install():
    """Fake STM32 + NI hardware. Call before anything imports `hardware`."""
    global BENCH
    BENCH = Bench()
    sys.modules.update(_fake_serial_module())
    sys.modules.update(_fake_nidaqmx_modules(available=True))
    return BENCH


def install_ni_missing():
    """nidaqmx not installed: hardware/__init__.py still imports it, so give it
    a stub whose Task() raises. The STM32 side keeps working."""
    global BENCH
    BENCH = BENCH or Bench()
    sys.modules.update(_fake_nidaqmx_modules(available=False))

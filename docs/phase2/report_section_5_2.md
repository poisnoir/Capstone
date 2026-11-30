# Phase 2 report — §5.2 Hardware Schematic (paste-ready text)

> Report text for §5.2 of the Phase 2 report (Google Doc). Paste everything
> below the line into the report, replacing the old "5.2 PCB" section. Insert
> the three figures where marked; regenerate them with the commands in
> `docs/handoff/report-5-2-hardware-schematic.md` §3. Source state: KiCad branch
> `hw/brd01-root-signals` at `f263a40`. Every number is traced in that handoff's §2.

---

## 5.2 Hardware Schematic

All tracker electronics sit on one 6-layer board, BRD-01. The field generator
(FG-01) is a separate passive coil PCB, and the pen is passive: it carries only
the sensing coil and its cable. The schematic has five child sheets under one
top-level sheet: power, driver (eight identical channel instances), receiver,
FPGA and connectors. BRD-01 has no electrical connection to the manipulator. The
FPGA streams pose to the host PC over USB-C, and the PC drives the arm
controller over its own USB link, so the field and the pose stream keep running
through any arm stop.

**[Figure 5.2a]**

*Figure 5.2a: BRD-01 top-level sheet. Excitation runs from the FPGA through the
driver to the FG-01 coils (top row). Sensing runs from the pen and reference
coils through the receiver back to the FPGA (bottom row). The host link leaves
over USB-C, and the power sheet sits above.*

The top-level sheet follows the system block diagram. Only the signals that
cross between sheets are drawn, as labelled wires between sheet pins:

- **Excitation.** The FPGA writes all eight coil commands to one DAC80508 over
  a 49.152 MHz SPI bus (`DAC_CS`, `DAC_SCLK`, `DAC_SDI`, `DAC_SDO`). The driver
  sheet turns each command into a closed-loop coil current and leaves the board
  as eight output/return pairs (`FG0–7_OUT`, `FG0–7_RETURN`) to FG-01.
- **Current monitor.** The driver sums the eight sense-resistor voltages into
  `CURRENT_SUM`, which the receiver digitises on ADC channel 0. The solver
  therefore sees the actual coil currents, not just the commanded ones.
- **Sensing.** The pen coils (`PEN1`, `PEN2`) and the fixed reference coil
  (`REF_COIL`) enter through the connectors sheet. The receiver amplifies them
  onto ADC channels 1–3. The reference path is wired but left unpopulated on
  the first build.
- **Acquisition.** The AD7768-4 returns data to the FPGA on four serial lanes
  with a shared data clock and data-ready (`ADC_DCLK`, `ADC_DOUT0–3`,
  `ADC_DRDY_N`). The FPGA configures it over SPI and controls reset, start and
  sync. One 32.768 MHz oscillator (`CLOCK_32M768`) clocks both the ADC and the
  FPGA, so excitation and sampling share one time base.
- **Control and host.** `DRIVER_FAULT_N` reports a driver overcurrent trip to
  the FPGA, which then stops excitation. `BUCK_SYNC` locks the 6 V
  pre-regulator to 1.024 MHz (32.768 MHz ÷ 32). The FPGA's USB interface
  (`USB_DP`, `USB_DM`, `USB_VBUS`) reaches the host PC through the USB-C
  connector.

**[Figure 5.2b]**

*Figure 5.2b: One of the eight identical coil-drive channels (channel 0 shown).*

Each drive channel (Figure 5.2b) takes one DAC80508 output through an
LTC1563-2 4th-order Butterworth reconstruction filter (60 kHz). It then drives
the coil from an OPA192 error amplifier and an LMH6321 current buffer powered
from the unswitched 15 V rail. A 1.00 Ω, 0.1 % sense resistor in series with
the coil closes the current loop. This is what holds the coil current constant
as coil temperature and inductance drift, which the per-coil calibration
depends on. A TLV3201 comparator on each channel trips at 1.2× the maximum coil
current; the driver sheet combines the eight trip flags onto
`DRIVER_FAULT_N`. Channel *i* carries the tone at
20 + 2*i* kHz (20–34 kHz).

**[Figure 5.2c]**

*Figure 5.2c: Receiver. Pen 1, pen 2 and the reference coil each pass through
an INA163 → ADA4940-2 chain into the AD7768-4. The coil-current monitor uses
channel 0.*

Each sensing channel (Figure 5.2c) has 100 Ω series resistors and Schottky
clamps to the ±12 V rails for input protection, followed by 10 µF DC blocking.
An INA163 instrumentation amplifier (gain 35) and an ADA4940-2 differential
driver (gain 2) follow, for 70× overall, then an RC anti-alias network into the
AD7768-4 (4.096 V reference, 256 kSPS). At that gain the strongest 34 kHz tone
reaches 3.40 V differential, inside the ±4.096 V input range. With the selected
air-core pen coil, the front end's input-referred noise is about 5.3 pT at
20 kHz, against the ≤26 pT the 150 mm tracking volume requires. Channel 2
(pen 2) is wired from the first build, so a second stylus needs no board
change; the host decides whether to use one pen or both. The channel 3
reference-coil path is also wired, but its front-end parts are not fitted on
the first build.

Power enters as 15 V from an external adapter, fused and filtered. The driver
stages take this 15 V directly, with no switch in the field path. A TPSM63604
buck converter makes +6 V, synchronised to the FPGA so its switching harmonics
stay clear of the 20–34 kHz tones. From +6 V:

- three TPS62130A converters make the FPGA's 1.0 V and 1.8 V and the 3.3 V
  logic rail;
- two TPS7A4701 low-noise regulators make the separate +5 V rails for the
  excitation (DAC and filters) and for the receiver (ADC and drivers).

The +6 V rail carries 0.33 A typical and 0.71 A worst case (0.49 A into the
switchers plus 0.22 A through the 5 V regulators). An isolated MGJ2D151515SC
converter with LT3045/LT3093 post-regulators supplies the ±12 V analogue rails
for the receiver front end and the current-loop amplifiers.

The board uses a six-layer stack, signal / ground / signal / power / ground /
signal. Six layers rather than four were chosen for escape-routing margin
under the FPGA's ball-grid package. The fast DAC and ADC buses run on the top layer
over the unbroken layer-2 ground plane, and an on-board shield can separates the driver and DC-DC zone
from the receiver and FPGA zone. The filter design is covered in §5.3 and the
FPGA timing in §5.4.

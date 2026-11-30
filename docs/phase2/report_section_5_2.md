# Phase 2 report — §5.2 Hardware Schematic (paste-ready text, rewritten for flow)

> Report text for §5.2 of the Phase 2 report (Google Doc). Paste everything
> below the line into the report, replacing the old "5.2 PCB" section. Insert
> the three figures where marked; regenerate them with the commands in
> `docs/handoff/report-5-2-hardware-schematic.md` §3. Source state: KiCad branch
> `hw/brd01-root-signals` at `f263a40`. Every number is traced in that handoff's §2.

---

## 5.2 Hardware Schematic

All of the tracker's electronics live on a single six-layer board, BRD-01. Only
two parts sit outside it, and both are passive: the field generator (FG-01), a
separate PCB of eight coils, and the pen, which holds the sensing coil and its
cable. BRD-01 is also fully independent of the robot arm. The FPGA sends each
pose to the host PC over USB-C, and the PC drives the arm controller over its
own USB link. Stopping the arm therefore never interrupts the magnetic field or
the pose stream.

The schematic follows the same split. Five child sheets (power, driver,
receiver, FPGA and connectors) hang from one top-level sheet, and the driver
sheet repeats a single coil-drive channel eight times. Figure 5.2a shows the top
level, where only the signals that cross between sheets appear. The layout
follows the system block diagram, so the drawing reads from left to right as the
signal travels.

**[Figure 5.2a]**

*Figure 5.2a: BRD-01 top-level schematic. The excitation path runs along the top
row, from the FPGA through the coil drivers to FG-01. The sensing path returns
along the bottom row, from the pen and reference coils through the receiver to
the FPGA. The host link leaves over USB-C, and the power sheet sits above.*

The excitation path starts at the FPGA, which writes all eight coil commands to
a single DAC80508 over a 49.152 MHz SPI bus (DAC_CS, DAC_SCLK, DAC_SDI and
DAC_SDO). The driver sheet turns each command into a regulated coil current and
sends it off the board as eight output and return pairs (FG0_OUT to FG7_RETURN)
to the field generator. The driver also adds up the voltage across all eight
current-sense resistors into one signal, CURRENT_SUM, which the receiver
digitises on ADC channel 0. The pose solver therefore works from the currents
actually flowing in the coils, not just the commanded values.

The sensing path runs the other way. The two pen coils (PEN1 and PEN2) and the
fixed reference coil (REF_COIL) come in through the connectors sheet, and the
receiver amplifies them onto ADC channels 1 to 3. The AD7768-4 returns its
samples to the FPGA on four serial data lanes with a shared clock and a
data-ready strobe (ADC_DCLK, ADC_DOUT0 to ADC_DOUT3 and ADC_DRDY_N). The FPGA
configures the converter over a separate SPI port and controls its reset, start
and synchronisation lines. A single 32.768 MHz oscillator (CLOCK_32M768) clocks
both the ADC and the FPGA, so excitation and sampling share one time base.

Three control signals complete the top level. DRIVER_FAULT_N tells the FPGA when
any coil driver trips on overcurrent, and the FPGA then stops excitation.
BUCK_SYNC locks the 6 V pre-regulator to 1.024 MHz (32.768 MHz ÷ 32). The FPGA's
USB interface (USB_DP, USB_DM and USB_VBUS) reaches the host PC through the
USB-C connector.

**[Figure 5.2b]**

*Figure 5.2b: One coil-drive channel (channel 0 shown). The driver sheet
contains eight identical copies.*

Figure 5.2b shows one of the eight drive channels. The DAC output first passes
through an LTC1563-2, a fourth-order Butterworth filter set to 60 kHz, which
removes the DAC's stepped output. An OPA192 error amplifier and an LMH6321
current buffer then drive the coil, powered directly from the unswitched 15 V
rail. A 1.00 Ω, 0.1 % sense resistor in series with the coil closes the loop.
This feedback holds the coil current constant as the coil warms up and its
inductance drifts, and the per-coil calibration depends on that constancy. A
TLV3201 comparator on each channel trips at 1.2 times the maximum coil current,
and the driver sheet combines the eight trip signals onto DRIVER_FAULT_N.
Channel n carries the tone at 20 + 2n kHz, so the eight channels span 20 to
34 kHz.

**[Figure 5.2c]**

*Figure 5.2c: Receiver, showing the pen 1 channel, the AD7768-4 converter and
its voltage reference. Pen 2 and the reference coil use identical channels.*

Figure 5.2c follows one sensing channel from the pen connector to the converter.
At the input, 100 Ω series resistors and Schottky clamps to the ±12 V rails
protect the amplifier, and 10 µF capacitors block any DC. An INA163
instrumentation amplifier then provides a gain of 35, and an ADA4940-2
differential driver adds a further gain of 2, for 70 in total. A small RC
network filters the signal before it enters the AD7768-4, which samples at
256 kSPS against a 4.096 V reference. At this gain the strongest tone, at
34 kHz, reaches 3.40 V differential, safely inside the ±4.096 V input range.
With the selected air-core pen coil, the receiver's noise floor is about 5.3 pT
at 20 kHz, well below the 26 pT needed for a 150 mm tracking volume.

The board supports a second stylus without modification. Channel 2 is wired for
pen 2 from the first build, and the host PC decides whether to use one pen or
both. The channel 3 reference-coil path is also wired, but its front-end parts
are left unfitted on the first build.

Power enters as 15 V from an external adapter and is fused and filtered on the
board. The coil drivers take this 15 V directly, with no switch in the field
path. A TPSM63604 buck converter produces +6 V and is synchronised to the FPGA,
which keeps its switching harmonics clear of the 20 to 34 kHz tones. From +6 V,
three TPS62130A converters generate the FPGA's 1.0 V and 1.8 V supplies and the
3.3 V logic rail. Two TPS7A4701 low-noise regulators produce separate +5 V
rails, one for the excitation circuitry (DAC and filters) and one for the
receiver (ADC and its drivers). The +6 V rail carries 0.33 A in normal operation
and 0.71 A in the worst case: 0.49 A into the switching converters plus 0.22 A
through the 5 V regulators. An isolated MGJ2D151515SC converter, followed by
LT3045 and LT3093 low-noise regulators, supplies the ±12 V analogue rails for
the receiver front end and the current-loop amplifiers.

The board uses a six-layer stack: signal, ground, signal, power, ground,
signal. Six layers were chosen over four to give enough routing room to escape
the FPGA's ball-grid package. The fast DAC and ADC buses run on the top layer
over the unbroken ground plane on layer 2, and an on-board shield can separates
the driver and DC-DC zone from the receiver and FPGA zone. Section 5.3 covers the
filter design, and Section 5.4 covers the FPGA timing.

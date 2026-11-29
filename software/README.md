# software/ — host tools (motion processing, filter, log; no pose solve)

Host-side tools: **motion processing** (scaling, limits, coordinate mapping),
**tremor filtering** (≥20 dB @6–12 Hz, ≤3 dB below 1 Hz), timestamped logging,
calibration helpers, visualization, and the MATLAB golden reference. The FPGA
still solves the pose and streams it here over USB-C `J124` at ≥100 Hz; the PC
streams the filtered setpoint to the Pico over the Pico's own USB CDC
(decision #37). Do not add a PC-side **pose** solver — the pose stays on the FPGA.

| Path | What |
|---|---|
| `anser-matlab-ref/` | Unpacked Anser MATLAB golden model, read-only. Port map in its README. |

Planned (not yet committed):

- `motion/` — scaling (20:1–1000:1), limits, coordinate mapping; filtered
  setpoint at ≥100 Hz to the Pico USB CDC.
- `filter/` — tremor filter meeting the ≥20 dB / ≤3 dB gate; sine-sweep
  verification at the tool.
- `log/` — timestamped pose logger (≥100 Hz) and replay.
- `calibration/` — 7×7 κ grid helper, Helmholtz \(A_{sens}(f)\), 98-point RMS report.
- `viz/` — live pose/volume/status view; camera/display control.
- `igtlink/` — optional host link for external viewers.

Rules:

- Do not edit `anser-matlab-ref/`; it is the golden baseline. Port changes into
  `../fpga/`.
- Do not put the pose solver here (#37). Motion processing and filtering belong
  here; the FPGA owns acquisition, demod and the LM/TRF solve.
- End-to-end latency is ≤20 ms filter-off / ≤100 ms filter-on; arm stop ≤100 ms,
  enforced locally by the Pico on a stale setpoint (>50 ms) or missing heartbeat
  (100 ms). BRD-01 has no arm connection and its field/pose continue.
- Keep logs and captured data out of git; use `data/` (gitignored) or an
  external drive.

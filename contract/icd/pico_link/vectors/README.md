# Pico link — shared conformance vectors

The ICD (`../../pico_link.md`, Rev C / #37) is a **PC ↔ Pico 2 USB CDC** link:
the PC sends a filtered setpoint pose (x, y, z, θ, φ + validity + age) and the
Pico reports state/limits/fault/encoder. Encoding, field widths, byte order,
CRC and cadence are left to the implementers (§5). Once the Pico side chooses a
frame, put the agreed vectors here so both sides test the same bytes.

Suggested layout:

```
vectors/
├─ README.md              # this file
├─ frame.md               # the chosen encoding, with a worked example
├─ setpoint_valid.json    # a valid setpoint frame + expected decode
├─ setpoint_stale.json    # setpoint age > 50 ms -> Pico local stop
├─ heartbeat_lost.json    # no heartbeat for 100 ms -> Pico local stop
└─ fault.json             # Pico fault state -> PC fault/report
```

Rules:

- A vector is a byte string plus the expected decoded fields, not a screenshot.
- Both sides add a test that reads these files; do not fork the vectors.
- Changing a vector is a contract change (bump `contract/VERSION`).
- There is no `PICO_STOP_N` level or `J123` vector: under #37 the stop is a
  setpoint/heartbeat watchdog on the Pico, and BRD-01 has no arm connection.

# robot-arm/tests — host-side integration tests

Placeholder until the Pico frame encoding is chosen (ICD §5). The tests here run
against a **mock Pico** over the PC's USB CDC, so the host side can be developed
before the arm repo is ready. There is no FPGA↔Pico test path under decision #37.

## Planned

- `mock_pico.py` — USB serial emulator: sends state/encoder frames, expects a
  100 Hz heartbeat and ≥100 Hz setpoints, and records the host's response to a
  stale setpoint or lost link.
- `test_stop.py` — stale setpoint / host stop request → arm stops within 100 ms.
- `test_heartbeat.py` — heartbeat absent for 100 ms → Pico-side local stop
  (tested on the arm side; the mock checks the host emits it).
- `test_stale_setpoint.py` — setpoint age > 50 ms → local stop.
- `test_vectors.py` — reads the shared vectors from
  `../../contract/icd/pico_link/vectors/` and checks both sides decode them the
  same way.

## Rules

- Use the shared vectors; do not fork them.
- A test that needs a real Pico is an INT-7 test, not a unit test.
- Record the contract version in the test output (this split is contract 1.2.0,
  #37).
- There are no `J123`, `PICO_STOP_N` or latch-level tests: under #37 the stop is
  a setpoint/heartbeat watchdog on the Pico.

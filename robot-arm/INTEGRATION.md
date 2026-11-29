# Integration — host PC ↔ arm side

## Layout

Keep the two repos side by side for integration:

```
~/work/
├─ Capstone/          # this monorepo (FPGA, hardware, contract)
└─ Capstone-arm/      # arm repo (Pico firmware, config, mechanics)
```

`./bootstrap.sh` clones the arm repo into `robot-arm/vendor/arm` (gitignored) if
you prefer a single workspace. It does not copy firmware into this repo.

## Link (from `contract/icd/pico_link.md` Rev C, decision #37)

The follower connects to the **host PC** over the Pico's own USB CDC. **BRD-01
has no arm connection**: no `J123`, no `PICO_TX`/`PICO_RX`, no `PICO_STOP_N`, no
`PICO_HEARTBEAT` level, no shared power or signal ground. The FPGA streams pose
to the PC over `J124`; the PC filters/scales/logs and streams the setpoint here.

| Signal | Direction | Notes |
|---|---|---|
| Filtered setpoint (x, y, z, θ, φ + validity + age) | PC → Pico | ≥100 Hz; age >50 ms → local stop |
| Commands (engage / home / stop) | PC → Pico | messages, not wire levels |
| Heartbeat | PC → Pico | 100 Hz; absent for 100 ms → local stop |
| State / limits / fault / encoder | Pico → PC | ≥50 Hz |

Cable: standard USB to the Pico, ≤1 m recommended. Motor return bonded at the
Pico, single-point bond to chassis; no motor current in the USB cable shield.
The Pico is powered from its own USB; RP2350 I/O is not 5 V tolerant.

## Test procedure

1. **Contract sync** — `capstone/tools/sync-contract.sh latest`; `--check` must
   pass (re-pin to `contract-v1.2.0`).
2. **Host-side mock Pico** — run `tests/mock_pico.py` (placeholder until the
   frame encoding is chosen). It sends state/encoder frames and checks the PC's
   setpoint/heartbeat stream; a stale setpoint or lost heartbeat must stop the
   arm within 100 ms.
3. **Pico-side ICD test** — the arm repo runs the same vectors from
   `contract/icd/pico_link/vectors/`; a stale setpoint (age >50 ms) and a missing
   heartbeat (100 ms) must each stop locally.
4. **INT-7** — end-to-end latency (≤20 ms filter-off / ≤100 ms filter-on), stop,
   tremor, 98-point accuracy, ICNIRP scan, BOM. Confirm BRD-01 field and pose
   continue through every arm stop.

## Safety

- Under #30/#37 the arm stop is **arm motion only** and is enforced locally by
  the Pico on a stale setpoint (>50 ms), missing heartbeat (100 ms), host
  request, limit or fault — within 100 ms. There is no BRD-01 arm latch and no
  hardwired driver interlock; the stop depends on the host link, the PC software,
  the Pico USB and the Pico firmware. This is accepted explicitly.
- BRD-01's `+15V_FUSED` field rail is unswitched: field, DDS/DAC and pose
  continue through any arm stop. A genuine FPGA/ADC/driver fault is the separate
  tracker-side safe state (DDS zero-scale).
- Motor current must not share the USB signal ground.

## Open items

- Frame encoding, field widths, CRC and cadence (ICD §5) — arm team chooses,
  then add vectors.
- Bench-measure end-to-end latency; the old FPGA-only ≈9.1 ms filter-off figure
  does not cover the USB→host→USB→Pico path.
- Tilt pivot and the 150 mm keep-out envelope.

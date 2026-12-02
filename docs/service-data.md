# Factory service data (from the Subaru service manual)

Specifications pulled from the 2001 Subaru Forester factory service manual, for
the variant that matches this ECU: **2.0 L SOHC naturally-aspirated (EJ202),
right-hand drive, without OBD** (the manual's `SOHC w/o OBD` section). These
numbers corroborate and sharpen the firmware analysis. In particular they put
the load axis into real kPa and confirm the ignition scale.

> Provenance: the manual's `SOHC w/o OBD` diagnostic section references ECM
> connector **E22** with **IAT on E22-17 and ground on E22-22**, which is exactly
> the [pinout](pinout.md) for this ECU, so this is the correct variant for the
> `7gdaq000` calibration. Diagnostics on this car use the **Subaru Select Monitor**
> (test-mode / read-memory connectors), not OBD-II.

## Engine

| Spec | Value |
|---|---|
| Engine | EJ202, horizontally-opposed 4-cyl, SOHC, NA |
| Displacement | 1,994 cc (bore × stroke 92 × 75 mm) |
| Compression ratio | 10.0 |
| **Firing order** | **1 – 3 – 2 – 4** (confirms the firmware) |
| Max output | 101 kW (137 HP) / 5,600 rpm |
| Max torque | 186 N·m (19.0 kgf·m) / 3,600 rpm |
| **Idle speed** | **700 ± 100 rpm** (P/N) |
| **Ignition timing at idle** | **12° ± 10° BTDC / 700 rpm** |
| Spark plug | NGK BK5E-11 (without catalyst) / RC10YC4 (with catalyst) |

## Fuel system

| Spec | Value |
|---|---|
| **Fuel pressure** | **206 – 235 kPa** (2.1–2.4 kgf/cm², **30–34 psi**), regulator vacuum hose connected |
| Fuel injector | high-impedance; DTC pass window **5–20 Ω** (≈ 12 Ω actual) |
| Injection layout | grouped/paired — #1&2 and #3&4 (see [pinout](pinout.md)) |
| Air-assist injectors | yes (air-assist solenoid on the intake manifold) |

Base rail pressure (vacuum hose off) sits about 0.3 bar above the figure above.
Injector **flow is not given** in the manual, so source or measure the EJ202
injector flow (NA EJ injectors are commonly ~360–440 cc/min at 3 bar) for the VE
calc in [aftermarket-porting.md](aftermarket-porting.md).

## Sensors

On this variant the MAP and IAT are **two separate sensors**, confirmed by
physical inspection and by the `SOHC w/o OBD` manual, which lists distinct
`Pressure Sensor` and `Intake Air Temperature Sensor` components at
FU(SOHCw/oOBD)-29 and -30. The "combined IAT & Pressure Sensor" naming in the
manual applies to the OBD/turbo variants, **not** this car, which also has **no
separate atmospheric/baro pressure sensor** (that too is an OBD/turbo-only item).

| Sensor | Factory figures | Notes |
|---|---|---|
| **MAP** (load) | idle **24.0–41.3 kPa** (180–310 mmHg); key-on **73.3–106.6 kPa** (≈ barometric) | standalone sensor; with pinout volts → transfer function below |
| IAT | NTC, **≈ 2–3 kΩ @ 20 °C** | standalone sensor; E22-17 / gnd E22-22 |
| ECT | NTC; 0.4–2.4 V warm | drives warmup corrections |
| TPS | 0.2–1.0 V closed, 4.2–4.7 V open | 5 V supply (E22-25) |
| O2 (front) | **narrowband**, 0–0.9 V | add a wideband for tuning |
| Knock | piezo, 2.5 V bias | — |
| Crank | **VR / reluctor**, ±7 V AC | reluctor trigger |

### MAP → kPa (anchors the load axis)

Pairing the manual's MAP kPa with the [pinout](pinout.md) voltages at the same two
conditions:

| Condition | MAP (manual) | Signal V (pinout) |
|---|---|---|
| Idle | 24.0–41.3 kPa (~32) | 1.2–1.8 V (~1.5) |
| Key-on (eng off) | ≈ barometric ~101 kPa | 3.4–3.6 V (~3.5) |

A linear fit through (1.5 V, 32 kPa) and (3.5 V, 101 kPa):

```
kPa ≈ 34.5 × V − 20        (V ≈ 0.029 × kPa + 0.57)
```

So the factory sensor reads roughly 0.5–4.5 V over about 0–155 kPa (a roughly
1.5-bar MAP), and the **usable NA load axis is about 20–100 kPa** (idle vacuum up
to WOT near atmospheric). Applying that as a near-uniform axis to the maps' load
rows gives the **per-row `kPa_est`** values now in
[factory-tune.md](factory-tune.md) and the CSVs, for example fuel **L0 ~20 to L6
~100 kPa** and ignition **L0 ~20 to L10 ~100 kPa**. The idle MAP above (24–41
kPa) lands at fuel **L1 ~33 kPa**, which validates the estimate. Treat the
endpoints as ±5 kPa, since a single logged MAP-vs-cell reading makes the axis
exact. This is what lets you re-axis the factory maps onto a real **rpm × kPa**
grid (see [aftermarket-porting.md](aftermarket-porting.md)).

## Cross-checks against the firmware

| Manual | Firmware | Result |
|---|---|---|
| MAP sensor, no MAF; idle 24–41 kPa, key-on ~101 kPa | load var `0x0966` is the fuel/ignition load axis | **load axis = MAP (kPa), speed-density — now with a real ~20–105 kPa range** |
| Ignition timing at idle **12° ± 10° BTDC** | ignition map reads **~16° at idle** (raw ÷ 128) | **16° sits within 12°±10° → corroborates the ÷128 scale** |
| Firing order 1-3-2-4; grouped injection; wasted spark | 2× ignition + 2× injector output-compare channels | **confirmed** |
| Idle 700 ± 100 rpm | low-rpm region of the maps | idle-target context for an aftermarket tune |
| Rev limit (not specified in manual) | ROM rev-limit constant `0x186A` ≈ 6250 rpm | ROM value stands |

*All figures are from the factory manual for reference; verify against your own
vehicle before relying on them.*

# Glossary

The shared vocabulary for this ROM teardown. Each term is defined once here;
the docs and scripts use these words and point back to this file rather than
re-defining them. If you add a term to the project, define it here first.

Addresses and sizes below describe the `7gdaq000.aus` image specifically
(65,536-byte Denso EJ202 ROM, big-endian 16-bit). The *method* generalises to
similar Denso images of the era; the *numbers* do not.

---

## Image layout

**Calibration block** — the ROM region `0x1800–0x36FF` holding the tunable data
(maps, curves, constants). Every table lives here. Decoded by
[`scripts/denso_rom.py`](scripts/denso_rom.py); see also
[`docs/memory-map.md`](docs/memory-map.md).

**Code region** — the program-code region `0x3700–0xFFFF`. It contains the
machine instructions that *reference* the calibration block, which is how the
tables are discovered.

**Calibration ID** — the firmware's own identifier for the tune, the string
`7gdaq000.aus` at `0xEF68` (`.aus` = Australian market). Different vehicles /
markets carry different IDs with different table addresses.

## The addressing idioms

**`FD B9` idiom** — the two-byte firmware opcode that loads a **table base
address**. A `FD B9 <addr>` whose `<addr>` falls inside the calibration block is
the authoritative signal that `<addr>` is a table actually used by the code.
Scanning the code region for these yields the **69 tables** in this image.

**`FD BB` idiom** — the opcode that loads an **index variable** (a sensor or
state value) shortly before or after a table base. The index variable(s) around
a table reveal its **driving input**.

**Interpolator** — a firmware routine, called after the base + index are loaded,
that reads a table and interpolates between cells. The routine address tells you
the table's shape: `0xDCB4` = 2-D RPM×load map, `0xDAD2` = 1-D curve; others
(`0xDBC0`, `0xDB1C`, `0x9CE0`, `0xDC2E`, `0x9993`) are map/table helpers.

## Table storage formats

**Framed table** — a 1-D table that is **self-describing**: a header of the form
`10 00 N0 00 00 0N` followed by `N` big-endian words. The repeated `N` makes the
header unambiguous. See [`docs/calibration-format.md`](docs/calibration-format.md).

**Bare table** — a table or curve stored with **no header**. Its length is
inferred: the words run from its base to the next referenced table start, with
trailing padding words (`0x8A82`, `0xFFFF`) trimmed.

**Preamble** — the 10-word descriptor block in front of each **primary map**'s
grid. The grid proper starts at `base + 2 × 10` bytes.

**Load-major** — the storage order of the primary-map grids: load varies fastest
(load = columns, rpm = rows) in the raw bytes. The decoder re-orients to the
display convention below.

## The primary maps

**Primary map** — the two headline rpm × load surfaces:

| Map | Address | Size | Scale |
|---|---|---|---|
| Ignition advance | `0x210E` | 11 load × 19 rpm | °BTDC = raw ÷ 128 |
| Fuel / injection | `0x23EC` | 7 load × 19 rpm | raw injection counts (scale 1.0) |

**Driving input** — the sensor or state variable that indexes a table (loaded via
`FD BB`). Known ones: `0x08EE` = **RPM**, `0x0966` = **LOAD** (smoothed; physical
unit undecoded). In the data files the *measured* form is the raw variable
address; the human-readable name is a curated label.

**Speed-density** — this ECU computes load from manifold pressure (a MAP sensor),
not airflow (no MAF). So the maps' load axis is **MAP in kPa**, and an aftermarket
port should sit on an rpm × kPa grid. See
[`docs/aftermarket-porting.md`](docs/aftermarket-porting.md).

## Units and confidence

**Q12** — the firmware's fixed-point convention: a stored word `v` represents the
real number `v / 4096`. The `*_Q12` columns in the catalog apply this.

**Exact vs. estimated** — a standing distinction throughout the repo. **Cell
values are exact** (decoded bytes). **Axis labels are estimates**: the ECU scales
sensors to index the maps rather than storing breakpoint arrays, so the rpm axis
is a uniform estimate (~0–6150 rpm) and the kPa load axis is an estimate
(~20 kPa at L0 to ~100 kPa at the top). The decoder names these helpers
`estimated_rpm_axis` / `estimated_load_kpa` to keep the line visible.

**Measured vs. curated** — how a data value was produced. **Measured**: read
directly from the ROM, reproducible by re-running the scripts. **Curated**: a
human interpretation added by hand (dimensions, driving-input names, confidence,
prior guesses) that the scripts do not emit. See the README's
[Generated vs. curated](README.md#generated-vs-curated) section.

**Confidence** — the curated tag on an identification, e.g. `verified` (the role
is established) down to `inferred-low` (a low-confidence guess). It qualifies the
curated columns, never the measured cell values.

## Subsystem family

**Subsystem family / role group** — the grouping used by the per-table gallery
([`docs/maps.md`](docs/maps.md)) to organise tables by what they do: primary
maps, ignition corrections, coolant-temp (ECT) warmup, throttle/accel (TPS),
intake-air-temp (IAT), load/MAP corrections, and an unidentified subsystem. This
grouping is curated.

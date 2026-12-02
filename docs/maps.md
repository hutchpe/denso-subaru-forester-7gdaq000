# Table gallery — heatmaps by subsystem

A heatmap for every table whose purpose is confirmed or inferred, grouped by the sensor or subsystem that drives it. The 2-D maps render as heatmaps and the 1-D curves as annotated heatmap strips. The cell values are exact, but the axis *labels* are estimates, and for non-primary 2-D maps the row and column layout is approximate (see [tables.md](tables.md#axes)). Full role data is in [`data/table_roles.csv`](../data/table_roles.csv).

> Reproduce: `python scripts/render_tables.py rom.bin data/table_roles.csv images/tables`


## 1 · Primary maps

The main rpm×load maps and the engine limits. Fuel and ignition are the two you tune, and the rest are secondary or limit maps.

**0x186A — Rev-limit constant block** · `34x1` · inferred-low  

![0x186A Rev-limit constant block](../images/tables/0x186a.png)

**0x18AE — RPM-indexed curve** · `18x1` · verified  

![0x18AE RPM-indexed curve](../images/tables/0x18ae.png)

**0x18D2 — Small RPM map → 0x09D4/6 (dwell/idle?)** · `10x1` · verified  

![0x18D2 Small RPM map → 0x09D4/6 (dwell/idle?)](../images/tables/0x18d2.png)

**0x1E10 — Secondary load×rpm map (combined w/ 0x1DF4)** · `12x12` · verified-dir  

![0x1E10 Secondary load×rpm map (combined w/ 0x1DF4)](../images/tables/0x1e10.png)

**0x210E — Ignition advance map** · `11x19` · -  

![0x210E Ignition advance map](../images/tables/0x210e.png)

**0x23EC — Fuel / injection map** · `7x19` · verified-dir  

![0x23EC Fuel / injection map](../images/tables/0x23ec.png)

**0x26BC — Rev-limit / RPM-threshold map** · `9x10` · verified-dir  

![0x26BC Rev-limit / RPM-threshold map](../images/tables/0x26bc.png)


## 2 · Ignition corrections

1-D curves the ignition routine chains onto the base advance (`0x210E`) via the `0xDAD2` interpolator.

**0x20E0 — Ignition correction curve** · `12x1` · verified-dir  

![0x20E0 Ignition correction curve](../images/tables/0x20e0.png)

**0x20F8 — Ignition correction curve** · `11x1` · inferred-low  

![0x20F8 Ignition correction curve](../images/tables/0x20f8.png)

**0x29AC — Ignition correction curve** · `7x1` · inferred-low  

![0x29AC Ignition correction curve](../images/tables/0x29ac.png)


## 3 · Coolant-temp (ECT) warmup family

The largest correction family: 22 curves indexed by coolant temperature (`0x0924`). Most fall as the engine warms, with more enrichment or adjustment when cold, and several are primary+backup pairs.

**0x1AD6 — Coolant-temp correction** · `9x1` · inferred-med  

![0x1AD6 Coolant-temp correction](../images/tables/0x1ad6.png)

**0x1AF0 — Coolant-temp correction** · `3x1` · inferred-med  

![0x1AF0 Coolant-temp correction](../images/tables/0x1af0.png)

**0x1B00 — Coolant-temp correction** · `14x1` · inferred-med  

![0x1B00 Coolant-temp correction](../images/tables/0x1b00.png)

**0x1B24 — Coolant-temp correction** · `14x1` · inferred-med  

![0x1B24 Coolant-temp correction](../images/tables/0x1b24.png)

**0x1B4A — Coolant-temp correction** · `11x1` · inferred-med  

![0x1B4A Coolant-temp correction](../images/tables/0x1b4a.png)

**0x1B68 — Coolant-temp correction** · `15x1` · inferred-med  

![0x1B68 Coolant-temp correction](../images/tables/0x1b68.png)

**0x1D36 — Coolant-temp correction** · `11x1` · inferred-med  

![0x1D36 Coolant-temp correction](../images/tables/0x1d36.png)

**0x1D54 — Coolant-temp correction** · `11x1` · inferred-med  

![0x1D54 Coolant-temp correction](../images/tables/0x1d54.png)

**0x1D72 — Coolant-temp correction** · `11x1` · inferred-med  

![0x1D72 Coolant-temp correction](../images/tables/0x1d72.png)

**0x1D90 — Coolant-temp correction** · `11x1` · inferred-med  

![0x1D90 Coolant-temp correction](../images/tables/0x1d90.png)

**0x1DAE — Coolant-temp correction** · `11x1` · inferred-med  

![0x1DAE Coolant-temp correction](../images/tables/0x1dae.png)

**0x1DFA — Coolant-temp correction** · `11x1` · inferred-med  

![0x1DFA Coolant-temp correction](../images/tables/0x1dfa.png)

**0x1F5E — Coolant-temp correction** · `35x1` · inferred-med  

![0x1F5E Coolant-temp correction](../images/tables/0x1f5e.png)

**0x2032 — Coolant-temp correction** · `11x1` · inferred-med  

![0x2032 Coolant-temp correction](../images/tables/0x2032.png)

**0x2064 — Coolant-temp correction** · `11x1` · inferred-med  

![0x2064 Coolant-temp correction](../images/tables/0x2064.png)

**0x22E4 — Coolant-temp correction** · `11x5` · inferred-med  

![0x22E4 Coolant-temp correction](../images/tables/0x22e4.png)

**0x2370 — Coolant-temp correction** · `4x13` · inferred-med  

![0x2370 Coolant-temp correction](../images/tables/0x2370.png)

**0x2588 — Coolant-temp correction** · `9x10` · inferred-med  

![0x2588 Coolant-temp correction](../images/tables/0x2588.png)

**0x29CC — Coolant-temp correction** · `3x1` · inferred-med  

![0x29CC Coolant-temp correction](../images/tables/0x29cc.png)

**0x29DA — Coolant-temp correction** · `3x1` · inferred-med  

![0x29DA Coolant-temp correction](../images/tables/0x29da.png)

**0x2B7E — Coolant-temp correction** · `11x1` · inferred-med  

![0x2B7E Coolant-temp correction](../images/tables/0x2b7e.png)

**0x2B9C — Coolant-temp correction (disabled ×1.0)** · `11x1` · inferred-med  

![0x2B9C Coolant-temp correction (disabled ×1.0)](../images/tables/0x2b9c.png)


## 4 · Throttle / acceleration (TPS) family

Tables indexed by the throttle/acceleration input (`0x090E`): acceleration enrichment and transient fuel/spark.

**0x18E7 — Throttle/accel correction** · `11x17` · inferred-med  

![0x18E7 Throttle/accel correction](../images/tables/0x18e7.png)

**0x1DE6 — Throttle/accel correction** · `10x1` · inferred-med  

![0x1DE6 Throttle/accel correction](../images/tables/0x1de6.png)

**0x2790 — Throttle/accel correction** · `9x1` · inferred-med  

![0x2790 Throttle/accel correction](../images/tables/0x2790.png)

**0x27A2 — Throttle/accel correction** · `9x1` · inferred-med  

![0x27A2 Throttle/accel correction](../images/tables/0x27a2.png)

**0x27B4 — Throttle/accel correction** · `4x12` · inferred-med  

![0x27B4 Throttle/accel correction](../images/tables/0x27b4.png)

**0x285E — Throttle/accel correction** · `11x6` · inferred-med  

![0x285E Throttle/accel correction](../images/tables/0x285e.png)

**0x29BA — Throttle/accel correction** · `9x1` · inferred-med  

![0x29BA Throttle/accel correction](../images/tables/0x29ba.png)

**0x2F60 — Throttle/accel correction** · `5x10` · inferred-med  

![0x2F60 Throttle/accel correction](../images/tables/0x2f60.png)


## 5 · Intake-air-temp (IAT) family

Tables indexed by the IAT sensor (`0x08DC`, ADC ch `0x00AA`): air-density and charge-temperature corrections.

**0x297A — Intake-air-temp correction** · `25x1` ·  ADC ch 0x00AA  

![0x297A Intake-air-temp correction](../images/tables/0x297a.png)

**0x2A6C — Intake-air-temp correction** · `4x19` ·  ADC ch 0x00AA  

![0x2A6C Intake-air-temp correction](../images/tables/0x2a6c.png)

**0x2B32 — Intake-air-temp correction** · `7x1` ·  ADC ch 0x00AA  

![0x2B32 Intake-air-temp correction](../images/tables/0x2b32.png)


## 6 · Load / MAP corrections

1-D and small 2-D tables indexed by the load (MAP) axis (`0x0966`).

**0x1B86 — Load(MAP)-indexed correction** · `18x1` · verified-dir  

![0x1B86 Load(MAP)-indexed correction](../images/tables/0x1b86.png)

**0x1BAA — Load(MAP)-indexed correction** · `13x4` · verified-dir  

![0x1BAA Load(MAP)-indexed correction](../images/tables/0x1baa.png)

**0x1C3A — Load(MAP)-indexed correction** · `18x1` · verified-dir  

![0x1C3A Load(MAP)-indexed correction](../images/tables/0x1c3a.png)

**0x1C5E — Load(MAP)-indexed correction** · `4x13` · verified-dir  

![0x1C5E Load(MAP)-indexed correction](../images/tables/0x1c5e.png)

**0x1CC8 — Load(MAP)-indexed correction** · `7x1` · verified-dir  

![0x1CC8 Load(MAP)-indexed correction](../images/tables/0x1cc8.png)

**0x1FF0 — Load(MAP)-indexed correction** · `13x1` · verified-dir  

![0x1FF0 Load(MAP)-indexed correction](../images/tables/0x1ff0.png)

**0x253C — Load(MAP)-indexed correction** · `17x1` · verified-dir  

![0x253C Load(MAP)-indexed correction](../images/tables/0x253c.png)

**0x255E — Load(MAP)-indexed correction** · `21x1` · verified-dir  

![0x255E Load(MAP)-indexed correction](../images/tables/0x255e.png)

**0x2816 — Load(MAP)-indexed correction** · `36x1` · verified-dir  

![0x2816 Load(MAP)-indexed correction](../images/tables/0x2816.png)


## 7 · Unidentified subsystem (speed/gear/EGR?)

A self-contained group on an input that is confirmed to drive them but not yet physically named (`0x0B78`/`0x0B68`/`0x0BCE`). Low confidence, shown for completeness.

**0x2CDA — Aux subsystem table (low confidence)** · `4x28` · inferred-low  

![0x2CDA Aux subsystem table (low confidence)](../images/tables/0x2cda.png)

**0x2DD0 — Aux subsystem table (low confidence)** · `20x1` · inferred-low  

![0x2DD0 Aux subsystem table (low confidence)](../images/tables/0x2dd0.png)

**0x2DF8 — Aux subsystem table (low confidence)** · `19x1` · inferred-low  

![0x2DF8 Aux subsystem table (low confidence)](../images/tables/0x2df8.png)

**0x2E1E — Aux subsystem table (low confidence)** · `11x14` · inferred-low  

![0x2E1E Aux subsystem table (low confidence)](../images/tables/0x2e1e.png)

**0x2FC6 — Aux subsystem table (low confidence)** · `7x7` · inferred-low  

![0x2FC6 Aux subsystem table (low confidence)](../images/tables/0x2fc6.png)


## Not shown

12 tables have no confirmed/inferred purpose yet (pure constant blocks or aux state variables whose driver is unidentified): `0x1A88`, `0x1CDE`, `0x1DD4`, `0x1FA4`, `0x200A`, `0x2022`, `0x22C4`, `0x2660`, `0x28E8`, `0x292C`, `0x2B1C`, `0x3028`. See [`data/table_catalog.csv`](../data/table_catalog.csv) for their raw ranges.

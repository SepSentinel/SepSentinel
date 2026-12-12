# SepSentinel readout board — Rev B as applied

**26 November 2026 · applies the Rev B engineering change order of 8 November to the KiCad source**

Rev A is the previous commit of this folder on `main`. This document explains Rev B; `SepSentinelCircuit_RevB_ChangeLog.csv` lists every individual change, one row each.

| File | State |
|---|---|
| `SepSentinelCircuit.kicad_sch` | **Rev B.** Redrawn on one A3 sheet, saved by KiCad 10.0.6 in the same file format as 10.0.5. |
| `SepSentinelCircuit.csv` | **Rev B** bill of materials, exported from the schematic by KiCad. |
| `SepSentinelCircuit_RevB.pdf` | KiCad plot of the Rev B schematic. |
| `SepSentinelCircuit_RevB_ChangeLog.csv` | **Change log sheet:** 169 rows covering files, parts removed, renumbered, re-valued and added, every pin whose connection changed, and what was deliberately left alone. Built by comparing KiCad's own netlists of Rev A and Rev B. |
| `SepSentinelCircuit.kicad_pcb` | **Unchanged (still Rev A).** It holds only unplaced, unrouted footprints, so it is brought up to date with one command — see section 6. |
| `.kicad_pro`, `.kicad_prl`, `sym-lib-table`, `fp-lib-table` | Unchanged. |

---

## 1. Three decisions made for you — confirm them

1. **The analog front end is now the AD5941 (48-lead LFCSP), not the AD5940 (56-ball WLCSP).** The uploaded schematic already had an unwired AD5941 placed next to the wired AD5940, and a board cannot carry both. The ECO (C4) made the swap conditional on the AD5941 having DE0, AIN0, RC0_0/RC0_1 and RCAL0/RCAL1; the datasheet pin table lists all of them, and the two parts share one datasheet and the same measurement blocks. The AD5941 has three GPIOs instead of eight and no AIN6; Rev B uses one GPIO and does not use AIN6. If the team is staying with the WLCSP, the same nets can be regenerated on the AD5940.
2. **The temperature sensor is the TMP117 already placed on the sheet** (the ECO allowed MAX30205 or TMP117). ADD0 is tied to ground, giving I²C address 0x48.
3. **The sheet was redrawn** in labelled blocks on A3. On A4 the parts overlapped and the AD5941 hung off the page. Every existing part keeps its identity (internal ID, reference, footprint), so 22 of the 23 footprints in the board file stay linked; the 23rd is the AD5940, which goes.

Reference designators follow the ECO so the two documents can be read side by side. That renames two symbols that were on the sheet but not yet on the board: **AD5941 U7 → U3**, **TMP117 U6 → U7**. **U6 is now the 1.8 V regulator.**

---

## 2. What changed, against the ECO

| ECO | Change | Parts |
|---|---|---|
| B1 | MAX30102 VDD moved from +3V3 to a new **+1V8** rail; VLED+ stays on +3V3 with bulk capacitance | U6 AP2112K-1.8, C12, C13, C23; C9 now on +1V8 |
| B1b | MAX30102 PGND → GND | wire |
| B2 | Charger output → **+BATT**, with input and output capacitors; charge status to LED and MCU | C16, C17, D1, R15, R16, R17 |
| B3 | AFE RESET → nRF **P0.05** with pull-up | R10 |
| B4 | I²C resistors rewired from in-series to pull-ups; third pull-up added | R4 (SCL), R5 (SDA), R14 (INT) |
| B5 | Decoupling on every AFE supply pin, both regulators and the charger; regulator and reference capacitors set to datasheet values | C14, C15, C20, C21, C22, C26; C1, C2, C4, C5 → 0.47 µF, C3 → 4.7 µF |
| R1 | Calibration resistor across RCAL0–RCAL1 | R8 10 kΩ 0.1 % |
| R2 | J2 carries three working electrodes: **1 lactate → SE0, 2 IL-6 → DE0, 3 pH → R11 → AIN0, 4 RE, 5 CE, 6 shield → AGND** | R11, R19 |
| R3 | Two-electrode jumper (RE to CE) | JP1 |
| R4 | External R_TIA position and stability capacitor across RC0_0–RC0_1 | R9 (not fitted), C10 |
| R5 | Test points | TP1–TP9 |
| R6 | SPI and AFE interrupt moved to **P0.13–P0.17** | labels only |
| R7 | Filtered analog supply and a single analog/digital ground tie | FB1, C19, R18 |
| C1 | Temperature sensor wired | U7 TMP117, C18 |
| C2 | Battery monitor into **P0.29/AIN5** | R12, R13, C11 |
| C3 | USB fuse, ESD array, and data lines to the module | F1, U8, C31 |
| C4 | Package change to AD5941 | U3 |
| C5 | Crystal position, not fitted | Y1, C24, C25 |
| C6 | "No USB while electrodes touch a person" | note on the sheet — put it on the silkscreen too |

51 symbols added (42 parts and 9 test-point pads), 5 capacitor values changed, 1 part removed (AD5940). The BOM is 66 parts, 6 of them not fitted (R9, Y1, C24, C25, U9, C29).

**If you have a cable or adapter wired for Rev A's J2, it no longer fits:** pin 2 was RE and is now the IL-6 working electrode; pin 3 was CE and is now the pH working electrode; RE and CE are on pins 4 and 5.

---

## 3. Where Rev B departs from the ECO, and why

The ECO was written from a PDF export and left six items marked "confirm in the datasheet". Doing that, with the real source open, changed the following.

1. **Charge-status pin (corrects the ECO).** The ECO wired STAT straight to P0.06 as an open-drain signal. On the MCP73831 it is a three-state output that drives up to the charger's supply — 5 V — when charging completes, which exceeds the limit of a 3.3 V nRF pin. R16/R17 (100 kΩ / 150 kΩ) divide it to about 3.0 V. D1 lights while charging.
2. **I²C resistors.** In the KiCad source R4 and R5 are in series with SCL and SDA (the ECO read them as INT and SCL). They are now the SCL and SDA pull-ups and the new R14 is the INT pull-up. Pull-ups go to +3V3: the MAX30102's logic pins are rated to 6 V even with VDD at 1.8 V.
3. **Regulator and reference capacitors.** The datasheet pin table asks for 470 nF on DVDD_REG_1V8, VREF_2V5 and VBIAS_CAP and 4.7 µF on VREF_1V82; Rev A had 0.1 µF on all of them. AVDD_REG has no value in the pin table; it is set to 0.47 µF like its neighbour and listed in section 7.
4. **Parts the datasheet requires that the ECO missed:** C27 and C28 (100 nF on VBIAS0 and VZERO0), C30 (1 µF on AIN4/LPF0, the low-power TIA's output filter), and C10 fitted rather than optional (100 nF between RC0_0 and RC0_1 stabilises the low-power TIA). C26 is a second AVDD capacitor because the LFCSP has AVDD pins on two sides. C31 is the module's VBUS capacitor.
5. **pH input buffer position.** The ECO said a buffer "goes in front of AIN0 if drift is seen". The datasheet check supports providing for it now: the AIN0 pin leaks up to ±1.5 nA, and ADI's own pH application uses an external buffer. U9 (MCP6001, about 1 pA input current) and C29 are footprints only. As built, R19 (0 Ω) connects the electrode to AIN0 exactly as the ECO specified; to buffer, fit U9 and C29 and remove R19.
6. **Crystal value.** 16 MHz, not 32 MHz — the pin table specifies a 16 MHz crystal. Not fitted either way.
7. **Net names.** The analog rails are named AVDD and AGND to match the AD5941 pin names.

---

## 4. Pin map for firmware

| Signal | nRF52840 pin (module pad) | Other end |
|---|---|---|
| ECHEM_CS | P0.13 (37) | U3 pin 15 |
| SPI_SCK | P0.14 (36) | U3 pin 16 |
| SPI_MOSI | P0.15 (39) | U3 pin 17 |
| SPI_MISO | P0.16 (38) | U3 pin 18 |
| ECHEM_INT | P0.17 (41) | U3 GPIO0, pin 19 |
| AFE_RESET | P0.05 (21) | U3 pin 22, active low |
| CHG_STAT | P0.06 (22) | high ≈ 3.0 V = charge complete; low with USB present = charging |
| VBAT_SENSE | P0.29/AIN5 (10) | +BATT ÷ 2 |
| OPTICAL_INT | P0.20 (44) | MAX30102 INT |
| I2C_SCL / I2C_SDA | P0.21 (43) / P0.22 (46) | MAX30102 0x57, TMP117 0x48 |
| USB D+ / D− | pads 35 / 34 | J5 through U8 |

P0.00–P0.04 are free again (P0.00/P0.01 for a 32 kHz crystal; P0.02/P0.03 are low-frequency-only pins on this module and must not carry SPI).

Firmware notes that follow from the datasheet check:
- `RcalVal = 10000.0`.
- **pH read:** the ADC's negative input has no RE0 option. Read positive = VRE0, negative = AIN0 and invert the sign. Keep the reference electrode held at a defined potential during the read — every ADC input must sit between 0.2 V and 2.1 V, so a fully floating cell will not measure.
- **IL-6 on DE0:** the high-speed TIA's gain on this pin tops out at 160 kΩ. Board Validation Protocol Part A tells you whether that is enough.

---

## 5. Checks run on this file

- Loaded, re-saved and rule-checked by **KiCad 10.0.6**: **0 errors**. Two warnings remain on any machine ("both GND and DGND…", "both +3V3 and VLED+…"); they come from hidden power pins inside the downloaded AD5941 and MAX30102 symbols and are harmless. Six further warnings appeared only because the custom libraries were not on the checking machine.
- KiCad's exported netlist was compared pin by pin with a separately written list of the intended connections: all 297 pins of all 75 symbols are where they should be: 240 on their intended nets with nothing extra and nothing missing, and the 57 pins meant to be unused left unconnected.
- AD5941 pin numbers were checked against the datasheet pin table, and the nRF module pads used against Raytac's pin table.
- Not checked here: anything that needs the board laid out (design rules, footprint fit).

---

## 6. Bringing the board file up to date

1. Open the project in KiCad 10. In the schematic editor run **Inspect → Electrical Rules Checker**. Expect the two warnings above and no errors.
2. In the PCB editor run **Tools → Update PCB from Schematic** with **Delete footprints with no symbols** ticked. That removes the AD5940 footprint and adds the new ones.
3. This needs the footprint library `AD5941` (footprint `QFN50P700X700X80-49N`) that the AD5941 symbol points to. It is not in this project's `fp-lib-table`, and the three libraries that are listed point to `/Users/isaacshen/Downloads/…`. Copy all four into the project folder and reference them as `${KIPRJMOD}/…` so the project opens on any computer.

Layout rules, with Rev B designators:
- Pour AGND under U3 and J2. **R18 is the only AGND–GND connection**; place it under U3.
- SE0, DE0, RE0, CE0 and AIN0 traces short (under 20 mm), no digital traces beneath them, guarded with AGND.
- C20 and C26 at the two AVDD pins (30, 41), C21 at DVDD (6), C22 at IOVDD (26): within 2 mm, each with its own via.
- C10 and R9 at pins 2–3; R8 at pins 32–33.
- U3 at least 15 mm from the module's antenna end.
- Route D+ and D− through U8: in on pins 1 and 3, out on pins 6 and 4.
- U7 on the skin side if it is to read skin temperature.

---

## 7. Still open before ordering boards

1. **AD5941 or AD5940** — confirm the swap (section 1).
2. **U3 exposed pad** is wired to AGND, the usual practice for this package family; the datasheet text retrieved did not state it. Check the pin-configuration figure, and that the footprint numbers the pad 49.
3. **AVDD_REG capacitor value** (C2, 0.47 µF assumed).
4. **pH buffer** — decide after the first iridium-oxide drift measurement. A microneedle-sized electrode worn for days is the case most likely to need it.
5. **USB firmware loading** needs a USB bootloader flashed once over SWD (J4), so the programmer is still required for first bring-up.
6. **Board Validation Protocol** refers to the sensor header as J4 and says there is no R_CAL footprint. On this board the sensor header is **J2** (J4 is the programming header) and R8 is fitted; for the dummy cell fit the JP1 shunt on pins 1–2.

## Sources

- Analog Devices, *AD5940/AD5941 data sheet*, Rev. G — pin table, low-power TIA, ADC multiplexer, specifications. https://www.analog.com/media/en/technical-documentation/data-sheets/ad5940-5941.pdf
- Maxim/Analog Devices, *MAX30102 data sheet* — absolute maximum ratings, pin description.
- Microchip, *MCP73831/2 data sheet* (DS20001984) — STAT output type and levels.
- Raytac, *MDBT50Q-1MV2 specification*, Ver. K — pin assignment, low-frequency-only pins.
- SepSentinel Rev B engineering change order, 8 November 2026 (`SepSentinel_Board_RevB_ECO.md`).

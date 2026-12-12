# SepSentinel Board Rev B: Layout Notes (draft 1)

Date: 29 November 2026. Source: `SepSentinelCircuit.kicad_sch` on branch `circuit-rev-b` (commit 0fbf56d). The schematic was not changed.

## 1. Status

The Rev B board is placed and fully routed: all 49 nets are connected and the design-rule check reports no errors. It is a first complete draft, not a release. It has not been opened in KiCad 10 and no fabrication files have been made. The circuit lead should work through section 5 before anything is ordered.

| Item | Value |
| --- | --- |
| Size, layers | 55 x 38 mm, 2 copper layers, all parts on the top side |
| Parts | 75 footprints: 69 fitted, 6 not fitted (R9, Y1, C24, C25, U9, C29) |
| Netlist check | 297 of 297 schematic pins carry the same net on the board |
| Tracks | 579 segments: 228 placed by hand (locked), 351 by the autorouter |
| Vias | 138, all 0.6 mm pad / 0.3 mm hole. 64 are ground stitching, 5 sit in the AD5941 paddle |
| Track widths | 0.2 mm signals, 0.3 mm power, 0.4 mm 3.3 V trunk, 0.25 mm stubs at the AD5941 pins |
| Clearance | 0.15 mm (your project file said 0.2 mm; see section 4) |
| Bottom layer | Ground plane in one piece per ground. 95 mm of track on it, against 837 mm on top |
| Design-rule check | KiCad 7.0.11: 0 unconnected, 0 clearance errors. 2 warnings: the USB connector outline overhangs the board edge, as intended |

## 2. Floor plan

- **Radio module (U4)** top-left, antenna along the top edge. No copper beside or under the antenna, out to the board edge.
- **AD5941 (U3)** on the right, rotated so pins 45 to 48 (the electrode pins) face the electrode header J2 and the SPI pins face the module.
- **Electrode header J2** on the right edge, pin 1 at the bottom. **JP1** (RE to CE shunt) above it.
- **USB-C (J5)** bottom-left edge, with the protection part, fuse, charger and battery header along the bottom.
- **Optical sensor (U5), 1.8 V regulator (U6), temperature sensor (U7)** between the module and the AD5941.
- **Programming header J4** on the top edge, labelled CLK DIO 3V3 GND.

## 3. What was done by hand, and why

**Two grounds, joined once.** Everything right of x = 35.3 mm is analog ground (AGND) on both layers; everything left is digital ground (GND). R18 is the only join, and it sits on the boundary. The AD5941's three digital-ground pins and the grounds of C21 and C22 are taken straight out of the analog area to the digital plane.

**Electrode tracks.** WE_LAC, WE_IL6, RE and CE run on the top layer from the chip to their test points and J2 with no vias. Lengths: WE_LAC 18.8 mm, WE_IL6 16.8 mm, CE 9.8 mm, RE 25.3 mm including its branch to JP1. RE passes north of the AGND pin, so AGND sits between RE and CE at the connector. WE_PH crosses once on the bottom layer to reach R11.

**Reference and bias parts.** Every capacitor and resistor on the AD5941's analog pins (C2, C3, C4, C5, C10, C19, C20, C26, C27, C28, C30, R8, R19) connects to its pin on the top layer without vias. The paddle has five vias to the bottom AGND plane.

**3.3 V supply.** The whole net is hand-routed as a tree from the regulator U1, so the radio and sensor current never flows through the analog area. One branch feeds the AD5941 (R10, pin 26, FB1, TP7, then under the chip to pin 6). One trunk feeds the module (29 mm, about 41 milliohm). One feeds the sensors and J4.

**USB.** D+ and D- run as a pair on the top layer from the module through U8 to the connector, 23.1 and 22.6 mm, no vias.

**Autorouter.** The remaining digital signals (SPI, I2C, programming, charger, battery sense) were routed by Freerouting 1.9.0, set to keep to the top layer and use the bottom only for short hops. Ground stitching vias were then added on a 3 mm grid.

## 4. Changes outside the board file

- **Project file.** `SepSentinelCircuit.kicad_pro` is your file with three additions: the Default net class clearance is 0.15 mm instead of 0.2 mm, there is a Power net class (0.3 mm tracks) for +3V3, +1V8, +5V, +BATT, VBUS, AVDD, GND and AGND, and the track width list has 0.2, 0.25, 0.3 and 0.4 mm. All other rules are yours (0.2 mm minimum track, 0.5 mm copper to edge, 0.25 mm hole clearance).
- **Three footprints come from KiCad's standard library**, because your own footprint libraries are on a Mac path that is not in the repository:

| Part | Schematic footprint | Footprint on the board | Check |
| --- | --- | --- | --- |
| U3 AD5941 | AD5941:QFN50P700X700X80-49N | Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.1x5.1mm | Matches the Analog Devices CP-48-4 drawing (7 x 7 mm, 0.5 mm pitch, 5.1 mm paddle = pad 49). Not compared with your footprint, which I do not have |
| U4 module | MDBT50Q-1MV2:XCVR_MDBT50Q-1MV2 | RF_Module:Raytac_MDBT50Q | All 61 pads at the same positions as in your Rev A board |
| U5 optical | MAX30102EFD_T:XDCR_MAX30101EFD_ | OptoDevice:Maxim_OLGA-14_3.3x5.6mm_P0.8mm | All 14 pads at the same positions as in your Rev A board |

## 5. Checks for the circuit lead before ordering

1. **Open it in KiCad 10 and run the design-rule check there.** The board file is in KiCad 7 format; KiCad 10 converts it on opening. Press B to refill the copper zones first. I could not run KiCad 10, so this step is untested.
2. **Update PCB from Schematic.** Leave "replace footprints with those specified by symbols" and "delete footprints with no symbols" unticked the first time, or KiCad swaps the three footprints in section 4. The footprints are linked to the schematic symbols by their IDs, the same way as in your Rev A board.
3. **AD5941 footprint.** Compare U3 on the board with your own AD5941 footprint and the datasheet land pattern.
4. **Autorouted tracks.** Look over the 351 autorouted segments, mainly the SPI and I2C lines between the module and the AD5941. They pass the rule check but nobody has reviewed them.
5. **Vias under the module.** SPI_SCK, SPI_MISO, I2C_SCL and AFE_RESET are on inner-row module pads, which cannot reach the outside on the top layer at these rules, so three of them drop through vias under the module. Order the board with tented (covered) vias. In a later revision, moving those four signals to outer-row pads removes the vias; the nRF52840 lets firmware choose the pins.
6. **Antenna.** J4 is about 3 mm from the antenna end of the module. Check Raytac's layout guide for metal near the antenna and move J4 if range matters for this prototype.
7. **Vias in the AD5941 paddle.** Five open vias sit under the solder paste. This is normal practice, but tell the assembler, or ask for them to be plugged.
8. **No mounting holes and no fiducials.** Add them if the enclosure or the assembler needs them.
9. **Optical sensor faces up.** U5 is on the top side with everything else. That suits bench work; a worn version needs it on the skin side.

## 6. Known compromises

- C2 and C4 (the AVDD_REG and VREF_2V5 capacitors) are about 5 mm from their pins, because the DVDD capacitor C21 and the TIA network take the space next to the chip.
- C21's ground return and the DVDD feed each use a bottom track across the analog plane (6 mm and 9 mm). A four-layer board would remove both.
- The two AVDD pins are joined by a 7.8 mm bottom track under one corner of the chip.
- The crystal parts (Y1, C24, C25, not fitted) are placed at the top-left of the AD5941 and their tracks were autorouted.
- Only connectors and ICs have reference labels on the silkscreen. Use the assembly drawing for the small parts.
- SMD pads join the ground pours through thermal spokes, which makes hand soldering easier.

## 7. Files

All paths are inside `SepSentinelCircuit/`.

- `SepSentinelCircuit.kicad_pcb`: the new board. `SepSentinelCircuit.kicad_pro`: the project file with the changes in section 4. The schematic and the other files are unchanged.
- `layout/renders/`: top copper with silkscreen, bottom copper seen from the top, assembly drawing, both copper layers together.
- `layout/DRC_report_KiCad7.txt`: the full rule-check report. The 75 "footprint library" warnings in it come from my setup, which has no library table, and should not appear in yours.
- `layout/scripts/`: the placement table, the hand-routed tracks and the scripts that rebuild the board from the schematic. Not needed to use the board.

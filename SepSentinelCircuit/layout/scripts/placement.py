"""Board outline and part placement for SepSentinel Rev B (mm, origin = board top-left).

Rotation is KiCad's (positive = counter-clockwise on screen).
For 2-pad parts:  rot 0 -> pad1 left, 90 -> pad1 bottom, 180 -> pad1 right, 270 -> pad1 top.
"""

W, H = 55.0, 38.0          # board size
AGND_X = 35.3              # analog ground island starts here (x >= AGND_X)

# U3 (AD5941) centre; rotated so electrodes face right, SPI faces left
U3X, U3Y = 40.0, 19.0

P = {
    # ---- radio module (antenna along the top edge, top-left corner) ----
    'U4': (8.6, 8.4, 0),

    # ---- analog front end ----
    'U3': (U3X, U3Y, 270),
    # top side: TIA network, DVDD decoupling, reference/bias caps
    'C10': (42.9, 13.9, 0),      # RC0_0 / RC0_1, directly above pins 3 / 2
    'R9': (42.9, 12.35, 0),      # DNP, parallel with C10
    'C21': (40.25, 13.15, 90),   # DVDD pin 6
    'C4': (41.8, 9.5, 90),      # VREF_2V5 pin 4
    'C2': (40.2, 9.5, 90),      # AVDD_REG pin 5
    'C27': (38.65, 12.2, 90),    # VBIAS0 pin 8
    'C28': (37.1, 12.2, 90),     # VZERO0 pin 9
    'TP8': (38.0, 9.4, 0),       # VBIAS0
    'TP9': (35.3, 13.2, 0),      # VZERO0
    'Y1': (34.2, 10.4, 0),       # DNP crystal
    'C24': (32.4, 13.4, 0),      # DNP
    'C25': (34.2, 7.6, 0),       # DNP
    # left side: digital
    'C1': (33.4, 15.7, 180),     # DVDD_REG_1V8 pin 14
    'R10': (33.4, 22.3, 0),      # RESET pull-up, pin 22
    'R18': (35.3, 25.0, 180),    # AGND-GND tie across the island boundary
    # bottom side
    'C22': (37.75, 25.6, 270),   # IOVDD pin 26
    'C20': (39.75, 25.6, 270),   # AVDD pin 30
    'C5': (41.3, 25.6, 270),     # VBIAS_CAP pin 31
    'R8': (42.9, 25.6, 90),      # RCAL0 / RCAL1 pins 32 / 33
    'C19': (39.75, 28.8, 270),   # AVDD bulk
    'FB1': (37.2, 28.4, 0),      # +3V3 -> AVDD
    'TP7': (34.6, 30.4, 0),      # +3V3
    # right side
    'C3': (46.6, 19.3, 0),       # VREF_1V82 pin 43
    'C26': (46.6, 20.85, 0),     # AVDD pin 41
    'C30': (46.6, 22.4, 0),      # LPF0 pin 40
    'R19': (46.6, 23.95, 180),   # AIN0 pin 39 (0R link)
    'TP5': (43.3, 28.6, 0),      # AIN0
    'U9': (46.5, 29.2, 0),       # DNP pH buffer
    'C29': (46.5, 32.2, 0),      # DNP
    'R11': (46.6, 25.5, 0),    # 1k in series with the pH electrode
    'TP6': (50.8, 33.5, 0),      # AGND
    # electrode connector (pin 1 at the bottom) and RE-CE jumper
    'J2': (52.8, 28.14, 180),
    'JP1': (52.8, 11.8, 180),
    'TP1': (49.9, 28.14, 0),      # WE_LAC
    'TP2': (49.9, 25.6, 0),     # WE_IL6
    'TP3': (47.4, 14.5, 0),     # RE
    'TP4': (49.9, 17.98, 0),     # CE

    # ---- programming header, I2C pull-ups, optical and temperature sensors ----
    'J4': (17.8, 2.6, 90),
    'R5': (16.6, 7.4, 180),      # SDA
    'R14': (16.6, 8.9, 180),     # OPTICAL_INT
    'R4': (16.6, 10.4, 180),     # SCL
    'U5': (22.5, 9.5, 0),
    'C9': (25.9, 9.5, 0),        # +1V8 at U5
    'C23': (26.0, 11.1, 0),      # VLED bulk
    'C8': (26.0, 12.7, 180),     # VLED 100n
    'U6': (29.9, 8.4, 0),        # 1.8 V regulator
    'C12': (28.3, 5.7, 0),
    'C13': (31.4, 5.7, 0),
    'U7': (22.5, 15.0, 0),       # TMP117
    'C18': (25.8, 15.0, 0),

    # ---- module decoupling, battery sense ----
    'C7': (8.9, 18.2, 90),
    'C6': (10.5, 18.2, 270),
    'C31': (12.1, 18.2, 270),
    'R13': (3.0, 18.4, 270),
    'C11': (4.6, 18.4, 270),
    'R12': (6.2, 18.4, 90),

    # ---- USB, charger, regulator, battery ----
    'J5': (8.6, H - 3.2, 0),
    'R6': (5.6, 27.9, 90),
    'R7': (11.9, 27.9, 270),
    'U8': (9.0, 26.9, 90),
    'F1': (15.2, 28.6, 90),
    'U2': (20.0, 27.0, 180),
    'C16': (17.2, 24.4, 180),
    'R3': (17.9, 29.6, 180),
    'C17': (22.9, 24.5, 0),
    'D1': (23.4, 29.6, 0),
    'R15': (26.6, 29.6, 180),
    'R16': (20.9, 31.2, 180),
    'R17': (17.9, 31.4, 180),
    'U1': (27.0, 25.0, 0),
    'C14': (25.9, 21.8, 90),
    'C15': (28.2, 21.8, 90),
    'J3': (24.0, 35.4, 90),
}

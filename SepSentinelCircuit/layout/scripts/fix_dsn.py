"""Move the power nets into the Power class of a KiCad-exported DSN file."""
import re, sys
POWER = ['+3V3', '+1V8', '+5V', '+BATT', 'VBUS', 'AVDD', 'GND', 'AGND']
p = sys.argv[1]
s = open(p).read()
m = re.search(r'\(class kicad_default ""(.*?)\n      \(circuit', s, flags=re.S)
names = m.group(1).split()
rest = [n for n in names if n.strip('"') not in POWER]
s = s[:m.start(1)] + ' ' + ' '.join(rest) + s[m.end(1):]
s = s.replace('(class Power\n', '(class Power ' + ' '.join(POWER) + '\n')
open(p, 'w').write(s)
print('power class nets set:', len(names) - len(rest))


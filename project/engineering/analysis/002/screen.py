"""Task 002 concept screen. Run with Python 3, no dependencies. Sources in study.md."""
from dataclasses import dataclass
from math import atan, cos, degrees, exp, log, radians
from pathlib import Path

LB = 0.45359237       # kg/lb
NM = 1.852            # km/NM
DENSITY = 800         # kg/m³, Diamond DA50 published usable weight / volume
PAYLOAD = 2 * (90 + 23)   # kg, study loading case
ALT = 100 * NM        # km, alternate test
HOLD = 0.75           # h of cruise-equivalent endurance
CLIMB = 0.03          # takeoff mass fraction for off-cruise phases
WIND = 50 * NM        # km/h constant headwind stress case on primary leg
DIST = (5117, 7000, 8000)  # km


@dataclass
class Case:
    name: str
    mtow: float       # kg, analog maximum
    dry: float        # kg, crew-free equipped mass proxy
    capacity: float   # kg, represented tank cap
    speed: float      # km/h TAS
    flow: float       # kg/h total cruise fuel flow
    matched_mass: float   # kg, actual or assumed mass of the reference cruise point

    @property
    def k(self):
        return self.speed * self.matched_mass / self.flow  # km


jet_m = 13950 * LB
jet_fuel = 4850 * LB
tp_m = 3454
tp_fuel = 1955 * LB
cases = [
    Case("Twin jet", jet_m, 4000, jet_fuel, 475*NM, 1188*LB, jet_m-jet_fuel/2),
    Case("Single jet", 6000*LB, 3450*LB, 2001*LB, 305*NM,
         64*(2001/296)*LB, 6000*LB),
    Case("Turboprop", tp_m, 2180, tp_fuel, 252*NM, 241*LB, (5006 + 4*200 + 1955/2)*LB),
    Case("Diesel", 1999, 1450, 148, 149*NM, 38.9*DENSITY/1000, 1999),
]


def air_range(k, speed, fraction):
    """Primary still-air range after modeled phases, alternate and hold, km."""
    return k * log((1-CLIMB)/(1-fraction)) - ALT - speed*HOLD


def required_fraction(k, speed, ground, wind=0):
    primary_air = ground / (1-wind/speed)
    return 1 - (1-CLIMB)*exp(-(primary_air + ALT + speed*HOLD)/k)


def report_cases():
    for c in cases:
        loaded = min(c.capacity, c.mtow-c.dry-PAYLOAD)
        gross = c.dry + PAYLOAD + loaded
        r = air_range(c.k, c.speed, loaded/gross)
        # Second model tests fixed fuel flow throughout cruise and reserves.
        fixed = (loaded-CLIMB*gross)/c.flow*c.speed - ALT - c.speed*HOLD
        print(c.name, 'TOW,dry,loaded,tank m3,speed,flow,K,R,Rheadwind,Rfixed',
              tuple(round(n, 2) for n in
                    (gross,c.dry,loaded,loaded/DENSITY,c.speed,c.flow,c.k,r,
                     r*(1-WIND/c.speed),fixed)))
        print('required fuel/fuel volume/maximum dry kg at analog MTOW for each distance',
              [tuple(round(x,2) for x in
                     (f*c.mtow,f*c.mtow/DENSITY,c.mtow*(1-f)-PAYLOAD))
               for f in (required_fraction(c.k,c.speed,d) for d in DIST)])


def jet_trade():
    c = cases[0]
    low, high = (c.speed*w/c.flow for w in (jet_m-jet_fuel,jet_m))
    print('jet K sensitivity', low, c.k, high)
    for f in (.35,.45,.50,.55):
        print('jet fuel fraction',f,'fuel mass, volume, dry mass, ranges low/central/high, wind central',
              [round(x,2) for x in (8500*f,8500*f/DENSITY,8500*(1-f)-PAYLOAD,
                  *(air_range(k,c.speed,f) for k in (low,c.k,high)),
                  air_range(c.k,c.speed,f)*(1-WIND/c.speed))])
    for d in DIST:
        for wind in (0,WIND):
            f=required_fraction(c.k,c.speed,d,wind)
            print('distance,wind,fuel frac/kg/m3,dry kg, K needed at 45%',d,wind,
                  [round(x,3) for x in (f,f*8500,f*8500/DENSITY,(1-f)*8500-PAYLOAD,
                   (d/(1-wind/c.speed)+ALT+c.speed*HOLD)/log((1-CLIMB)/(1-.45)))])
    print('added dry kg for sensitivity, range', [(dm,air_range(c.k,c.speed,.45-dm/8500))
                                                   for dm in (-200,0,200)])


def geometry():
    p = Path(__file__).resolve().parents[2] / 'data/gb2a'
    xy=[tuple(map(float,l.split())) for l in (p/'naca/naca2412.dat').read_text().splitlines()[1:] if l.strip()]
    a=abs(sum(x*v-u*y for (x,y),(u,v) in zip(xy,xy[1:]+xy[:1])))/2
    wing=(p/'gb2a.avl').read_text().split('SURFACE')[1]
    sections=[tuple(map(float,s.strip().splitlines()[0].split())) for s in wing.split('SECTION')[1:]]
    area=volume=0
    for (x,y,z,c,i),(xx,yy,zz,cc,ii) in zip(sections,sections[1:]):
        area+=(yy-y)*(c+cc)
        volume+=2*a*(yy-y)*(c*c+c*cc+cc*cc)/3
    x,y,z,c,i=sections[0]
    xx,yy,zz,cc,ii=sections[1]
    sweep=degrees(atan((xx-x+(cc-c)/4)/(yy-y)))
    # NASA TP-2969 Table XVII, vertical ordinates normalized by chord.
    import csv
    with Path(__file__).with_name('sc20612.csv').open() as dat:
        sc = [(float(row['x_over_c']), float(row['upper_y_over_c']) - float(row['lower_y_over_c']))
              for row in csv.DictReader(dat)]
    sc_area = sum((x1-x0)*(t0+t1)/2 for (x0,t0),(x1,t1) in zip(sc,sc[1:]))
    print('SC(2)-0612 section area, reference wing outer volume m3, delta m3',
          sc_area,volume*sc_area/a,volume*(sc_area/a-1))
    root_chord = sections[0][3]
    for station in (0.30,0.60):
        yz = [z0+(z1-z0)*(station-x0)/(x1-x0) for (x0,z0),(x1,z1) in zip(xy,xy[1:])
              if min(x0,x1)<station<max(x0,x1)]
        print('x/c, NACA and SC root depths m', station,
              root_chord*(max(yz)-min(yz)), root_chord*dict(sc)[station])
    # Equal axial stiffness EA/L for two normalized 1 m axial tension members.
    # Typical room-temperature longitudinal tensile moduli and densities.
    length_m = 1.0
    alu_area_m2 = 100e-6
    composite_area_m2 = alu_area_m2 * 73.1/141.0
    print('axial stiffness N/m, Al and CFRP areas mm2 and masses kg',
          73.1e9*alu_area_m2/length_m, alu_area_m2*1e6, composite_area_m2*1e6,
          2780*length_m*alu_area_m2, 1580*length_m*composite_area_m2)
    print('foil area, exposed area, volume, quarter-chord sweep, wing-normal Mach at .80/.83',
          a,area,volume,sweep,[m*cos(radians(sweep)) for m in (.80,.83)])


if __name__ == '__main__':
    report_cases()
    jet_trade()
    geometry()

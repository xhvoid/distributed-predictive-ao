"""Audit the saved DR3 field summaries and independently queried pole sightline.

ESA DR3 TAP sync; request csv, ADQL:
SELECT source_id,ra,dec,phot_g_mean_mag,bp_rp FROM gaiadr3.gaia_source
WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',192.859480,27.128250,0.25))
AND phot_g_mean_mag<13
"""
from pathlib import Path
from math import radians, sin, cos, acos, degrees
from itertools import combinations
from statistics import median
import csv
import json

here = Path(__file__).resolve().parent
fields = json.loads((here.parent/'v5/star_counts.json').read_text())['fields']
high = [s for s in fields if abs(s['b'])>=45]
out = {'fields':len(fields),'high_latitude_fields':len(high),'from_field_records':{},
       'pole_adql':__doc__.split('ADQL:\n')[1].strip()}
for m in ('G<12','G<13'):
    stats = {}
    for band in ("1-3'", "8-30'"):
        v = [s['pairs_within_15arcmin'][m][band] for s in high]
        stats[band] = {'min':min(v), 'max':max(v), 'median':median(v), 'empty':v.count(0)}
    out['from_field_records'][m] = stats

def angular(a, b):
    ra,dec=map(radians,a)
    rb,db=map(radians,b)
    c=cos(dec)*cos(db)*cos(ra-rb)+sin(dec)*sin(db)
    return degrees(acos(max(-1,min(1,c))))*60

def pole_rows():
    with (here/'gaia-pole.csv').open() as inp:
        for row in csv.DictReader(inp):
            g=float(row['phot_g_mean_mag'])
            c=float(row['bp_rp']) if row['bp_rp'] else None
            v=None if c is None or not -.5<c<5 else g-(-.02704+.01424*c-.2156*c*c+.01426*c**3)
            yield g,v,(float(row['ra']),float(row['dec']))

rows=list(pole_rows())
out['pole']={}
for label,pts in [('G<13',[r[2] for r in rows]),('G<12',[r[2] for r in rows if r[0]<12]),
                  ('estimated V<=12.6',[r[2] for r in rows if r[1] is not None and r[1]<=12.6])]:
    sep=[angular(a,b) for a,b in combinations(pts,2)]
    t={'N':len(pts),'within_5':sum(angular((192.85948,27.12825),p)<=5 for p in pts),
       'pairs_1_to_3':sum(1<=x<3 for x in sep),'pairs_1_to_1.719':sum(1<=x<1.719 for x in sep),
       'pairs_8_to_30':sum(8<=x<30 for x in sep)}
    out['pole'][label]=t
    if label.startswith('G'):
        f=fields[0]
        assert (t['N'],t['pairs_1_to_3'],t['pairs_8_to_30']) == (
            f['counts']["<15'"][label],f['pairs_within_15arcmin'][label]["1-3'"],
            f['pairs_within_15arcmin'][label]["8-30'"])
out['pole_colour_transformation']='ESA Gaia DR3 documentation 5.5.1. Magnitude proxy only, all sources in this cone have BP-RP inside the fitted domain.'
out['colours']=[float(r['bp_rp']) for r in csv.DictReader((here/'gaia-pole.csv').read_text().splitlines()) if r['bp_rp']]
(here/'field_inventory.json').write_text(json.dumps(out,indent=2)+'\n')

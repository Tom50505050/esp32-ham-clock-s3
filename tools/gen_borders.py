import json, math
from PIL import Image, ImageDraw

LON0, LON1 = -23.5, 62.5
Y0 = 0.278936017   # TROPO_MAP_Y0 lat 62.0
Y1 = 0.386436017   # TROPO_MAP_Y1 lat 37.8
W, H = 480, 216

def merc_n(lat):
    lat = max(-89.9, min(89.9, lat))
    phi = math.radians(lat)
    return (math.pi - math.log(math.tan(math.pi/4 + phi/2))) / (2*math.pi)

def proj(lon, lat):
    x = (lon - LON0) / (LON1 - LON0) * W
    y = (merc_n(lat) - Y0) / (Y1 - Y0) * H
    return (x, y)

data = json.load(open('ne_countries.geojson'))
img = Image.new('1', (W, H), 0)
d = ImageDraw.Draw(img)

def _f(v):
    try: return float(v)
    except (TypeError, ValueError): return None
def trace(coords):
    # coords is list of rings (Polygon) or None
    if coords is None: return
    for ring in coords:
        
        pts = []
        for lon, lat in ring:
            lon_f, lat_f = _f(lon), _f(lat)
            if lon_f is None or lat_f is None: pts=[]; break
            pts.append(proj(float(lon), float(lat)))
        # clip: if all outside X range substantially, skip
        xs = [p[0] for p in pts]
        if max(xs) < 0 or min(xs) > W: continue
        d.line(pts, fill=1, width=1, joint='curve')

count = 0
for feat in data['features']:
    geom = feat['geometry']
    if geom is None: continue
    gtype = geom['type']
    if gtype == 'Polygon':
        trace(geom['coordinates'])
        count += 1
    elif gtype == 'MultiPolygon':
        for poly in geom['coordinates']:
            trace(poly)
        count += 1

# Also draw small enclosing frame? no.
img.save('borders_mask_preview.png')
# bitpack MSB-first per row
bits = bytearray()
for y in range(H):
    acc = 0; nbits = 0
    for x in range(W):
        acc = (acc << 1) | img.getpixel((x,y))
        nbits += 1
        if nbits == 8:
            bits.append(acc); acc = 0; nbits = 0
    if nbits:
        bits.append(acc << (8-nbits))

total = len(bits)
print("pixels:", W*H, "bytes:", total, "weights:", sum(img.getdata()))

# C header
def c_array():
    out = []
    out.append(f'// Country borders mask {W}x{H} (1 bit/px, MSB first), generated from Natural Earth 10m.')
    out.append(f'// Geographic bounds: lon {LON0}..{LON1}, lat (merc) {Y0}..{Y1} - same as tropo VHF map.')
    out.append(f'static const uint8_t PROP_COUNTRY_RLE[{total}] PROGMEM = {{')
    for i in range(0, total, 16):
        row = ', '.join('0x%02X' % b for b in bits[i:i+16])
        out.append('  ' + row + ',')
    out.append('};')
    return '\n'.join(out)

open('country_borders.h','w').write(c_array())
print("wrote country_borders.h", total, "bytes")

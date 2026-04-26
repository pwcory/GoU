import json

with open('osm_dump.json', 'r') as f:
    osm_data = json.load(f)

filtered = []
for item in osm_data:
    name = item['name']
    if name.startswith('Lot ') or name.startswith('USF '):
        if len(name) < 8 and name.startswith('Lot '): continue 
    if name.isdigit(): continue
    if len(name) <= 2: continue
    # Escape quotes
    name = name.replace('"', '\\"')
    filtered.append(item)

with open('new_locations.py', 'w', encoding='utf-8') as f:
    f.write('LOCATIONS = [\n')
    for loc in filtered:
        f.write('    {\n')
        name_clean = loc['name'].replace('"', '\\"')
        f.write(f'        "name": "{name_clean}",\n')
        f.write(f'        "lat": {loc["lat"]},\n')
        f.write(f'        "lon": {loc["lon"]},\n')
        f.write(f'        "category": "{loc["category"]}",\n')
        f.write('        "aliases": [],\n')
        f.write('    },\n')
    f.write(']\n')

import sys
from location_data import LOCATIONS as old_locations
from new_locations import LOCATIONS as new_locations

existing_names = set(loc['name'].lower() for loc in old_locations)
for loc in old_locations:
    for alias in loc.get('aliases', []):
        existing_names.add(alias.lower())

added = 0
for loc in new_locations:
    if loc['name'].lower() not in existing_names:
        old_locations.append(loc)
        added += 1

with open('location_data.py', 'w', encoding='utf-8') as f:
    f.write('"""\nUSF Campus & Nearby Locations Database\n"""\n\n')
    f.write('ACADEMIC = "Academic"\n')
    f.write('HOUSING = "Housing"\n')
    f.write('DINING = "Dining"\n')
    f.write('RECREATION = "Recreation"\n')
    f.write('HEALTH = "Health"\n')
    f.write('OFF_CAMPUS = "Off-Campus"\n\n')
    f.write('LOCATIONS = [\n')
    for loc in old_locations:
        f.write('    {\n')
        name_clean = loc['name'].replace('"', '\\"')
        f.write(f'        "name": "{name_clean}",\n')
        f.write(f'        "lat": {loc["lat"]},\n')
        f.write(f'        "lon": {loc["lon"]},\n')
        f.write(f'        "category": "{loc["category"]}",\n')
        aliases_str = ", ".join(f'"{a}"' for a in loc.get('aliases', []))
        f.write(f'        "aliases": [{aliases_str}],\n')
        f.write('    },\n')
    f.write(']\n\n')
    f.write('CATEGORIES = [ACADEMIC, HOUSING, DINING, RECREATION, HEALTH, OFF_CAMPUS]\n')

print(f'Added {added} new locations.')

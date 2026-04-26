"""Quick test script to verify API connections."""
import requests
import passiogo

# Test GTFS-RT
print("Testing GTFS-RT endpoint...")
try:
    r = requests.get(
        "https://passio3.com/usf/passioTransit/gtfs/realtime/tripUpdates.json",
        timeout=10,
    )
    data = r.json()
    entities = data.get("entity", [])
    print(f"  Status: {r.status_code}")
    print(f"  Entities: {len(entities)}")
    if entities:
        first = entities[0]
        trip = first.get("trip_update", {}).get("trip", {})
        print(f"  Sample route_id: {trip.get('route_id', 'N/A')}")
except Exception as e:
    print(f"  ERROR: {e}")

print()

# Test PassioGo
print("Testing PassioGo (System 2343)...")
try:
    s = passiogo.getSystemFromID(2343)
    if s:
        print(f"  System: {s.name}")
        routes = s.getRoutes()
        print(f"  Routes: {len(routes)}")
        for r in routes[:5]:
            name = getattr(r, "name", "?")
            rid = getattr(r, "myid", getattr(r, "id", "?"))
            color = getattr(r, "groupColor", "?")
            print(f"    - {name} (id={rid}, color={color})")

        stops = s.getStops()
        print(f"  Stops: {len(stops)}")
        for st in stops[:3]:
            print(f"    - {getattr(st, 'name', '?')} ({getattr(st, 'latitude', 0)}, {getattr(st, 'longitude', 0)})")

        vehicles = s.getVehicles()
        print(f"  Live vehicles: {len(vehicles)}")
        for v in vehicles[:3]:
            print(f"    - {getattr(v, 'name', '?')} route={getattr(v, 'routeName', '?')} ({getattr(v, 'latitude', 0)}, {getattr(v, 'longitude', 0)})")
    else:
        print("  FAILED: System not found")
except Exception as e:
    print(f"  ERROR: {e}")

print()
print("Done!")

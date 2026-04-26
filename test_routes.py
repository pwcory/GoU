"""Debug: check which route IDs match between routes and vehicles."""
from api_service import service

service.initialize()

routes = service.get_routes()
vehicles = service.get_vehicles()

print(f"Routes ({len(routes)}):")
for r in routes:
    rid = r.get("id")
    rid2 = r.get("route_id")
    name = r.get("name")
    status = service.is_route_running(r)
    print(f"  {name}: id={rid}, route_id={rid2}, status={status}")

print(f"\nVehicles ({len(vehicles)}):")
for v in vehicles:
    print(f"  {v.get('name')}: route_id={v.get('route_id')}, route_name={v.get('route_name')}")

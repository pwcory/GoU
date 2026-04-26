"""
Search engine for USF Bull Runner Tracker.
Fuzzy location matching + geospatial nearest-stop finding.
"""

import math
from difflib import SequenceMatcher
from location_data import LOCATIONS


def _normalize(text: str) -> str:
    """Lowercase and strip for comparison."""
    return text.strip().lower()


def _match_score(query: str, target: str) -> float:
    """Return similarity ratio [0, 1] between query and target."""
    return SequenceMatcher(None, _normalize(query), _normalize(target)).ratio()


def search_locations(query: str, category: str = None, max_results: int = 10):
    """
    Fuzzy-match query against location names and aliases.
    Optionally filter by category.
    Returns list of (location_dict, score) sorted by score descending.
    """
    if not query or not query.strip():
        # No query — return all (optionally filtered by category)
        filtered = LOCATIONS
        if category and category != "All":
            filtered = [loc for loc in filtered if loc["category"] == category]
        return [(loc, 1.0) for loc in filtered[:max_results]]

    q = _normalize(query)
    results = []

    for loc in LOCATIONS:
        if category and category != "All" and loc["category"] != category:
            continue

        # Score against main name
        best_score = _match_score(q, loc["name"])

        # Exact substring bonus
        if q in _normalize(loc["name"]):
            best_score = max(best_score, 0.85 + len(q) / len(loc["name"]) * 0.15)

        # Score against aliases — take best
        for alias in loc.get("aliases", []):
            alias_score = _match_score(q, alias)
            if q in _normalize(alias):
                alias_score = max(alias_score, 0.85 + len(q) / len(alias) * 0.15)
            best_score = max(best_score, alias_score)

        # Starts-with bonus
        if _normalize(loc["name"]).startswith(q):
            best_score = max(best_score, 0.95)
        for alias in loc.get("aliases", []):
            if _normalize(alias).startswith(q):
                best_score = max(best_score, 0.95)

        if best_score > 0.3:
            results.append((loc, best_score))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:max_results]


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two points in miles."""
    R = 3958.8  # Earth radius in miles
    lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (math.sin(dlat / 2) ** 2 +
         math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def find_nearest_stops(lat: float, lon: float, stops: list,
                       max_distance_miles: float = 0.5, max_results: int = 10):
    """
    Given a location's coordinates, return the closest Bull Runner stops.
    Each stop should have 'latitude', 'longitude', 'name', 'id' keys.
    Returns list of (stop_dict, distance_miles) sorted by distance ascending.
    """
    results = []
    for stop in stops:
        try:
            stop_lat = float(stop.get("latitude", 0))
            stop_lon = float(stop.get("longitude", 0))
        except (TypeError, ValueError):
            continue

        dist = haversine_miles(lat, lon, stop_lat, stop_lon)
        if dist <= max_distance_miles:
            results.append((stop, dist))

    results.sort(key=lambda x: x[1])
    return results[:max_results]


def estimate_walk_time(distance_miles: float) -> int:
    """Estimate walking time in minutes at ~3 mph pace."""
    return max(1, round(distance_miles / 3.0 * 60))

def get_valhalla_eta(from_lat: float, from_lon: float, to_lat: float, to_lon: float, costing: str = "pedestrian") -> int:
    """
    Query Valhalla for estimated travel time in minutes.
    Returns estimated minutes, or a fallback calculation if it fails.
    """
    # The public Valhalla server supports 'auto' and 'pedestrian', not 'bus'
    api_costing = "auto" if costing in ("bus", "auto") else costing
    try:
        import requests
        url = "https://valhalla1.openstreetmap.de/route"
        data = {
            "locations": [
                {"lat": from_lat, "lon": from_lon},
                {"lat": to_lat, "lon": to_lon}
            ],
            "costing": api_costing,
        }
        resp = requests.post(url, json=data, timeout=2)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("trip") and data["trip"].get("summary"):
                time_sec = data["trip"]["summary"].get("time", 0)
                if time_sec > 0:
                    return max(1, round(time_sec / 60.0))
    except Exception as e:
        print(f"[Valhalla ETA] Error: {e}")
        
    # Fallback to straight line
    distance = haversine_miles(from_lat, from_lon, to_lat, to_lon)
    if costing == "pedestrian":
        return estimate_walk_time(distance)
    else: # bus/auto (assume bus averages 12 mph)
        return max(1, round((distance / 12.0) * 60))


def get_cardinal_direction(from_lat: float, from_lon: float,
                           to_lat: float, to_lon: float) -> str:
    """Get a simple cardinal direction from one point to another."""
    dlat = to_lat - from_lat
    dlon = to_lon - from_lon

    if abs(dlat) < 0.0001 and abs(dlon) < 0.0001:
        return "You are at the destination"

    angle = math.degrees(math.atan2(dlon, dlat))
    if angle < 0:
        angle += 360

    directions = [
        (0, "north"), (45, "northeast"), (90, "east"), (135, "southeast"),
        (180, "south"), (225, "southwest"), (270, "west"), (315, "northwest"),
        (360, "north"),
    ]

import requests

def decode_polyline(polyline_str):
    index, lat, lng = 0, 0, 0
    coordinates = []
    
    while index < len(polyline_str):
        shift, result = 0, 0
        while True:
            byte = ord(polyline_str[index]) - 63
            index += 1
            result |= (byte & 0x1f) << shift
            shift += 5
            if not byte >= 0x20:
                break
        dlat = ~(result >> 1) if (result & 1) else (result >> 1)
        lat += dlat
        
        shift, result = 0, 0
        while True:
            byte = ord(polyline_str[index]) - 63
            index += 1
            result |= (byte & 0x1f) << shift
            shift += 5
            if not byte >= 0x20:
                break
        dlng = ~(result >> 1) if (result & 1) else (result >> 1)
        lng += dlng
        
        coordinates.append([lat / 1e6, lng / 1e6])
            
    return coordinates

def get_walking_route(from_lat: float, from_lon: float,
                      to_lat: float, to_lon: float,
                      stop_name: str) -> dict:
    """
    Query Valhalla for pedestrian-optimized walking directions.
    Valhalla's pedestrian model avoids roads and prefers walkways/sidewalks.
    Returns:
        {
            "steps": list of instruction strings,
            "path": list of [lat, lon] floats
        }
    """
    try:
        url = "https://valhalla1.openstreetmap.de/route"
        data = {
            "locations": [
                {"lat": from_lat, "lon": from_lon},
                {"lat": to_lat, "lon": to_lon}
            ],
            "costing": "pedestrian",
            "directions_options": {"units": "miles"}
        }
        resp = requests.post(url, json=data, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("trip") and data["trip"].get("legs"):
                leg = data["trip"]["legs"][0]
                
                # Extract path
                shape = leg.get("shape", "")
                path = decode_polyline(shape) if shape else []

                # Extract steps
                steps = []
                for step in leg.get("maneuvers", []):
                    instruction = step.get("instruction", "")
                    dist_mi = step.get("length", 0)
                    
                    if instruction:
                        # Clean up some overly robotic phrasing from Valhalla
                        instruction = instruction.replace("Your destination is on the", "Arrive at destination on the")
                        if "Arrive at" in instruction and stop_name:
                            instruction = f"Arrive at {stop_name}"
                            
                        # Add distance if significant
                        if dist_mi > 0.05 and "Arrive" not in instruction:
                            instruction += f" (continue {dist_mi:.2f} mi)"
                            
                        steps.append(instruction)
                
                if not steps:
                    steps = [f"Walk to {stop_name}"]
                    
                return {"steps": steps, "path": path}
    except Exception as e:
        print(f"[Valhalla] Error: {e}")

    # Fallback to simple directions
    distance = haversine_miles(from_lat, from_lon, to_lat, to_lon)
    direction = get_cardinal_direction(from_lat, from_lon, to_lat, to_lon)
    walk_time = estimate_walk_time(distance)

    return {
        "steps": [
            f"Head {direction} toward {stop_name}",
            f"Continue for {distance:.2f} mi (~{walk_time} min walk)",
            f"Arrive at {stop_name}",
        ],
        "path": [[from_lat, from_lon], [to_lat, to_lon]]
    }

"""
Bull Runner API Service
Fetches routes, stops, vehicles, and real-time predictions from
PassioGo (system 2343) and the Passio3 GTFS-RT endpoint.
"""

import time
import threading
import requests
from datetime import datetime

# ── Constants ───────────────────────────────────────────────────────
USF_SYSTEM_ID = 2343
GTFS_RT_TRIP_UPDATES_URL = (
    "https://passio3.com/usf/passioTransit/gtfs/realtime/tripUpdates.json"
)
CACHE_TTL_SECONDS = 30


class BullRunnerService:
    """Centralized data service for USF Bull Runner transit data."""

    def __init__(self):
        self._system = None
        self._routes_cache = None
        self._stops_cache = None
        self._vehicles_cache = None
        self._predictions_cache = None
        self._messages_cache = None
        self._routes_time = 0
        self._stops_time = 0
        self._vehicles_time = 0
        self._predictions_time = 0
        self._messages_time = 0
        self._route_map = {}  # route_id -> route dict
        self._lock = threading.Lock()
        self._initialized = False

    def initialize(self):
        """Initialize the PassioGo system connection. Call once at startup."""
        if self._initialized:
            return True
        try:
            import passiogo
            self._system = passiogo.getSystemFromID(USF_SYSTEM_ID)
            if self._system:
                self._initialized = True
                # Pre-cache routes and stops
                self.get_routes()
                self.get_stops()
                return True
            else:
                print(f"[API] Could not find system ID {USF_SYSTEM_ID}")
                return False
        except Exception as e:
            print(f"[API] Failed to initialize PassioGo: {e}")
            return False

    @property
    def is_initialized(self):
        return self._initialized

    # ── Routes ──────────────────────────────────────────────────────

    def get_routes(self) -> list:
        """Get all Bull Runner routes. Cached with TTL."""
        now = time.time()
        if self._routes_cache and (now - self._routes_time) < CACHE_TTL_SECONDS * 10:
            return self._routes_cache

        if not self._system:
            return []

        try:
            raw_routes = self._system.getRoutes()
            routes = []
            for r in raw_routes:
                route_dict = {
                    "id": getattr(r, "myid", getattr(r, "id", "")),
                    "route_id": getattr(r, "id", ""),
                    "name": getattr(r, "name", "Unknown"),
                    "short_name": getattr(r, "shortName", ""),
                    "color": getattr(r, "groupColor", "#006747"),
                    "service_time": getattr(r, "serviceTime", None),
                    "service_time_short": getattr(r, "serviceTimeShort", None),
                    "outdated": getattr(r, "outdated", "0"),
                }
                routes.append(route_dict)
                # Build route lookup map using multiple possible IDs
                self._route_map[str(route_dict["id"])] = route_dict
                self._route_map[str(route_dict["route_id"])] = route_dict

            self._routes_cache = routes
            self._routes_time = now
            return routes
        except Exception as e:
            print(f"[API] Error fetching routes: {e}")
            return self._routes_cache or []

    def get_route_for_id(self, route_id: str) -> dict:
        """Look up a route by its ID."""
        if not self._route_map:
            self.get_routes()
        return self._route_map.get(str(route_id), {
            "name": f"Route {route_id}",
            "color": "#006747",
            "short_name": "",
        })

    def get_route_path(self, route_id: str) -> list:
        """Returns a list of (lat, lon) tuples for the polyline of the route."""
        if not hasattr(self, "_route_paths"):
            self._route_paths = {}
            
        if str(route_id) in self._route_paths:
            return self._route_paths[str(route_id)]
            
        if not self._system:
            return []
            
        try:
            raw_routes = self._system.getRoutes()
            target = None
            for r in raw_routes:
                r_id = getattr(r, "myid", getattr(r, "id", ""))
                if str(r_id) == str(route_id) or str(getattr(r, "id", "")) == str(route_id):
                    target = r
                    break
            
            if target:
                stops = target.getStops()
                path = []
                for st in stops:
                    try:
                        lat = float(getattr(st, "latitude", 0))
                        lon = float(getattr(st, "longitude", 0))
                        if lat and lon:
                            path.append((lat, lon))
                    except (ValueError, TypeError):
                        pass
                self._route_paths[str(route_id)] = path
                return path
        except Exception as e:
            print(f"[API] Error fetching path for route {route_id}: {e}")
            
        return []

    def is_route_running(self, route: dict) -> str:
        """
        Determine if a route is currently running.
        Returns 'running', 'not_running', or 'ending_soon'.
        """
        svc = route.get("service_time_short", "")
        if svc and "no bus" in str(svc).lower():
            return "not_running"
        if svc and "not provided" in str(svc).lower():
            return "not_running"
        # Check if any vehicles are on this route
        vehicles = self.get_vehicles()
        route_id = str(route.get("id", ""))
        route_id2 = str(route.get("route_id", ""))
        for v in vehicles:
            v_rid = str(v.get("route_id", ""))
            if v_rid == route_id or v_rid == route_id2:
                return "running"
        return "not_running"

    # ── Stops ───────────────────────────────────────────────────────

    def get_stops(self) -> list:
        """Get all Bull Runner stops. Cached with TTL."""
        now = time.time()
        if self._stops_cache and (now - self._stops_time) < CACHE_TTL_SECONDS * 10:
            return self._stops_cache

        if not self._system:
            return []

        try:
            raw_stops = self._system.getStops()
            stops = []
            for s in raw_stops:
                stop_dict = {
                    "id": getattr(s, "id", ""),
                    "name": getattr(s, "name", "Unknown Stop"),
                    "latitude": getattr(s, "latitude", 0),
                    "longitude": getattr(s, "longitude", 0),
                    "routes": {},  # Will be populated from routesAndPositions
                }
                # Parse which routes serve this stop
                rap = getattr(s, "routesAndPositions", {})
                if isinstance(rap, dict):
                    stop_dict["routes"] = rap
                stops.append(stop_dict)

            self._stops_cache = stops
            self._stops_time = now
            return stops
        except Exception as e:
            print(f"[API] Error fetching stops: {e}")
            return self._stops_cache or []

    def get_stops_for_route(self, route_id: str) -> list:
        """Get all stops that serve a specific route."""
        all_stops = self.get_stops()
        route_stops = []
        for stop in all_stops:
            routes = stop.get("routes", {})
            if str(route_id) in routes:
                route_stops.append(stop)
        return route_stops

    # ── Vehicles ────────────────────────────────────────────────────

    def get_vehicles(self) -> list:
        """Get live vehicle positions from GTFS-RT vehiclePositions endpoint."""
        now = time.time()
        if self._vehicles_cache and (now - self._vehicles_time) < CACHE_TTL_SECONDS:
            return self._vehicles_cache

        try:
            resp = requests.get(
                "https://passio3.com/usf/passioTransit/gtfs/realtime/vehiclePositions.json",
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()

            vehicles = []
            for entity in data.get("entity", []):
                v = entity.get("vehicle", {})
                pos = v.get("position", {})
                veh = v.get("vehicle", {})
                trip = v.get("trip", {})

                lat = pos.get("latitude", 0)
                lon = pos.get("longitude", 0)
                if not lat or not lon:
                    continue

                route_id = str(trip.get("route_id", ""))
                route = self.get_route_for_id(route_id)

                vehicles.append({
                    "id": veh.get("id", ""),
                    "name": veh.get("label", ""),
                    "route_id": route_id,
                    "route_name": route.get("name", ""),
                    "latitude": lat,
                    "longitude": lon,
                    "speed": pos.get("speed"),
                    "bearing": pos.get("bearing"),
                    "color": route.get("color", "#006747"),
                    "stop_id": v.get("stop_id", ""),
                })

            self._vehicles_cache = vehicles
            self._vehicles_time = now
            return vehicles
        except Exception as e:
            print(f"[API] Error fetching vehicles: {e}")
            return self._vehicles_cache or []

    # ── Predictions (GTFS-RT) ───────────────────────────────────────

    def get_predictions(self) -> dict:
        """
        Fetch GTFS-RT trip updates and parse into:
        { stop_id: [ { route_id, arrival_time, departure_time, vehicle_id, trip_id } ] }
        """
        now = time.time()
        if self._predictions_cache and (now - self._predictions_time) < CACHE_TTL_SECONDS:
            return self._predictions_cache

        try:
            resp = requests.get(GTFS_RT_TRIP_UPDATES_URL, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            predictions = {}
            for entity in data.get("entity", []):
                trip_update = entity.get("trip_update", {})
                trip = trip_update.get("trip", {})
                vehicle = trip_update.get("vehicle", {})

                route_id = trip.get("route_id", "")
                vehicle_id = vehicle.get("id", "")
                trip_id = trip.get("trip_id", "")

                for stu in trip_update.get("stop_time_update", []):
                    stop_id = stu.get("stop_id", "")
                    arrival = stu.get("arrival", {})
                    departure = stu.get("departure", {})

                    arrival_time = arrival.get("time")
                    arrival_dt = arrival.get("datetime", "")
                    departure_time = departure.get("time")

                    if stop_id:
                        if stop_id not in predictions:
                            predictions[stop_id] = []
                        predictions[stop_id].append({
                            "route_id": route_id,
                            "arrival_time": arrival_time,
                            "arrival_datetime": arrival_dt,
                            "departure_time": departure_time,
                            "vehicle_id": vehicle_id,
                            "trip_id": trip_id,
                        })

            # Sort each stop's predictions by arrival time
            for stop_id in predictions:
                predictions[stop_id].sort(
                    key=lambda p: p.get("arrival_time") or float("inf")
                )

            self._predictions_cache = predictions
            self._predictions_time = now
            return predictions
        except Exception as e:
            print(f"[API] Error fetching predictions: {e}")
            return self._predictions_cache or {}

    # ── Messages ────────────────────────────────────────────────────
    
    def get_messages(self) -> list:
        """Get all system alerts (messages). Cached with TTL."""
        now = time.time()
        # Cache messages for 60 seconds
        if self._messages_cache and (now - self._messages_time) < 60:
            return self._messages_cache

        if not self._system:
            return []

        try:
            raw_alerts = self._system.getSystemAlerts()
            messages = []
            if raw_alerts:
                for alert in raw_alerts:
                    messages.append({
                        "name": getattr(alert, "name", "System Alert"),
                        "html": getattr(alert, "html", ""),
                        "created": getattr(alert, "createdF", ""),
                    })
            self._messages_cache = messages
            self._messages_time = now
            return messages
        except Exception as e:
            print(f"[API] Error fetching messages: {e}")
            return self._messages_cache or []

    def get_stop_predictions(self, stop_id: str) -> list:
        """Get predictions for a specific stop."""
        preds = self.get_predictions()
        return preds.get(str(stop_id), [])

    def get_next_arrival(self, stop_id: str, route_id: str = None) -> dict:
        """
        Get the next arrival at a stop, optionally filtered by route.
        Returns dict with arrival info or None.
        """
        preds = self.get_stop_predictions(str(stop_id))
        now_ts = time.time()

        for p in preds:
            arr_time = p.get("arrival_time")
            if arr_time and arr_time > now_ts:
                if route_id and str(p.get("route_id")) != str(route_id):
                    continue
                minutes_away = (arr_time - now_ts) / 60
                return {
                    **p,
                    "minutes_away": round(minutes_away, 1),
                    "arrival_formatted": self._format_time(arr_time),
                }
        return None

    def _format_time(self, timestamp: int) -> str:
        """Format a unix timestamp to a human-readable time string."""
        try:
            dt = datetime.fromtimestamp(timestamp)
            return dt.strftime("%I:%M %p").lstrip("0")
        except Exception:
            return ""

    def clear_cache(self):
        """Force clear all caches."""
        self._routes_cache = None
        self._stops_cache = None
        self._vehicles_cache = None
        self._predictions_cache = None


# Singleton instance
service = BullRunnerService()

"""
View 3: Search Results
Shows walk-only option, running routes with ETA, and non-running routes.
"""

import time
import flet as ft
from theme import *
from api_service import service
from search_engine import (
    search_locations, find_nearest_stops,
    estimate_walk_time, haversine_miles, get_valhalla_eta
)


def build_results_view(page: ft.Page, query: str, on_navigate, geolocator=None):
    """Build the search results view for a given query."""

    results_column = ft.Column(spacing=10, expand=True)

    def _eta_color(minutes):
        if minutes < 5:
            return ACCENT_GREEN
        elif minutes < 10:
            return ACCENT_YELLOW
        return ACCENT_RED

    def _build_walk_card(location, dest_distance, walk_time):
        return ft.Container(
            padding=14,
            border_radius=14,
            bgcolor=BG_CARD,
            border=ft.border.all(1, ft.Colors.with_opacity(0.15, USF_GOLD)),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Icon(ft.Icons.DIRECTIONS_WALK, color=USF_GOLD, size=28),
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text("Just Walk", size=16,
                                            weight=ft.FontWeight.W_600, color=TEXT_PRIMARY),
                                    ft.Text(
                                        f"📍 {dest_distance:.2f} mi to {location['name']}",
                                        size=12, color=TEXT_SECONDARY,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Text(f"~{walk_time} min", size=18,
                            weight=ft.FontWeight.BOLD, color=USF_GOLD),
                ],
            ),
        )

    def _build_route_card(route, dest_stop, dest_distance, prediction,
                          board_stop=None, board_distance=None,
                          total_trip=0, board_walk_time=0, bus_ride_time=0, dest_walk_time=0):
        color = route.get("color", USF_GREEN)
        status = service.is_route_running(route)
        is_running = status == "running"

        # Top row: route name + status
        status_badge_color = ACCENT_GREEN if is_running else ACCENT_RED
        status_text = "Running" if is_running else "Not Running"
        status_icon = ft.Icons.CHECK_CIRCLE if is_running else ft.Icons.CANCEL

        card_bgcolor = BG_CARD if is_running else BG_CARD_MUTED
        text_color = TEXT_PRIMARY if is_running else TEXT_MUTED

        controls = [
            # Route name + status
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(width=5, height=50, bgcolor=color,
                                         border_radius=3),
                            ft.Column(
                                spacing=1,
                                controls=[
                                    ft.Text(
                                        route.get("name", "Unknown Route"),
                                        size=15, weight=ft.FontWeight.W_600,
                                        color=text_color,
                                    ),
                                    ft.Row(
                                        spacing=4,
                                        controls=[
                                            ft.Icon(status_icon,
                                                    color=status_badge_color, size=14),
                                            ft.Text(status_text, size=11,
                                                    color=status_badge_color),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        ]

        if is_running and prediction:
            mins = prediction.get("minutes_away", 0)
            arr_fmt = prediction.get("arrival_formatted", "")
            eta_col = _eta_color(mins)

            controls.extend([
                ft.Container(height=6),
                # ETA - front and center
                ft.Container(
                    alignment=ft.Alignment.CENTER,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=0,
                        controls=[
                            ft.Text(f"Arrives in {int(mins)} min",
                                    size=26, weight=ft.FontWeight.BOLD,
                                    color=eta_col),
                            ft.Text(arr_fmt, size=13, color=TEXT_SECONDARY),
                        ],
                    ),
                ),
                ft.Container(height=6),
            ])

            # Board at (nearest stop to the user)
            if board_stop:
                controls.extend([
                    ft.Row(
                        spacing=6,
                        controls=[
                            ft.Icon(ft.Icons.DIRECTIONS_WALK, color=ACCENT_BLUE, size=16),
                            ft.Text(
                                f"Board at: {board_stop.get('name', 'Unknown')}",
                                size=12, color=TEXT_PRIMARY,
                                weight=ft.FontWeight.W_500,
                            ),
                        ],
                    ),
                    ft.Text(
                        f"     {board_distance:.2f} mi  •  ~{board_walk_time} min walk from you",
                        size=11, color=TEXT_MUTED,
                    ),
                ])

            # Get off at (nearest stop to the destination)
            controls.extend([
                ft.Row(
                    spacing=6,
                    controls=[
                        ft.Icon(ft.Icons.PLACE, color=USF_GOLD, size=16),
                        ft.Text(
                            f"Get off at: {dest_stop.get('name', 'Unknown')}",
                            size=12, color=TEXT_PRIMARY,
                            weight=ft.FontWeight.W_500,
                        ),
                    ],
                ),
                ft.Text(
                    f"     {dest_distance:.2f} mi from {dest_stop.get('name', 'destination')}",
                    size=11, color=TEXT_MUTED,
                ),
                ft.Container(height=4),
                ft.Row(
                    spacing=6,
                    controls=[
                        ft.Icon(ft.Icons.SCHEDULE, color=TEXT_SECONDARY, size=16),
                        ft.Text(
                            f"Total Trip: ~{total_trip} min ({board_walk_time}m walk + {int(mins)}m wait + {bus_ride_time}m bus + {dest_walk_time}m walk)",
                            size=12, color=TEXT_SECONDARY,
                        ),
                    ],
                ),
            ])
        elif not is_running:
            svc_time = route.get("service_time_short") or route.get("service_time") or ""
            resume_text = svc_time if svc_time else "Check schedule for times"
            controls.extend([
                ft.Container(height=6),
                ft.Text(f"Resumes: {resume_text}", size=12, color=TEXT_MUTED,
                        italic=True),
                ft.Container(height=4),
            ])
            if board_stop:
                controls.append(
                    ft.Row(spacing=6, controls=[
                        ft.Icon(ft.Icons.DIRECTIONS_WALK, color=TEXT_MUTED, size=16),
                        ft.Text(f"Board at: {board_stop.get('name', '')}  •  {board_distance:.2f} mi",
                                size=12, color=TEXT_MUTED),
                    ])
                )
            controls.append(
                ft.Row(spacing=6, controls=[
                    ft.Icon(ft.Icons.PLACE, color=TEXT_MUTED, size=16),
                    ft.Text(f"Get off at: {dest_stop.get('name', '')}  •  {dest_distance:.2f} mi from dest",
                            size=12, color=TEXT_MUTED),
                ])
            )
        else:
            controls.extend([
                ft.Container(height=6),
                ft.Text("No arrival data available", size=12,
                        color=TEXT_MUTED, italic=True),
            ])
            if board_stop:
                controls.append(
                    ft.Row(spacing=6, controls=[
                        ft.Icon(ft.Icons.DIRECTIONS_WALK, color=TEXT_SECONDARY, size=16),
                        ft.Text(f"Board at: {board_stop.get('name', '')}  •  ~{board_walk_time} min walk",
                                size=12, color=TEXT_SECONDARY),
                    ])
                )
            controls.append(
                ft.Row(spacing=6, controls=[
                    ft.Icon(ft.Icons.PLACE, color=TEXT_SECONDARY, size=16),
                    ft.Text(f"Get off at: {dest_stop.get('name', '')}",
                            size=12, color=TEXT_SECONDARY),
                ])
            )

        # Navigate to trip using the BOARDING stop (where user walks to)
        route_id = route.get("id", route.get("route_id", ""))
        board_id = board_stop.get("id", "") if board_stop else dest_stop.get("id", "")

        return ft.Container(
            padding=14,
            border_radius=14,
            bgcolor=card_bgcolor,
            on_click=(lambda e, rid=route_id, sid=board_id:
                      on_navigate(f"/trip/{rid}/{sid}")) if is_running else None,
            content=ft.Column(spacing=2, controls=controls),
        )

    def load_results():
        """Load search results."""
        results_column.controls.clear()

        # Search locations
        matches = search_locations(query)
        if not matches:
            results_column.controls.append(
                ft.Container(
                    padding=40,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(ft.Icons.SEARCH_OFF, size=48, color=TEXT_MUTED),
                            ft.Text("No results found", size=16, color=TEXT_MUTED),
                            ft.Text(f'Try a different search for "{query}"',
                                    size=12, color=TEXT_MUTED),
                        ],
                    ),
                )
            )
            page.update()
            return

        location = matches[0][0]  # Best match

        # Destination header
        results_column.controls.append(
            ft.Container(
                padding=ft.padding.only(bottom=4),
                content=ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(f"Results for: {location['name']}", size=16,
                                weight=ft.FontWeight.W_600, color=TEXT_PRIMARY),
                        ft.Text(f"Category: {location['category']}", size=11,
                                color=TEXT_SECONDARY),
                    ],
                ),
            )
        )
        page.update()
        page.run_task(_load_results_async, location)
            
    async def _load_results_async(location):
        import asyncio
        user_lat, user_lon = USF_CENTER_LAT, USF_CENTER_LON

        if geolocator and not geolocator.get("tried"):
            try:
                import flet_geolocator as fg
                gl = fg.Geolocator()
                geolocator["gl"] = gl
                geolocator["fg"] = fg
            except Exception as ex:
                print(f"[Results] Failed to initialize Geolocator: {ex}")
            finally:
                geolocator["tried"] = True

        gl = geolocator.get("gl") if geolocator else None
        fg = geolocator.get("fg") if geolocator else None
        if gl and fg:
            try:
                status = await asyncio.wait_for(gl.request_permission(), timeout=2.0)
                if status != fg.GeolocatorPermissionStatus.DENIED:
                    pos = await asyncio.wait_for(gl.get_current_position(), timeout=3.0)
                    if pos:
                        user_lat, user_lon = pos.latitude, pos.longitude
            except Exception:
                pass  # Silently fallback to campus center

        # Show loading indicator
        loading_spinner = ft.Container(
            padding=30,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.ProgressRing(width=30, height=30, color=USF_GOLD),
                    ft.Text("Calculating fastest routes...", size=13, color=TEXT_SECONDARY),
                ],
            ),
        )
        results_column.controls.append(loading_spinner)
        page.update()

        # Run the heavy blocking computation in a background thread
        def _compute_trips():
            stops = service.get_stops()
            nearest_to_dest = find_nearest_stops(location["lat"], location["lon"], stops,
                                         max_distance_miles=1.0)
            nearest_to_user = find_nearest_stops(user_lat, user_lon, stops,
                                         max_distance_miles=1.0)

            all_trip_options = []

            if nearest_to_dest:
                dest_dist = haversine_miles(
                    user_lat, user_lon,
                    location["lat"], location["lon"]
                )
                walk_time = get_valhalla_eta(user_lat, user_lon, location["lat"], location["lon"], "pedestrian")
                all_trip_options.append(("walk", walk_time, dest_dist, None))

            user_stop_by_route = {}
            for stop, dist in nearest_to_user:
                for rid in stop.get("routes", {}):
                    if rid not in user_stop_by_route:
                        user_stop_by_route[rid] = (stop, dist)

            route_data_running = []
            route_data_stopped = []
            seen_routes = set()

            for dest_stop, dest_distance in nearest_to_dest:
                stop_routes = dest_stop.get("routes", {})
                for route_id_key in stop_routes:
                    if route_id_key in seen_routes:
                        continue
                    seen_routes.add(route_id_key)

                    route = service.get_route_for_id(route_id_key)
                    board_stop, board_distance = user_stop_by_route.get(route_id_key, (None, None))

                    pred_stop_id = board_stop["id"] if board_stop else dest_stop["id"]
                    prediction = service.get_next_arrival(pred_stop_id, route_id_key)
                    status = service.is_route_running(route)

                    if status == "running":
                        mins = int(prediction.get("minutes_away", 0)) if prediction else 0

                        board_lat = float(board_stop.get("latitude", user_lat)) if board_stop else user_lat
                        board_lon = float(board_stop.get("longitude", user_lon)) if board_stop else user_lon
                        dest_lat = float(dest_stop.get("latitude", location["lat"]))
                        dest_lon = float(dest_stop.get("longitude", location["lon"]))

                        board_walk_time = get_valhalla_eta(user_lat, user_lon, board_lat, board_lon, "pedestrian") if board_stop else 0
                        bus_ride_time = get_valhalla_eta(board_lat, board_lon, dest_lat, dest_lon, "auto") if board_stop else 0
                        dest_walk_time = get_valhalla_eta(dest_lat, dest_lon, location["lat"], location["lon"], "pedestrian")

                        total_trip = board_walk_time + mins + bus_ride_time + dest_walk_time
                        route_data_running.append((total_trip, route, dest_stop, dest_distance, prediction,
                                                    board_stop, board_distance, board_walk_time, bus_ride_time, dest_walk_time))
                    else:
                        route_data_stopped.append((route, dest_stop, dest_distance, prediction, board_stop, board_distance))

            return all_trip_options, route_data_running, route_data_stopped

        # Run blocking I/O in a thread so the UI stays responsive
        try:
            all_trip_options, route_data_running, route_data_stopped = await asyncio.get_event_loop().run_in_executor(
                None, _compute_trips
            )
        except Exception as e:
            print(f"[Results] Computation error: {e}")
            all_trip_options, route_data_running, route_data_stopped = [], [], []

        # Remove loading spinner
        if loading_spinner in results_column.controls:
            results_column.controls.remove(loading_spinner)

        # Build walk card
        for item in all_trip_options:
            if item[0] == "walk":
                _, walk_time, dest_dist, _ = item
                walk_card = _build_walk_card(location, dest_dist, walk_time)
                all_trip_options = [(walk_time, walk_card)]
                break
        else:
            all_trip_options = []

        # Build running route cards
        for (total_trip, route, dest_stop, dest_distance, prediction,
             board_stop, board_distance, board_walk_time, bus_ride_time, dest_walk_time) in route_data_running:
            card = _build_route_card(
                route, dest_stop, dest_distance, prediction,
                board_stop, board_distance,
                total_trip=total_trip,
                board_walk_time=board_walk_time,
                bus_ride_time=bus_ride_time,
                dest_walk_time=dest_walk_time
            )
            all_trip_options.append((total_trip, card))

        # Build stopped route cards
        stopped_cards = []
        for (route, dest_stop, dest_distance, prediction, board_stop, board_distance) in route_data_stopped:
            card = _build_route_card(route, dest_stop, dest_distance, prediction, board_stop, board_distance)
            stopped_cards.append(card)

        # Sort all options by total ETA fastest -> slowest
        all_trip_options.sort(key=lambda x: x[0])

        for _, card in all_trip_options:
            results_column.controls.append(card)
        for card in stopped_cards:
            results_column.controls.append(card)

        if not all_trip_options and not stopped_cards:
            results_column.controls.append(
                ft.Container(
                    padding=20,
                    content=ft.Text("No bus routes found near this location",
                                    size=13, color=TEXT_MUTED, italic=True),
                )
            )

        page.update()

    # Load on build
    load_results()

    def refresh_data():
        """No-op refresh — results are loaded once and don't need periodic rebuilding."""
        pass

    content = ft.SafeArea(
        expand=True,
        content=ft.Container(
            expand=True,
            padding=ft.padding.symmetric(horizontal=16, vertical=8),
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                controls=[results_column],
            ),
        ),
    )

    return content, refresh_data

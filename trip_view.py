"""
View 4: Trip Guidance
Phase 1: Walking directions to the stop
Phase 2: On-the-bus ride tracker
"""

import time
import flet as ft
import flet_map as ftm
from theme import *
from api_service import service
from search_engine import (
    haversine_miles, estimate_walk_time,
    get_walking_route, get_cardinal_direction,
)


def build_trip_view(page: ft.Page, route_id: str, stop_id: str, on_navigate, geolocator=None):
    """Build the trip guidance view."""

    phase = {"current": 1}  # 1 = walking, 2 = on bus
    user_pos = {"lat": USF_CENTER_LAT, "lon": USF_CENTER_LON}  # updated by GPS

    route = service.get_route_for_id(route_id)
    route_color = route.get("color", USF_GREEN)
    route_name = route.get("name", "Unknown Route")

    # Find the target stop
    all_stops = service.get_stops()
    target_stop = None
    for s in all_stops:
        if str(s.get("id")) == str(stop_id):
            target_stop = s
            break
    if not target_stop:
        target_stop = {"name": "Unknown Stop", "latitude": USF_CENTER_LAT,
                       "longitude": USF_CENTER_LON, "id": stop_id}

    stop_lat = float(target_stop.get("latitude", USF_CENTER_LAT))
    stop_lon = float(target_stop.get("longitude", USF_CENTER_LON))

    # ── GPS helper ──────────────────────────────────────────────────
    async def _fetch_user_position():
        """Get user GPS and update user_pos dict."""
        if geolocator and not geolocator.get("tried"):
            try:
                import flet_geolocator as fg
                gl = fg.Geolocator(
                    on_error=lambda e: print(f"[Trip] Geolocator error: {e.data}"),
                )
                geolocator["gl"] = gl
                geolocator["fg"] = fg
            except Exception as ex:
                print(f"[Trip] Failed to init Geolocator: {ex}")
            finally:
                geolocator["tried"] = True

        gl = geolocator.get("gl") if geolocator else None
        fg = geolocator.get("fg") if geolocator else None
        if gl and fg:
            try:
                status = await gl.get_permission_status()
                if status in (
                    fg.GeolocatorPermissionStatus.DENIED,
                    fg.GeolocatorPermissionStatus.DENIED_FOREVER,
                ):
                    status = await gl.request_permission()
                if status not in (
                    fg.GeolocatorPermissionStatus.DENIED,
                    fg.GeolocatorPermissionStatus.DENIED_FOREVER,
                ):
                    pos = await gl.get_current_position()
                    if pos:
                        user_pos["lat"] = pos.latitude
                        user_pos["lon"] = pos.longitude
            except Exception as ex:
                print(f"[Trip] GPS error: {ex}")

    # ── Phase 1: Walking ────────────────────────────────────────────
    user_circle = ftm.CircleLayer(circles=[])
    route_polyline_layer = ftm.PolylineLayer(polylines=[])
    walk_map = ftm.Map(
        height=220,
        initial_center=ftm.MapLatitudeLongitude(stop_lat, stop_lon),
        initial_zoom=16,
        interaction_configuration=ftm.InteractionConfiguration(
            flags=ftm.InteractionFlag.ALL,
        ),
        layers=[
            ftm.TileLayer(
                url_template="https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
            ),
            route_polyline_layer,
            ftm.MarkerLayer(
                markers=[
                    ftm.Marker(
                        coordinates=ftm.MapLatitudeLongitude(stop_lat, stop_lon),
                        content=ft.Icon(ft.Icons.PLACE, color=ACCENT_RED, size=30),
                    ),
                ],
            ),
            user_circle,
            ftm.SimpleAttribution(text="© OpenStreetMap",
                                  alignment=ft.Alignment.BOTTOM_RIGHT),
        ],
    )

    eta_text = ft.Text("Loading ETA...", size=22, weight=ft.FontWeight.BOLD,
                       color=ACCENT_GREEN)
    eta_subtext = ft.Text("", size=13, color=TEXT_SECONDARY)

    walk_dist_text = ft.Text("", size=13, color=TEXT_SECONDARY)
    direction_steps = ft.Column(spacing=6)

    def _rebuild_directions():
        """Rebuild walking directions from current user position."""
        ulat, ulon = user_pos["lat"], user_pos["lon"]
        
        route_data = get_walking_route(ulat, ulon, stop_lat, stop_lon, target_stop.get("name", "the stop"))
        directions = route_data["steps"]
        path_coords = route_data["path"]

        walk_dist = haversine_miles(ulat, ulon, stop_lat, stop_lon)
        walk_time = estimate_walk_time(walk_dist)
        walk_dist_text.value = f"{walk_dist:.2f} mi  •  ~{walk_time} min walk"

        direction_steps.controls.clear()
        for i, step in enumerate(directions):
            direction_steps.controls.append(
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Container(
                            width=24, height=24, border_radius=12,
                            bgcolor=USF_GREEN,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(str(i + 1), size=11, color="#FFFFFF",
                                            weight=ft.FontWeight.BOLD),
                        ),
                        ft.Text(step, size=13, color=TEXT_PRIMARY, expand=True),
                    ],
                )
            )

        # Update path polyline
        if path_coords:
            route_polyline_layer.polylines = [
                ftm.PolylineMarker(
                    border_stroke_width=3,
                    border_color=ACCENT_BLUE,
                    color=ACCENT_BLUE,
                    coordinates=[ftm.MapLatitudeLongitude(lat, lon) for lat, lon in path_coords],
                )
            ]

        # Update user dot on walking map
        user_circle.circles = [
            ftm.CircleMarker(
                coordinates=ftm.MapLatitudeLongitude(ulat, ulon),
                radius=8,
                color=ft.Colors.with_opacity(0.3, ACCENT_BLUE),
                border_color=ACCENT_BLUE,
                border_stroke_width=3,
            ),
        ]

    # Build initial directions from default position
    _rebuild_directions()

    def advance_to_phase2(e=None):
        phase["current"] = 2
        phase1_content.visible = False
        phase2_content.visible = True
        refresh_phase2()
        page.update()

    at_stop_btn = ft.ElevatedButton(
        content=ft.Text("I'm at the stop"),
        icon=ft.Icons.CHECK,
        bgcolor=USF_GREEN,
        color="#FFFFFF",
        width=280,
        on_click=advance_to_phase2,
    )

    phase1_content = ft.Column(
        spacing=10,
        visible=True,
        controls=[
            ft.Container(
                content=walk_map,
                border_radius=14,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            ),
            ft.Container(
                padding=ft.padding.symmetric(horizontal=4),
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Container(
                            padding=14, border_radius=12, bgcolor=BG_CARD,
                            content=ft.Column(
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                spacing=4,
                                controls=[eta_text, eta_subtext, walk_dist_text],
                            ),
                        ),
                        ft.Container(
                            padding=14, border_radius=12, bgcolor=BG_CARD,
                            content=ft.Column(
                                spacing=8,
                                controls=[
                                    ft.Text("Walking Directions", size=14,
                                            weight=ft.FontWeight.W_600,
                                            color=USF_GOLD),
                                    direction_steps,
                                ],
                            ),
                        ),
                        ft.Container(
                            alignment=ft.Alignment.CENTER,
                            padding=ft.padding.only(top=8),
                            content=at_stop_btn,
                        ),
                    ],
                ),
            ),
        ],
    )

    # ── Phase 2: On the Bus ─────────────────────────────────────────
    ride_header = ft.Text(route_name, size=18, weight=ft.FontWeight.BOLD,
                          color=TEXT_PRIMARY)
    ride_eta = ft.Text("Tracking...", size=24, weight=ft.FontWeight.BOLD,
                       color=ACCENT_GREEN)
    ride_stops_remaining = ft.Text("", size=14, color=TEXT_SECONDARY)
    stops_timeline = ft.Column(spacing=4)
    next_stop_alert = ft.Container(
        visible=False,
        padding=12, border_radius=12,
        bgcolor=ft.Colors.with_opacity(0.15, ACCENT_YELLOW),
        border=ft.border.all(2, ACCENT_YELLOW),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE, color=ACCENT_YELLOW, size=24),
                ft.Text("Your Stop Is Next!", size=18,
                        weight=ft.FontWeight.BOLD, color=ACCENT_YELLOW),
            ],
        ),
    )

    end_trip_btn = ft.ElevatedButton(
        content=ft.Text("End Trip"),
        icon=ft.Icons.CLOSE,
        bgcolor=ACCENT_RED,
        color="#FFFFFF",
        width=200,
        on_click=lambda e: on_navigate("/"),
    )

    phase2_content = ft.Column(
        spacing=10,
        visible=False,
        controls=[
            ft.Container(
                padding=14, border_radius=12, bgcolor=BG_CARD,
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Container(width=6, height=30,
                                             bgcolor=route_color, border_radius=3),
                                ride_header,
                            ],
                        ),
                        ride_eta,
                        ride_stops_remaining,
                    ],
                ),
            ),
            next_stop_alert,
            ft.Container(
                padding=14, border_radius=12, bgcolor=BG_CARD,
                content=ft.Column(
                    spacing=6,
                    controls=[
                        ft.Text("Stop Progress", size=14,
                                weight=ft.FontWeight.W_600, color=USF_GOLD),
                        stops_timeline,
                    ],
                ),
            ),
            ft.Container(
                alignment=ft.Alignment.CENTER,
                padding=ft.padding.only(top=8),
                content=end_trip_btn,
            ),
        ],
    )

    def refresh_phase2():
        """Update the ride tracker phase."""
        try:
            route_stops = service.get_stops_for_route(route_id)
            predictions = service.get_predictions()
            now_ts = time.time()

            stops_timeline.controls.clear()

            target_idx = -1
            closest_eta_mins = None

            for i, rs in enumerate(route_stops):
                sid = str(rs.get("id", ""))
                preds = predictions.get(sid, [])

                # Find next arrival at this stop for this route
                next_arr = None
                for p in preds:
                    if (str(p.get("route_id")) == str(route_id) and
                            p.get("arrival_time") and
                            p.get("arrival_time", 0) > now_ts):
                        next_arr = p
                        break

                is_target = str(sid) == str(stop_id)
                if is_target:
                    target_idx = i

                eta_str = ""
                if next_arr:
                    mins = (next_arr["arrival_time"] - now_ts) / 60
                    eta_str = f"~{int(mins)} min"
                    if is_target:
                        closest_eta_mins = mins

                icon = ft.Icons.RADIO_BUTTON_CHECKED if is_target else ft.Icons.CIRCLE
                icon_color = USF_GOLD if is_target else TEXT_MUTED
                text_color = USF_GOLD if is_target else TEXT_SECONDARY
                prefix = "🎯 " if is_target else ""

                stops_timeline.controls.append(
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Icon(icon, color=icon_color, size=14),
                            ft.Text(f"{prefix}{rs.get('name', 'Stop')}",
                                    size=12, color=text_color, expand=True),
                            ft.Text(eta_str, size=11, color=TEXT_MUTED),
                        ],
                    )
                )

            # Update ride ETA
            if closest_eta_mins is not None:
                ride_eta.value = f"~{int(closest_eta_mins)} min to your stop"
                if closest_eta_mins < 3:
                    ride_eta.color = ACCENT_GREEN
                    next_stop_alert.visible = True
                elif closest_eta_mins < 8:
                    ride_eta.color = ACCENT_YELLOW
                    next_stop_alert.visible = False
                else:
                    ride_eta.color = TEXT_PRIMARY
                    next_stop_alert.visible = False
            else:
                ride_eta.value = "Waiting for bus data..."
                ride_eta.color = TEXT_MUTED
                next_stop_alert.visible = False

            remaining = len(route_stops) - target_idx - 1 if target_idx >= 0 else 0
            ride_stops_remaining.value = f"{remaining} stops after yours on this route"

            page.update()
        except Exception as e:
            print(f"[Trip] Phase 2 refresh error: {e}")

    def refresh_data():
        """Refresh ETA data and update walking directions with GPS."""
        try:
            # Update bus ETA
            prediction = service.get_next_arrival(stop_id, route_id)
            if prediction:
                mins = prediction.get("minutes_away", 0)
                arr_fmt = prediction.get("arrival_formatted", "")
                if mins < 5:
                    color = ACCENT_GREEN
                elif mins < 10:
                    color = ACCENT_YELLOW
                else:
                    color = ACCENT_RED
                eta_text.value = f"Bus arrives in {int(mins)} min"
                eta_text.color = color
                eta_subtext.value = f"Arriving at {arr_fmt}" if arr_fmt else ""
            else:
                eta_text.value = "No ETA available"
                eta_text.color = TEXT_MUTED
                eta_subtext.value = "Bus may not be running on this route"

            if phase["current"] == 1:
                # Update walking directions from GPS
                _rebuild_directions()

            if phase["current"] == 2:
                refresh_phase2()

            page.update()
        except Exception as e:
            print(f"[Trip] Refresh error: {e}")

    # ── Auto-fetch GPS on open ──────────────────────────────────────
    async def _initial_locate():
        await _fetch_user_position()
        _rebuild_directions()
        page.update()

    page.run_task(_initial_locate)

    content = ft.SafeArea(
        expand=True,
        content=ft.Container(
            expand=True,
            padding=ft.padding.symmetric(horizontal=16, vertical=8),
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                controls=[phase1_content, phase2_content],
            ),
        ),
    )

    return content, refresh_data

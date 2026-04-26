"""
View 2: Full-Screen Interactive Map
Shows all bus positions, stops, and user location.
"""


import flet as ft
import flet_map as ftm
from theme import *
from api_service import service
from location_data import LOCATIONS


def build_map_view(page: ft.Page, on_navigate, filter_route=None, geolocator=None):
    """Build the full-screen map view."""

    bus_marker_layer = ftm.MarkerLayer(markers=[])
    stop_marker_layer = ftm.MarkerLayer(markers=[])
    user_marker_layer = ftm.CircleLayer(circles=[])

    place_markers = []
    category_styles = {
        "Housing": (ft.Colors.BLUE_400, ft.Icons.APARTMENT),
        "Dining": (ft.Colors.ORANGE_400, ft.Icons.RESTAURANT),
        "Recreation": (ft.Colors.GREEN_400, ft.Icons.FITNESS_CENTER),
        "Health": (ft.Colors.RED_400, ft.Icons.LOCAL_HOSPITAL),
    }
    
    def show_place_info(loc):
        bs = ft.BottomSheet(
            ft.Container(
                padding=20,
                bgcolor=BG_CARD,
                border_radius=ft.border_radius.only(top_left=16, top_right=16),
                content=ft.Column(
                    tight=True,
                    spacing=8,
                    controls=[
                        ft.Text(loc.get("name", "Unknown Place"), size=20, weight=ft.FontWeight.BOLD, color=USF_GOLD),
                        ft.Text(loc.get("category", ""), size=14, color=TEXT_SECONDARY),
                    ],
                )
            ),
            open=True,
        )
        page.overlay.append(bs)
        page.update()

    for loc in LOCATIONS:
        cat = loc.get("category")
        if cat in category_styles:
            color, icon_name = category_styles[cat]
            loc_data = dict(loc)
            place_markers.append(
                ftm.Marker(
                    coordinates=ftm.MapLatitudeLongitude(loc["lat"], loc["lon"]),
                    width=22,
                    height=22,
                    content=ft.Container(
                        width=22, height=22,
                        bgcolor=color,
                        shape=ft.BoxShape.CIRCLE,
                        border=ft.border.all(1.5, ft.Colors.WHITE),
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(icon_name, size=12, color=ft.Colors.WHITE),
                        on_click=lambda e, l=loc_data: show_place_info(l),
                    )
                )
            )
            
    places_marker_layer = ftm.MarkerLayer(markers=place_markers)

    is_light = (page.theme_mode == ft.ThemeMode.LIGHT) or (page.theme_mode == ft.ThemeMode.SYSTEM and page.platform_brightness == ft.Brightness.LIGHT)
    tile_url = "https://basemaps.cartocdn.com/light_all/{z}/{x}/{y}@2x.png" if is_light else "https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png"
    sat_url = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"

    the_map = ftm.Map(
        expand=True,
        initial_center=ftm.MapLatitudeLongitude(USF_CENTER_LAT, USF_CENTER_LON),
        initial_zoom=MAP_ZOOM_FULL,
        interaction_configuration=ftm.InteractionConfiguration(
            flags=ftm.InteractionFlag.ALL,
        ),
        layers=[
            ftm.TileLayer(url_template=sat_url),
            places_marker_layer,
            stop_marker_layer,
            bus_marker_layer,
            user_marker_layer,
            ftm.SimpleAttribution(
                text="© Esri",
                alignment=ft.Alignment.BOTTOM_RIGHT,
            ),
        ],
    )
    # ── Shared geo helper ────────────────────────────────────────────
    async def _get_user_position():
        """Try to get user's GPS position.  Returns (lat, lon) or fallback."""
        user_lat, user_lon = 28.0631, -82.4131  # Marshall Student Center

        if geolocator and not geolocator.get("tried"):
            try:
                import flet_geolocator as fg
                gl = fg.Geolocator(
                    on_error=lambda e: print(f"[Map] Geolocator error event: {e.data}"),
                )
                geolocator["gl"] = gl
                geolocator["fg"] = fg
            except Exception as ex:
                print(f"[Map] Failed to initialize Geolocator: {ex}")
            finally:
                geolocator["tried"] = True

        gl = geolocator.get("gl") if geolocator else None
        fg = geolocator.get("fg") if geolocator else None

        if gl and fg:
            try:
                # 1. Check current permission status
                status = await gl.get_permission_status()

                # 2. If not yet decided, trigger Android's system permission dialog
                if status in (
                    fg.GeolocatorPermissionStatus.DENIED,
                    fg.GeolocatorPermissionStatus.DENIED_FOREVER,
                ):
                    status = await gl.request_permission()

                # 3. If still denied after the prompt, tell the user how to fix it
                if status == fg.GeolocatorPermissionStatus.DENIED_FOREVER:
                    sb = ft.SnackBar(
                        content=ft.Text(
                            "Location permission denied. Enable it in Settings → Apps → Bull Runner Tracker → Permissions.",
                        ),
                        action="Open Settings",
                        on_action=lambda _: page.run_task(gl.open_app_settings),
                        duration=5000,
                    )
                    page.snack_bar = sb
                    sb.open = True
                    page.update()
                elif status == fg.GeolocatorPermissionStatus.DENIED:
                    sb = ft.SnackBar(
                        content=ft.Text(
                            "Location access is needed to show your position on the map."
                        ),
                        duration=3000,
                    )
                    page.snack_bar = sb
                    sb.open = True
                    page.update()
                else:
                    # Permission granted — get the position
                    pos = await gl.get_current_position()
                    if pos:
                        user_lat, user_lon = pos.latitude, pos.longitude
            except Exception as ex:
                print(f"[Map] Geolocator error: {ex}")

        return user_lat, user_lon

    def _update_user_dot(lat, lon):
        """Place / update the blue user-location circle on the map."""
        user_marker_layer.circles = [
            ftm.CircleMarker(
                coordinates=ftm.MapLatitudeLongitude(lat, lon),
                radius=8,
                color=ft.Colors.with_opacity(0.3, ACCENT_BLUE),
                border_color=ACCENT_BLUE,
                border_stroke_width=3,
            ),
        ]

    # ── Locate-me button ────────────────────────────────────────────
    async def center_on_user(e):
        """Locate and center on user."""
        user_lat, user_lon = await _get_user_position()
        _update_user_dot(user_lat, user_lon)
        await the_map.center_on(
            point=ftm.MapLatitudeLongitude(user_lat, user_lon),
            zoom=16,
        )
        page.update()

    locate_btn = ft.FloatingActionButton(
        icon=ft.Icons.MY_LOCATION,
        bgcolor=USF_GREEN,
        foreground_color="#FFFFFF",
        mini=True,
        on_click=center_on_user,
    )

    # ── Auto-locate on map open ─────────────────────────────────────
    async def _auto_locate():
        """Fetch user location once when the map view opens."""
        try:
            user_lat, user_lon = await _get_user_position()
            _update_user_dot(user_lat, user_lon)
            page.update()
        except Exception as ex:
            print(f"[Map] Auto-locate failed: {ex}")

    page.run_task(_auto_locate)

    def show_bus_info(b):
        dlg = ft.AlertDialog(
            title=ft.Text(
                b.get("route_name", "Unknown Route"),
                weight=ft.FontWeight.BOLD,
                color=b.get("color", USF_GREEN),
            ),
            content=ft.Column(
                tight=True,
                controls=[
                    ft.Text(f"Bus {b.get('name', b.get('id'))}", color=TEXT_SECONDARY),
                    ft.Text(f"Speed: {b.get('speed', 0)} mph", color=TEXT_SECONDARY),
                ],
            ),
            bgcolor=BG_CARD,
            actions=[
                ft.TextButton("Close", on_click=lambda e: _close_dlg()),
            ],
        )
        def _close_dlg():
            dlg.open = False
            page.update()
        page.dialog = dlg
        dlg.open = True
        page.update()

    def show_stop_info(s):
        dlg = ft.AlertDialog(
            title=ft.Text(
                s.get("name", "Unknown Stop"),
                weight=ft.FontWeight.BOLD,
                color=USF_GOLD,
            ),
            content=ft.Column(
                tight=True,
                controls=[
                    ft.Text(f"Stop ID: {s.get('id', '')}", color=TEXT_SECONDARY, size=12),
                ],
            ),
            bgcolor=BG_CARD,
            actions=[
                ft.TextButton("Close", on_click=lambda e: _close_dlg()),
            ],
        )
        def _close_dlg():
            dlg.open = False
            page.update()
        page.dialog = dlg
        dlg.open = True
        page.update()

    def refresh_data():
        """Refresh bus and stop markers."""
        try:
            # Bus markers
            vehicles = service.get_vehicles()
            new_bus = []
            for v in vehicles:
                try:
                    lat_f = float(v.get("latitude", 0))
                    lon_f = float(v.get("longitude", 0))
                except (TypeError, ValueError):
                    continue
                if lat_f == 0 or lon_f == 0:
                    continue

                if filter_route and str(v.get("route_id", "")) != filter_route:
                    continue

                color = v.get("color", USF_GREEN)
                route_name = v.get("route_name", "")
                bus_data = dict(v)  # capture for closure
                new_bus.append(
                    ftm.Marker(
                        coordinates=ftm.MapLatitudeLongitude(lat_f, lon_f),
                        width=30,
                        height=30,
                        content=ft.Container(
                            width=30,
                            height=30,
                            alignment=ft.Alignment.CENTER,
                            on_click=lambda e, b=bus_data: show_bus_info(b),
                            content=ft.Icon(
                                ft.Icons.DIRECTIONS_BUS,
                                color=color, 
                                size=26,
                            ),
                        ),
                    )
                )

            # Stop markers
            stops = service.get_stops()
            new_stops = []
            for s in stops:
                try:
                    slat = float(s.get("latitude", 0))
                    slon = float(s.get("longitude", 0))
                except (TypeError, ValueError):
                    continue
                
                if filter_route and filter_route not in s.get("routes", {}):
                    continue

                # Determine the primary color for this stop
                stop_routes = list(s.get("routes", {}).keys())
                stop_colors = []
                for rid in stop_routes:
                    c = service.get_route_for_id(rid).get("color", USF_GOLD)
                    if c and c not in stop_colors:
                        stop_colors.append(c)
                
                if not stop_colors:
                    stop_colors = [USF_GOLD]

                marker_size = 16

                # For multi-route stops, build vertical color slices
                if len(stop_colors) >= 2:
                    n = len(stop_colors)
                    slice_width = marker_size / n
                    slices = []
                    for i, color in enumerate(stop_colors):
                        # Determine border radius for pill shape
                        r = marker_size / 2
                        if i == 0:
                            br = ft.border_radius.only(top_left=r, bottom_left=r)
                        elif i == n - 1:
                            br = ft.border_radius.only(top_right=r, bottom_right=r)
                        else:
                            br = ft.border_radius.all(0)
                        slices.append(
                            ft.Container(
                                width=slice_width,
                                height=marker_size,
                                left=i * slice_width,
                                top=0,
                                bgcolor=color,
                                border_radius=br,
                            )
                        )
                    marker_content = ft.Stack(
                        width=marker_size,
                        height=marker_size,
                        controls=slices,
                    )
                else:
                    marker_content = ft.Icon(
                        ft.Icons.CIRCLE,
                        color=stop_colors[0],
                        size=14,
                    )

                stop_data = dict(s)  # capture for closure
                new_stops.append(
                    ftm.Marker(
                        coordinates=ftm.MapLatitudeLongitude(slat, slon),
                        width=20,
                        height=20,
                        content=ft.Container(
                            width=20,
                            height=20,
                            alignment=ft.Alignment.CENTER,
                            on_click=lambda e, st=stop_data: show_stop_info(st),
                            content=marker_content,
                        ),
                    )
                )
            stop_marker_layer.markers = new_stops

            # Bus markers
            bus_marker_layer.markers = new_bus

            stop_marker_layer.update()
            bus_marker_layer.update()
            the_map.update()

            page.update()
        except Exception as e:
            print(f"[Map] Refresh error: {e}")

    map_state = {"satellite": True}
    def toggle_satellite(e):
        map_state["satellite"] = not map_state["satellite"]
        if map_state["satellite"]:
            sat_btn.icon = ft.Icons.MAP
            the_map.layers[0] = ftm.TileLayer(url_template=sat_url)
            the_map.layers[-1] = ftm.SimpleAttribution(text="© Esri", alignment=ft.Alignment.BOTTOM_RIGHT)
        else:
            sat_btn.icon = ft.Icons.SATELLITE
            the_map.layers[0] = ftm.TileLayer(url_template=tile_url)
            the_map.layers[-1] = ftm.SimpleAttribution(text="© OpenStreetMap", alignment=ft.Alignment.BOTTOM_RIGHT)
        
        # In Flet Map, replacing layers triggers a base map update
        the_map.update()
        sat_btn.update()

    sat_btn = ft.FloatingActionButton(
        icon=ft.Icons.MAP,
        bgcolor=BG_CARD,
        mini=True,
        on_click=toggle_satellite,
    )

    content = ft.Stack(
        expand=True,
        controls=[
            the_map,
            ft.Column(
                spacing=8,
                right=16,
                bottom=24,
                controls=[
                    sat_btn,
                    locate_btn,
                ]
            )
        ],
    )

    return content, refresh_data

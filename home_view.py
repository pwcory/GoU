"""
View 1: Home Screen
Header row, search bar with category filter, live map preview, active routes.
"""

import flet as ft
import flet_map as ftm
from theme import *
from api_service import service
from location_data import CATEGORIES
from datetime import datetime


def build_home_view(page: ft.Page, on_navigate):
    """Build the home view controls."""

    selected_category = {"value": "All"}

    # ── Profile / Header Row ────────────────────────────────────────
    header_row = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.IconButton(
                icon=ft.Icons.SETTINGS,
                icon_color=USF_GOLD,
                icon_size=30,
                tooltip="Settings",
                on_click=lambda e: on_navigate("/settings"),
            ),
            ft.Text(
                "Bull Runner",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=USF_GOLD,
            ),
            ft.IconButton(
                icon=ft.Icons.NOTIFICATIONS,
                icon_color=USF_GOLD,
                icon_size=30,
                tooltip="Messages",
                on_click=lambda e: on_navigate("/messages"),
            ),
        ],
    )

    # ── Category Filter Dropdown ────────────────────────────────────
    category_badge = ft.Container(
        content=ft.Text("All", size=10, color=USF_GREEN),
        bgcolor=USF_GOLD,
        border_radius=10,
        padding=ft.padding.symmetric(horizontal=8, vertical=2),
        visible=False,
    )

    def _update_search_results(query):
        search_bar.controls.clear()
        
        from search_engine import search_locations
        results = search_locations(query, category=selected_category["value"])
        
        list_view = ft.ListView(expand=True, spacing=0)
        for loc, _ in results:
            list_view.controls.append(
                ft.ListTile(
                    title=ft.Text(loc["name"], color=TEXT_PRIMARY),
                    subtitle=ft.Text(loc.get("category", ""), color=TEXT_SECONDARY),
                    leading=ft.Icon(ft.Icons.PLACE, color=USF_GOLD),
                    on_click=lambda e, q=loc["name"]: submit_and_close(q)
                )
            )
        search_bar.controls.append(list_view)
        search_bar.update()

    def on_category_selected(e):
        cat = e.control.data
        selected_category["value"] = cat
        if cat == "All":
            category_badge.visible = False
        else:
            category_badge.content = ft.Text(cat, size=10, color=USF_GREEN)
            category_badge.visible = True
        page.update()
        
        # Auto-open and refresh search results
        query = search_bar.value or ""
        _update_search_results(query)
        page.run_task(search_bar.open_view)

    category_menu = ft.PopupMenuButton(
        icon=ft.Icons.FILTER_LIST,
        icon_color=USF_GOLD,
        tooltip="Filter by category",
        items=[
            ft.PopupMenuItem(
                content=cat,
                data=cat,
                on_click=on_category_selected,
            )
            for cat in ["All"] + CATEGORIES
        ],
    )

    # ── Search Bar ──────────────────────────────────────────────────
    def on_search_submit(e):
        query = e.control.value if hasattr(e.control, "value") else str(e.data)
        if query and query.strip():
            on_navigate(f"/results/{query.strip()}")

    def submit_and_close(query_str):
        on_navigate(f"/results/{query_str}")

    def on_search_change(e):
        query = e.data
        _update_search_results(query)

    search_bar = ft.SearchBar(
        bar_hint_text="Where do you want to go?",
        bar_leading=ft.Icon(ft.Icons.SEARCH, color=TEXT_SECONDARY),
        bar_trailing=[category_badge, category_menu],
        bar_bgcolor=BG_CARD,
        view_hint_text="Search for a place on or near campus...",
        on_submit=on_search_submit,
        on_change=on_search_change,
        on_tap=lambda e: page.run_task(e.control.open_view),
    )

    is_light = (page.theme_mode == ft.ThemeMode.LIGHT) or (page.theme_mode == ft.ThemeMode.SYSTEM and page.platform_brightness == ft.Brightness.LIGHT)
    tile_url = "https://basemaps.cartocdn.com/light_all/{z}/{x}/{y}@2x.png" if is_light else "https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png"
    sat_url = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"

    # ── Map Preview ─────────────────────────────────────────────────
    bus_marker_layer = ftm.MarkerLayer(markers=[])

    map_preview = ftm.Map(
        height=200,
        initial_center=ftm.MapLatitudeLongitude(USF_CENTER_LAT, USF_CENTER_LON),
        initial_zoom=MAP_ZOOM_PREVIEW,
        interaction_configuration=ftm.InteractionConfiguration(
            flags=ftm.InteractionFlag.NONE,
        ),
        on_tap=lambda e: on_navigate("/map"),
        layers=[
            ftm.TileLayer(url_template=sat_url),
            bus_marker_layer,
            ftm.SimpleAttribution(
                text="© Esri",
                alignment=ft.Alignment.BOTTOM_RIGHT,
            ),
        ],
    )

    map_container = ft.Container(
        content=map_preview,
        border_radius=16,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        shadow=ft.BoxShadow(
            spread_radius=0, blur_radius=12,
            color=ft.Colors.with_opacity(0.3, "#000000"),
        ),
    )

    map_label = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Text("Live Bus Map", size=14, weight=ft.FontWeight.W_600, color=TEXT_PRIMARY),
            ft.Row(
                spacing=4,
                controls=[
                    ft.Text("Tap to expand", size=11, color=TEXT_SECONDARY),
                    ft.Icon(ft.Icons.OPEN_IN_FULL, size=14, color=TEXT_SECONDARY),
                ],
            ),
        ],
    )

    # ── Active Routes Cards ─────────────────────────────────────────
    routes_header = ft.Text(
        "Routes", size=16, weight=ft.FontWeight.W_600, color=TEXT_PRIMARY
    )

    def build_route_card(route):
        color = route.get("color", USF_GREEN)
        status = service.is_route_running(route)
        status_icon = ft.Icons.CHECK_CIRCLE if status == "running" else ft.Icons.CANCEL
        status_color = ACCENT_GREEN if status == "running" else ACCENT_RED
        status_text = "Running" if status == "running" else "Not Running"

        day_of_week = datetime.now().weekday()
        name_lower = route.get("name", "").lower()
        if day_of_week >= 5:
            if any(r in name_lower for r in ["plum", "red", "orange", "brown"]):
                schedule_time = "11:00 AM - 6:00 PM"
            else:
                schedule_time = "No Weekend Service"
        elif day_of_week == 4:
            schedule_time = "7:00 AM - 6:00 PM"
        else:
            if "blue" in name_lower:
                schedule_time = "7:00 AM - 9:30 PM"
            else:
                schedule_time = "7:00 AM - 12:00 AM"

        return ft.Container(
            padding=12,
            border_radius=12,
            bgcolor=BG_CARD,
            on_click=lambda e, r_id=route.get("id"): on_navigate(f"/map/{r_id}"),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Container(width=6, height=40, bgcolor=color, border_radius=3),
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text(route.get("name", ""), size=14,
                                            weight=ft.FontWeight.W_600, color=TEXT_PRIMARY),
                                    ft.Text(f"Schedule: {schedule_time}", size=11,
                                            color=TEXT_SECONDARY),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.Icon(status_icon, color=status_color, size=16),
                            ft.Text(status_text, size=12, color=status_color),
                        ],
                    ),
                ],
            ),
        )

    # ── The View reference — will be set by main.py ─────────────────
    view_ref = {"view": None}

    def refresh_data():
        """Refresh vehicle markers and route cards."""
        try:
            # Update bus markers
            vehicles = service.get_vehicles()
            new_markers = []
            for v in vehicles:
                try:
                    lat_f = float(v.get("latitude", 0))
                    lon_f = float(v.get("longitude", 0))
                except (TypeError, ValueError):
                    continue
                if lat_f == 0 or lon_f == 0:
                    continue

                color = v.get("color", USF_GREEN)
                new_markers.append(
                    ftm.Marker(
                        coordinates=ftm.MapLatitudeLongitude(lat_f, lon_f),
                        content=ft.Icon(ft.Icons.DIRECTIONS_BUS,
                                        color=color, size=22),
                    )
                )
            bus_marker_layer.markers = new_markers
            bus_marker_layer.update()
            map_preview.update()

            # Build route cards and update the view's controls
            routes = service.get_routes()
            routes_header.value = f"Routes ({len(routes)})"

            # Rebuild the full controls list for the view
            all_controls = [
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=16, vertical=8),
                    content=ft.Column(
                        spacing=10,
                        controls=[
                            header_row,
                            search_bar,
                            map_label,
                            map_container,
                            ft.Divider(height=1, color=ft.Colors.with_opacity(0.1, "#FFFFFF")),
                            routes_header,
                        ],
                    ),
                ),
            ]

            for r in routes:
                try:
                    name = r.get("name", "")
                    if name:
                        card = build_route_card(r)
                        all_controls.append(
                            ft.Container(
                                padding=ft.padding.symmetric(horizontal=16),
                                content=card,
                            )
                        )
                except Exception as card_err:
                    print(f"[Home] Error building card for {r.get('name', '?')}: {card_err}")

            # Add bottom padding
            all_controls.append(ft.Container(height=20))

            if view_ref["view"]:
                view_ref["view"].controls = all_controls
            page.update()
        except Exception as e:
            print(f"[Home] Refresh error: {e}")

    # Return: initial controls, refresh fn, and view_ref setter
    initial_controls = [
        ft.Container(
            padding=ft.padding.symmetric(horizontal=16, vertical=8),
            content=ft.Column(
                spacing=10,
                controls=[
                    header_row,
                    search_bar,
                    map_label,
                    map_container,
                    ft.Divider(height=1, color=ft.Colors.with_opacity(0.1, "#FFFFFF")),
                    routes_header,
                    ft.ProgressRing(color=USF_GREEN, width=24, height=24),
                ],
            ),
        ),
    ]

    return initial_controls, refresh_data, view_ref

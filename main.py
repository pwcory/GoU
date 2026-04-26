"""
USF Bull Runner Tracker — Main Entry Point
A Flet mobile app for tracking USF Bull Runner buses in real-time.
"""

import asyncio
import time
import threading
import flet as ft
from theme import *
from api_service import service


def main(page: ft.Page):
    # ── Page Setup ──────────────────────────────────────────────────
    page.title = "GoU"
    
    page.theme_mode = ft.ThemeMode.DARK

    page.bgcolor = BG_DARK
    page.padding = 0
    page.spacing = 0

    page.theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=USF_GREEN,
            on_primary="white",
        ),
    )
    # dark_theme automatically derives from theme but uses dark defaults
    page.dark_theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=USF_GREEN,
            on_primary="white",
        ),
    )

    # ── State ───────────────────────────────────────────────────────
    current_refresh_fn = {"fn": None}

    # ── Geolocator (lazy-initialized by views on first use) ─────────
    geolocator = {"gl": None, "fg": None, "tried": False}

    # ── Navigation ──────────────────────────────────────────────────
    def navigate(route: str):
        page.route = route
        route_change(None)

    def route_change(e):
        route = page.route
        if route == "/" or route == "":
            page.views.clear()

        # ── Home View ───────────────────────────────────────────────
        if route == "/" or route == "":
            from views.home_view import build_home_view
            controls_list, refresh_fn, view_ref = build_home_view(page, navigate)
            current_refresh_fn["fn"] = refresh_fn
            home_view = ft.View(
                route="/",
                bgcolor=BG_DARK,
                padding=0,
                spacing=0,
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.SafeArea(
                        content=ft.Column(
                            spacing=0,
                            controls=controls_list,
                        ),
                    ),
                ],
            )
            view_ref["view"] = home_view
            home_view.data = refresh_fn
            page.views.append(home_view)
            page.update()
            try:
                refresh_fn()
            except Exception as ex:
                print(f"[Main] Home refresh error: {ex}")

        # ── Full-Screen Map ─────────────────────────────────────────
        elif route.startswith("/map"):
            filter_route = route.split("/map/", 1)[1] if "/map/" in route else None
            from views.map_view import build_map_view
            content, refresh_fn = build_map_view(page, navigate, filter_route, geolocator)
            current_refresh_fn["fn"] = refresh_fn
            view = ft.View(
                route=route,
                bgcolor=BG_DARK,
                padding=0,
                appbar=ft.AppBar(
                    title=ft.Text("Live Bus Map", color=TEXT_PRIMARY),
                    bgcolor=BG_CARD,
                    leading=ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        icon_color=USF_GOLD,
                        on_click=lambda e: view_pop(e),
                    ),
                ),
                controls=[content],
            )
            view.data = refresh_fn
            page.views.append(view)
            page.update()
            try:
                refresh_fn()
            except Exception as ex:
                print(f"[Main] Map refresh error: {ex}")

        # ── Messages ───────────────────────────────────────────────────
        elif route == "/messages":
            from views.messages_view import build_messages_view
            view = build_messages_view(page, lambda e: view_pop(e))
            current_refresh_fn["fn"] = None # No live refresh for messages needed yet
            view.data = None
            page.views.append(view)
            page.update()

        # ── Search Results ──────────────────────────────────────────
        elif route.startswith("/results/"):
            query = route.split("/results/", 1)[1] if "/results/" in route else ""
            from views.results_view import build_results_view
            content, refresh_fn = build_results_view(page, query, navigate, geolocator)
            current_refresh_fn["fn"] = refresh_fn
            view = ft.View(
                route=route,
                bgcolor=BG_DARK,
                padding=0,
                appbar=ft.AppBar(
                    title=ft.Text("Results", color=TEXT_PRIMARY),
                    bgcolor=BG_CARD,
                    leading=ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        icon_color=USF_GOLD,
                        on_click=lambda e: view_pop(e),
                    ),
                ),
                controls=[content],
            )
            view.data = refresh_fn
            page.views.append(view)
            page.update()

        # ── Trip Guidance ───────────────────────────────────────────
        elif route.startswith("/trip/"):
            parts = route.split("/")
            route_id = parts[2] if len(parts) > 2 else ""
            stop_id = parts[3] if len(parts) > 3 else ""
            from views.trip_view import build_trip_view
            content, refresh_fn = build_trip_view(
                page, route_id, stop_id, navigate, geolocator
            )
            current_refresh_fn["fn"] = refresh_fn
            view = ft.View(
                route=route,
                bgcolor=BG_DARK,
                padding=0,
                appbar=ft.AppBar(
                    title=ft.Text("Trip", color=TEXT_PRIMARY),
                    bgcolor=BG_CARD,
                    leading=ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        icon_color=USF_GOLD,
                        on_click=lambda e: view_pop(e),
                    ),
                ),
                controls=[content],
            )
            view.data = refresh_fn
            page.views.append(view)
            page.update()
            try:
                refresh_fn()
            except Exception as ex:
                print(f"[Main] Trip refresh error: {ex}")

        # ── Settings ────────────────────────────────────────────────
        elif route == "/settings":
            from views.settings_view import build_settings_view
            content = build_settings_view(page, navigate)
            current_refresh_fn["fn"] = None
            view = ft.View(
                route="/settings",
                bgcolor=BG_DARK,
                padding=0,
                appbar=ft.AppBar(
                    title=ft.Text("Settings", color=TEXT_PRIMARY),
                    bgcolor=BG_CARD,
                    leading=ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        icon_color=USF_GOLD,
                        on_click=lambda e: view_pop(e),
                    ),
                ),
                controls=[content],
            )
            view.data = None
            page.views.append(view)
            page.update()

    def view_pop(e):
        if len(page.views) > 1:
            page.views.pop()
            top = page.views[-1]
            page.route = top.route
            current_refresh_fn["fn"] = top.data
            page.update()

    page.on_route_change = route_change
    page.on_view_pop = view_pop

    # ── Auto-Refresh Timer (background thread) ──────────────────────
    def auto_refresh():
        """Periodic refresh of current view data."""
        while True:
            time.sleep(REFRESH_INTERVAL_MS / 1000)
            try:
                fn = current_refresh_fn.get("fn")
                if fn:
                    # In Flet, updating UI from background thread is allowed, but 
                    # wrapping it in a page method ensures it attaches correctly.
                    # Also helps prevent dropped frames for map redraws.
                    fn()
            except Exception as ex:
                print(f"[Timer] Refresh error: {ex}")

    # ── Startup (synchronous) ───────────────────────────────────────
    # Show loading
    loading = ft.Container(
        expand=True,
        bgcolor=BG_DARK,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=20,
            controls=[
                ft.Icon(ft.Icons.DIRECTIONS_BUS, size=64, color=USF_GOLD),
                ft.Text("GoU", size=24,
                        weight=ft.FontWeight.BOLD, color=USF_GOLD),
                ft.ProgressRing(color=USF_GREEN, width=36, height=36),
                ft.Text("Connecting to Passio Go...", size=13,
                        color=TEXT_SECONDARY),
            ],
        ),
    )
    page.add(loading)
    page.update()

    # Initialize API (blocking — runs on main thread during startup)
    success = service.initialize()

    if not success:
        loading.content = ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=16,
            controls=[
                ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=ACCENT_RED),
                ft.Text("Connection Error", size=20,
                        weight=ft.FontWeight.BOLD, color=ACCENT_RED),
                ft.Text(
                    "Could not connect to Passio Go.\nCheck your internet connection.",
                    size=13, color=TEXT_SECONDARY, text_align=ft.TextAlign.CENTER,
                ),
            ],
        )
        page.update()
        return

    # Clear loading and navigate to home
    page.controls.clear()
    page.update()

    # Start auto-refresh in background thread
    threading.Thread(target=auto_refresh, daemon=True).start()

    # Go to home
    page.route = "/"
    route_change(None)


if __name__ == "__main__":
    ft.run(main)

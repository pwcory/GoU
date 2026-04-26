"""
View 5: Settings / Profile
Notifications, favorites, theme, refresh interval, about.
"""

import flet as ft
from theme import *


def build_settings_view(page: ft.Page, on_navigate):
    """Build the settings view."""

    def _section_title(text):
        return ft.Text(text, size=14, weight=ft.FontWeight.W_600,
                       color=USF_GOLD)

    def _setting_row(icon, label, control):
        return ft.Container(
            padding=ft.padding.symmetric(horizontal=4, vertical=8),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Icon(icon, color=TEXT_SECONDARY, size=20),
                            ft.Text(label, size=14, color=TEXT_PRIMARY),
                        ],
                    ),
                    control,
                ],
            ),
        )

    # ── Theme ───────────────────────────────────────────────────────
    # Derive the initial dropdown value from the current theme mode
    if page.theme_mode == ft.ThemeMode.DARK:
        current_theme_pref = "Dark"
    elif page.theme_mode == ft.ThemeMode.LIGHT:
        current_theme_pref = "Light"
    else:
        current_theme_pref = "System"

    theme_dropdown = ft.Dropdown(
        value=current_theme_pref,
        width=120,
        options=[
            ft.dropdown.Option("Dark"),
            ft.dropdown.Option("Light"),
            ft.dropdown.Option("System"),
        ],
        border_color=TEXT_MUTED,
        text_size=13,
        on_select=lambda e: _apply_theme(e.control.value),
    )

    def _apply_theme(value):
        if value == "Dark":
            page.theme_mode = ft.ThemeMode.DARK
        elif value == "Light":
            page.theme_mode = ft.ThemeMode.LIGHT
        else:
            page.theme_mode = ft.ThemeMode.SYSTEM
        page.update()



    # ── About ───────────────────────────────────────────────────────
    about_section = ft.Container(
        padding=14,
        border_radius=12,
        bgcolor=BG_CARD,
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Text("Bull Runner Tracker", size=16,
                        weight=ft.FontWeight.BOLD, color=USF_GOLD),
                ft.Text("Version 1.0.0", size=12, color=TEXT_SECONDARY),
                ft.Divider(height=1, color=ft.Colors.with_opacity(0.1, "#FFFFFF")),
                ft.Text("Powered by Passio Go (unofficial)",
                        size=11, color=TEXT_MUTED),
                ft.TextButton(
                    content=ft.Text("USF Parking & Transportation"),
                    on_click=lambda e: page.launch_url(
                        "https://www.usf.edu/parking/bull-runner/index.aspx"
                    ),
                ),
                ft.Text(
                    "Data provided by the Passio Go transit system. "
                    "This app is not officially affiliated with USF or Passio Technologies.",
                    size=10, color=TEXT_MUTED,
                ),
            ],
        ),
    )

    content = ft.SafeArea(
        content=ft.Container(
            padding=ft.padding.symmetric(horizontal=16, vertical=8),
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                spacing=8,
                controls=[
                    ft.Container(height=8),
                    _section_title("Preferences"),
                    ft.Container(
                        padding=14, border_radius=12, bgcolor=BG_CARD,
                        content=ft.Column(
                            spacing=0,
                            controls=[
                                _setting_row(ft.Icons.PALETTE, "Theme", theme_dropdown),
                            ],
                        ),
                    ),
                    ft.Container(height=4),
                    _section_title("About"),
                    about_section,
                ],
            ),
        ),
    )

    return content

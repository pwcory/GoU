import flet as ft
import re
from theme import *
from api_service import service

def _clean_html(html_text):
    """Simple parser to remove or convert basic HTML tags."""
    if not html_text:
        return ""
    # Convert <br> and <p> to newlines
    html_text = re.sub(r'<br\s*/?>', '\n', html_text, flags=re.IGNORECASE)
    html_text = re.sub(r'</?p>', '\n\n', html_text, flags=re.IGNORECASE)
    # Strip remaining tags
    html_text = re.sub(r'<[^>]+>', '', html_text)
    # Decode basic entities (very basic)
    html_text = html_text.replace("&nbsp;", " ")
    return html_text.strip()

def build_messages_view(page: ft.Page, on_back):
    messages = service.get_messages()

    if not messages:
        content = ft.Container(
            content=ft.Text("No messages at this time.", color=TEXT_SECONDARY),
            alignment=ft.alignment.center,
            expand=True,
        )
    else:
        list_items = []
        for msg in messages:
            list_items.append(
                ft.Container(
                    bgcolor=BG_CARD,
                    border_radius=8,
                    padding=16,
                    margin=ft.margin.only(bottom=12),
                    content=ft.Column(
                        controls=[
                            ft.Text(msg["name"], weight=ft.FontWeight.BOLD, size=18, color=USF_GOLD),
                            ft.Text(_clean_html(msg["html"]), color=TEXT_PRIMARY),
                            ft.Text(msg["created"], size=12, color=TEXT_SECONDARY),
                        ],
                        spacing=8
                    )
                )
            )
        
        content = ft.ListView(
            controls=list_items,
            expand=True,
            padding=20,
            spacing=10,
        )

    view = ft.View(
        route="/messages",
        bgcolor=BG_DARK,
        padding=0,
        appbar=ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, on_click=on_back),
            title=ft.Text("System Messages", weight=ft.FontWeight.BOLD),
            bgcolor=BG_DARK,
            center_title=True,
        ),
        controls=[content],
    )
    return view

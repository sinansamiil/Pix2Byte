"""
ui/header.py
Modern Dark UI Header with typographic Pix2Byte logo, version badge and live status.
"""

import tkinter as tk
import customtkinter as ctk
from ui.theme import (
    BG_DARK, SURFACE_CARD, BORDER_SUBTLE,
    ACCENT_BLUE, ACCENT_ORANGE, ACCENT_GREEN,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED
)


class HeaderFrame(ctk.CTkFrame):
    """Application top header bar."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=SURFACE_CARD,
            corner_radius=0,
            border_width=1,
            border_color=BORDER_SUBTLE,
            height=60,
            **kwargs
        )
        self.pack_propagate(False)

        # Container for layout
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=20, pady=8)

        # ----------------- Left: Logo & Badges -----------------
        left_box = ctk.CTkFrame(inner, fg_color="transparent")
        left_box.pack(side="left", fill="y", anchor="w")

        # "PIX" label in Orange
        lbl_pix = ctk.CTkLabel(
            left_box,
            text="PIX",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=ACCENT_ORANGE
        )
        lbl_pix.pack(side="left", padx=(0, 3))

        # "2" in circular badge with electric blue fill & white text
        badge_canvas = tk.Canvas(
            left_box,
            width=24,
            height=24,
            bg=SURFACE_CARD,
            highlightthickness=0,
            bd=0
        )
        badge_canvas.pack(side="left", padx=1)
        # Draw anti-aliased circle
        badge_canvas.create_oval(2, 2, 22, 22, fill=ACCENT_BLUE, outline="")
        badge_canvas.create_text(
            12, 12,
            text="2",
            fill="#FFFFFF",
            font=("Segoe UI", 11, "bold")
        )

        # "BYTE" label in Electric Blue
        lbl_byte = ctk.CTkLabel(
            left_box,
            text="BYTE",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=ACCENT_BLUE
        )
        lbl_byte.pack(side="left", padx=(3, 10))

        # Version Badge "v1.0 PRO"
        ver_frame = ctk.CTkFrame(
            left_box,
            fg_color="#1E293B",
            corner_radius=12,
            border_width=1,
            border_color="#0284C7"
        )
        ver_frame.pack(side="left", padx=(0, 14), pady=4)

        lbl_ver = ctk.CTkLabel(
            ver_frame,
            text="v1.0 PRO",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#38BDF8"
        )
        lbl_ver.pack(padx=8, pady=2)

        # Separator line
        sep = ctk.CTkFrame(left_box, fg_color=BORDER_SUBTLE, width=1, height=24)
        sep.pack(side="left", padx=(0, 14))

        # Subtitle / Tagline
        lbl_tagline = ctk.CTkLabel(
            left_box,
            text="OLED & Embedded Bitmap Dönüştürücü",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=TEXT_SECONDARY
        )
        lbl_tagline.pack(side="left")

        # ----------------- Right: Live Status / Info -----------------
        self.right_box = ctk.CTkFrame(inner, fg_color="transparent")
        self.right_box.pack(side="right", fill="y", anchor="e")

        # Status badge
        self.status_badge = ctk.CTkLabel(
            self.right_box,
            text="● Hazır",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=ACCENT_GREEN
        )
        self.status_badge.pack(side="right", padx=(10, 0))

        self.stats_label = ctk.CTkLabel(
            self.right_box,
            text="Ekran: 128x64 | 1024 Bytes",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=TEXT_MUTED
        )
        self.stats_label.pack(side="right", padx=10)

    def update_status(self, text: str, color: str = ACCENT_GREEN):
        """Update live status message."""
        self.status_badge.configure(text=f"● {text}", text_color=color)

    def update_stats(self, stats_text: str):
        """Update hardware specs stats string."""
        self.stats_label.configure(text=stats_text)

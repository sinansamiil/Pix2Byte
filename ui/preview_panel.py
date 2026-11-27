"""
ui/preview_panel.py
Right workspace for Pix2Byte containing:
- Tab 1: IMAGE → BYTE (Side-by-side Original vs OLED Hardware Simulation + Monospace Live Code)
- Tab 2: BYTE → IMAGE (Reverse hex byte-array decoder to visual OLED screen with PNG/JPG export)
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from typing import Optional, Tuple
import numpy as np
from PIL import Image

from ui.theme import (
    SURFACE_CARD, SURFACE_INPUT, BORDER_SUBTLE,
    ACCENT_BLUE, ACCENT_BLUE_HOVER, ACCENT_ORANGE, ACCENT_ORANGE_HOVER,
    ACCENT_GREEN, ACCENT_RED, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    OLED_THEMES
)
from ui.canvas_view import HardwareCanvasView
from core.code_generator import CodeGenerator, OutputFormat


class PreviewPanel(ctk.CTkFrame):
    """Right workspace panel with Tabbed Interface."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        # Tabview
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=SURFACE_CARD,
            segmented_button_fg_color="#0F172A",
            segmented_button_selected_color=ACCENT_BLUE,
            segmented_button_selected_hover_color=ACCENT_BLUE_HOVER,
            segmented_button_unselected_color="#1E293B",
            segmented_button_unselected_hover_color="#334155",
            text_color=TEXT_PRIMARY
        )
        self.tabview.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Add tabs
        self.tab_img_to_byte = self.tabview.add("  IMAGE → BYTE (Dönüştürücü)  ")
        self.tab_byte_to_img = self.tabview.add("  BYTE → IMAGE (Tersine Çözücü)  ")

        # Build individual tabs
        self._build_tab_image_to_byte()
        self._build_tab_byte_to_image()

    # =========================================================================
    # TAB 1: IMAGE → BYTE
    # =========================================================================
    def _build_tab_image_to_byte(self):
        tab = self.tab_img_to_byte

        # Paned-like layout: Upper half (Canvases), Lower half (Code Editor)
        # Using two frames packed with expand=True
        self.upper_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.upper_frame.pack(fill="both", expand=True, padx=4, pady=(4, 6))

        # Toolbar above canvases: OLED Theme & Pixel Grid
        canvas_toolbar = ctk.CTkFrame(self.upper_frame, fg_color="#0E1626", height=38, corner_radius=6)
        canvas_toolbar.pack(fill="x", pady=(0, 6))

        # Simulation Theme selector
        ctk.CTkLabel(
            canvas_toolbar,
            text="Simülasyon Teması:",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=TEXT_SECONDARY
        ).pack(side="left", padx=(10, 4))

        self.theme_menu = ctk.CTkOptionMenu(
            canvas_toolbar,
            values=list(OLED_THEMES.keys()),
            font=ctk.CTkFont(size=11),
            width=200,
            fg_color="#1E293B",
            button_color="#334155",
            command=self._on_theme_changed
        )
        self.theme_menu.set("Beyaz (White OLED)")
        self.theme_menu.pack(side="left", padx=4)

        # Pixel Grid Toggle Switch
        self.switch_grid = ctk.CTkSwitch(
            canvas_toolbar,
            text="Piksel Izgarası (Grid)",
            font=ctk.CTkFont(size=11),
            progress_color=ACCENT_BLUE,
            command=self._on_grid_toggled
        )
        self.switch_grid.select()  # Grid ON by default
        self.switch_grid.pack(side="left", padx=16)

        # Dual Canvas Split (Side by Side)
        canvases_box = ctk.CTkFrame(self.upper_frame, fg_color="transparent")
        canvases_box.pack(fill="both", expand=True)

        # Left Canvas: Original Image
        self.orig_canvas = HardwareCanvasView(
            canvases_box,
            title="Orijinal Görsel",
            is_simulation=False
        )
        self.orig_canvas.pack(side="left", fill="both", expand=True, padx=(0, 4))

        # Right Canvas: OLED Hardware Simulation
        self.sim_canvas = HardwareCanvasView(
            canvases_box,
            title="OLED Donanım Simülasyonu",
            is_simulation=True
        )
        self.sim_canvas.pack(side="right", fill="both", expand=True, padx=(4, 0))

        # ---------------- Lower Half: Live Code Box ----------------
        self.lower_frame = ctk.CTkFrame(tab, fg_color=SURFACE_CARD, corner_radius=8, border_width=1, border_color=BORDER_SUBTLE)
        self.lower_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))

        # Code Header Bar
        code_header = ctk.CTkFrame(self.lower_frame, fg_color="transparent", height=36)
        code_header.pack(fill="x", padx=10, pady=(6, 4))

        lbl_code_title = ctk.CTkLabel(
            code_header,
            text="Canlı C++ / Arduino Kodu (PROGMEM)",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=TEXT_PRIMARY
        )
        lbl_code_title.pack(side="left")

        # Stats Badge
        self.lbl_code_stats = ctk.CTkLabel(
            code_header,
            text="0 Bytes",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=ACCENT_BLUE
        )
        self.lbl_code_stats.pack(side="left", padx=12)

        # Quick Copy Button
        self.btn_quick_copy = ctk.CTkButton(
            code_header,
            text="📋 Kopyala",
            width=80,
            height=26,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#1E293B",
            hover_color="#334155",
            command=self._on_quick_copy_code
        )
        self.btn_quick_copy.pack(side="right")

        # Code Textbox
        self.txt_code = ctk.CTkTextbox(
            self.lower_frame,
            fg_color="#070B12",
            text_color="#E2E8F0",
            font=ctk.CTkFont(family="Consolas", size=11),
            border_width=1,
            border_color="#182234",
            wrap="none"
        )
        self.txt_code.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _on_theme_changed(self, theme_name: str):
        self.sim_canvas.set_theme(theme_name)

    def _on_grid_toggled(self):
        self.sim_canvas.set_grid(bool(self.switch_grid.get()))

    def update_image_to_byte_views(
        self,
        orig_img: Optional[Image.Image],
        mask: Optional[np.ndarray],
        code_text: str,
        byte_count: int,
        is_rgb: bool = False,
        rgb_img: Optional[Image.Image] = None
    ):
        """Update Tab 1 canvases and code editor."""
        # Update original canvas with genuine source image
        if orig_img is not None:
            self.orig_canvas.set_image(orig_img)

        # Update simulation canvas
        if mask is not None:
            self.sim_canvas.set_mask(mask, is_rgb=is_rgb, rgb_img=rgb_img)

        # Update code text
        self.txt_code.delete("1.0", "end")
        self.txt_code.insert("1.0", code_text)

        # Update stats
        if mask is not None:
            h, w = mask.shape
            self.lbl_code_stats.configure(text=f"{w}x{h} px | {byte_count} Bytes PROGMEM")

    def _on_quick_copy_code(self):
        code = self.txt_code.get("1.0", "end-1c")
        if code.strip():
            self.clipboard_clear()
            self.clipboard_append(code)
            self.btn_quick_copy.configure(text="✓ Kopyalandı!", fg_color=ACCENT_GREEN)
            self.after(1500, lambda: self.btn_quick_copy.configure(text="📋 Kopyala", fg_color="#1E293B"))

    # =========================================================================
    # TAB 2: BYTE → IMAGE (Tersine Dönüştürücü)
    # =========================================================================
    def _build_tab_byte_to_image(self):
        tab = self.tab_byte_to_img

        split_container = ctk.CTkFrame(tab, fg_color="transparent")
        split_container.pack(fill="both", expand=True, padx=4, pady=4)

        # Left Column: Inputs & Textbox
        left_col = ctk.CTkFrame(split_container, fg_color=SURFACE_CARD, corner_radius=8, border_width=1, border_color=BORDER_SUBTLE)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 4))

        # Input Header
        in_hdr = ctk.CTkFrame(left_col, fg_color="transparent", height=36)
        in_hdr.pack(fill="x", padx=12, pady=(10, 4))

        ctk.CTkLabel(
            in_hdr,
            text="Mevcut C++ Byte Dizisini Yapıştırın:",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=TEXT_PRIMARY
        ).pack(side="left")

        # Format selector
        fmt_row = ctk.CTkFrame(left_col, fg_color="transparent")
        fmt_row.pack(fill="x", padx=12, pady=(2, 4))

        ctk.CTkLabel(fmt_row, text="Bellek Dizilim Formatı:", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(side="left", padx=(0, 6))
        self.reverse_format_menu = ctk.CTkOptionMenu(
            fmt_row,
            values=[
                OutputFormat.MONO_ADAFRUIT,
                OutputFormat.SSD1306_PAGES,
                OutputFormat.RGB565
            ],
            font=ctk.CTkFont(size=11),
            width=240,
            fg_color="#1E293B",
            button_color="#334155"
        )
        self.reverse_format_menu.set(OutputFormat.MONO_ADAFRUIT)
        self.reverse_format_menu.pack(side="left")

        # Width / Height row
        dim_row = ctk.CTkFrame(left_col, fg_color="transparent")
        dim_row.pack(fill="x", padx=12, pady=(4, 6))

        ctk.CTkLabel(dim_row, text="Genişlik (W):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(side="left", padx=(0, 4))
        self.entry_rev_w = ctk.CTkEntry(dim_row, width=64, height=26, font=ctk.CTkFont(size=11), fg_color=SURFACE_INPUT)
        self.entry_rev_w.insert(0, "128")
        self.entry_rev_w.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(dim_row, text="Yükseklik (H):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(side="left", padx=(0, 4))
        self.entry_rev_h = ctk.CTkEntry(dim_row, width=64, height=26, font=ctk.CTkFont(size=11), fg_color=SURFACE_INPUT)
        self.entry_rev_h.insert(0, "64")
        self.entry_rev_h.pack(side="left")

        # Paste Textbox
        self.txt_byte_input = ctk.CTkTextbox(
            left_col,
            fg_color="#070B12",
            text_color="#E2E8F0",
            font=ctk.CTkFont(family="Consolas", size=11),
            border_width=1,
            border_color="#182234",
            wrap="char"
        )
        self.txt_byte_input.pack(fill="both", expand=True, padx=12, pady=(4, 8))
        # Insert sample prompt
        self.txt_byte_input.insert("1.0", "// Buraya '0x00, 0xFF, ...' hex dizinizi veya tum 'const unsigned char ...' kodunu yapistirin.\n")

        # Buttons row
        btn_row = ctk.CTkFrame(left_col, fg_color="transparent")
        btn_row.pack(fill="x", padx=12, pady=(0, 10))

        self.btn_decode = ctk.CTkButton(
            btn_row,
            text="⚡ Görsele Dönüştür (Decode)",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=ACCENT_BLUE,
            hover_color=ACCENT_BLUE_HOVER,
            height=32,
            command=self._on_decode_clicked
        )
        self.btn_decode.pack(side="left", fill="x", expand=True, padx=(0, 4))

        btn_clear = ctk.CTkButton(
            btn_row,
            text="Temizle",
            font=ctk.CTkFont(size=11),
            fg_color="#1E293B",
            hover_color="#334155",
            width=70,
            height=32,
            command=lambda: self.txt_byte_input.delete("1.0", "end")
        )
        btn_clear.pack(side="right")

        # Status Label
        self.lbl_decode_status = ctk.CTkLabel(
            left_col,
            text="Dönüştürmek için hex dizisi girin.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=TEXT_MUTED
        )
        self.lbl_decode_status.pack(fill="x", padx=12, pady=(0, 8))

        # Right Column: Decoded Screen Simulation & PNG Export
        right_col = ctk.CTkFrame(split_container, fg_color="transparent")
        right_col.pack(side="right", fill="both", expand=True, padx=(4, 0))

        # Toolbar for decoded canvas
        rev_toolbar = ctk.CTkFrame(right_col, fg_color="#0E1626", height=38, corner_radius=6)
        rev_toolbar.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(
            rev_toolbar,
            text="Simülasyon Rengi:",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_SECONDARY
        ).pack(side="left", padx=(10, 4))

        self.rev_theme_menu = ctk.CTkOptionMenu(
            rev_toolbar,
            values=list(OLED_THEMES.keys()),
            font=ctk.CTkFont(size=11),
            width=180,
            fg_color="#1E293B",
            button_color="#334155",
            command=lambda v: self.rev_sim_canvas.set_theme(v)
        )
        self.rev_theme_menu.set("Beyaz (White OLED)")
        self.rev_theme_menu.pack(side="left", padx=4)

        # Decoded Screen Canvas
        self.rev_sim_canvas = HardwareCanvasView(
            right_col,
            title="Çözülen OLED Ekran Görünümü",
            is_simulation=True
        )
        self.rev_sim_canvas.pack(fill="both", expand=True, pady=(0, 6))

        # Download Decoded Image Button
        self.btn_download_decoded = ctk.CTkButton(
            right_col,
            text="💾 Çözülen Görseli Kaydet (PNG / JPG)",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=ACCENT_ORANGE,
            hover_color=ACCENT_ORANGE_HOVER,
            height=34,
            command=self._on_download_decoded_image
        )
        self.btn_download_decoded.pack(fill="x")

        # Decoded state
        self._decoded_image: Optional[Image.Image] = None
        self._decoded_mask: Optional[np.ndarray] = None

    def _on_decode_clicked(self):
        text = self.txt_byte_input.get("1.0", "end-1c")
        try:
            w = int(self.entry_rev_w.get().strip())
            h = int(self.entry_rev_h.get().strip())
        except ValueError:
            messagebox.showerror("Hata", "Lütfen geçerli genişlik ve yükseklik sayıları girin.")
            return

        fmt = self.reverse_format_menu.get()
        img, mask, msg = CodeGenerator.decode_byte_array_to_image(text, w, h, fmt)

        if img is None:
            self.lbl_decode_status.configure(text=msg, text_color=ACCENT_RED)
            messagebox.showerror("Dönüştürme Hatası", msg)
            return

        self._decoded_image = img
        self._decoded_mask = mask
        self.lbl_decode_status.configure(text=msg, text_color=ACCENT_GREEN)

        is_rgb = (fmt == OutputFormat.RGB565)
        self.rev_sim_canvas.set_mask(mask, is_rgb=is_rgb, rgb_img=img)

    def _on_download_decoded_image(self):
        if self._decoded_image is None:
            messagebox.showwarning("Uyarı", "Kaydedilecek çözülmüş bir görsel yok.")
            return

        file_path = filedialog.asksaveasfilename(
            title="Çözülen Görseli Kaydet",
            defaultextension=".png",
            filetypes=[("PNG Görseli (*.png)", "*.png"), ("JPEG Görseli (*.jpg)", "*.jpg")]
        )
        if not file_path:
            return

        # Prompt user for scale (1x original vs 8x high-res pixel art)
        choice = messagebox.askyesno(
            "Piksel Sanatı Büyütme",
            "Görsel net piksel sanatı olarak (8x NEAREST büyütülmüş) kaydedilsin mi?\n\n"
            "'Evet' : 8x Net Piksel Sanatı\n'Hayır' : 1x Orijinal Çözünürlük"
        )
        try:
            if choice:
                w, h = self._decoded_image.size
                scaled = self._decoded_image.resize((w * 8, h * 8), Image.Resampling.NEAREST)
                scaled.save(file_path)
            else:
                self._decoded_image.save(file_path)
            messagebox.showinfo("Başarılı", f"Görsel başarıyla kaydedildi:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Kayıt Hatası", f"Görsel kaydedilirken hata oluştu:\n{e}")

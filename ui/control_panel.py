"""
ui/control_panel.py
Left scrollable control panel for Pix2Byte containing all categorized setting cards.
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from typing import Callable, Optional, List
from PIL import Image

from ui.theme import (
    SURFACE_CARD, SURFACE_CARD_HOVER, SURFACE_INPUT, BORDER_SUBTLE,
    ACCENT_BLUE, ACCENT_BLUE_HOVER, ACCENT_ORANGE, ACCENT_ORANGE_HOVER,
    ACCENT_GREEN, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED
)
from core.image_processor import ImageProcessor, DitherAlgorithm, ScaleMode, BackgroundFill
from core.code_generator import OutputFormat, CodeGenerator
from core.ai_sprite_generator import AISpriteGenerator, AI_STYLES
from ui.ai_settings_dialog import AISettingsDialog


class ControlPanel(ctk.CTkScrollableFrame):
    """Left scrollable sidebar with categorized parameter cards."""

    def __init__(self, master, on_change_callback: Callable[[], None], **kwargs):
        super().__init__(
            master,
            fg_color="transparent",
            scrollbar_button_color="#1E293B",
            scrollbar_button_hover_color="#334155",
            **kwargs
        )
        self.on_change = on_change_callback

        # State
        self.loaded_image_paths: List[str] = []
        self.current_image_index: int = 0
        self.original_image: Optional[Image.Image] = None

        self._debounce_timer: Optional[str] = None

        # Default delegate stubs
        self._on_copy_code_clicked = lambda: None
        self._on_save_header_clicked = lambda: None
        self._on_save_pixel_image_clicked = lambda: None
        self.on_ai_generate_request = None

        self._build_cards()

    def _trigger_change(self):
        """Debounced update trigger."""
        if self._debounce_timer is not None:
            self.after_cancel(self._debounce_timer)
        self._debounce_timer = self.after(40, self.on_change)

    # -------------------------------------------------------------------------
    # Card Builder Helper
    # -------------------------------------------------------------------------
    def _create_card(self, title: str, subtitle: Optional[str] = None) -> ctk.CTkFrame:
        """Create a rounded card container."""
        card = ctk.CTkFrame(
            self,
            fg_color=SURFACE_CARD,
            corner_radius=8,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        card.pack(fill="x", padx=10, pady=6)

        header_frame = ctk.CTkFrame(card, fg_color="transparent")
        header_frame.pack(fill="x", padx=12, pady=(10, 6))

        title_lbl = ctk.CTkLabel(
            header_frame,
            text=title,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=TEXT_PRIMARY
        )
        title_lbl.pack(side="left")

        if subtitle:
            sub_lbl = ctk.CTkLabel(
                header_frame,
                text=subtitle,
                font=ctk.CTkFont(family="Segoe UI", size=10),
                text_color=TEXT_MUTED
            )
            sub_lbl.pack(side="right")

        return card

    # -------------------------------------------------------------------------
    # UI Cards
    # -------------------------------------------------------------------------
    def _build_cards(self):
        self._build_file_card()
        self._build_display_card()
        self._build_pixel_art_card()
        self._build_preprocess_card()
        self._build_dither_card()
        self._build_output_card()
        self._build_export_card()

    # 1. File Upload Card
    def _build_file_card(self):
        card = self._create_card("1. Görsel Yükleme", "JPG, PNG, BMP, WEBP")

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 10))

        # Browse Button
        self.btn_browse = ctk.CTkButton(
            content,
            text="📁 Görsel Seç (Dosya Seçici)",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=ACCENT_BLUE,
            hover_color=ACCENT_BLUE_HOVER,
            height=32,
            command=self._on_browse_file
        )
        self.btn_browse.pack(fill="x", pady=(2, 6))

        # Multi-file selector dropdown (hidden if single file)
        self.file_selector = ctk.CTkOptionMenu(
            content,
            values=["Dosya Seçilmedi"],
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="#1E293B",
            button_color="#334155",
            command=self._on_file_select_changed
        )
        self.file_selector.pack(fill="x", pady=(2, 6))

        # File info banner
        self.lbl_file_info = ctk.CTkLabel(
            content,
            text="Henüz görsel yüklenmedi.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=TEXT_MUTED,
            anchor="w",
            justify="left"
        )
        self.lbl_file_info.pack(fill="x", pady=(0, 6))

        # Rotation & Flip Controls Bar
        rot_box = ctk.CTkFrame(content, fg_color="#0E1626", corner_radius=6)
        rot_box.pack(fill="x", pady=(2, 2))

        ctk.CTkLabel(
            rot_box,
            text="Görseli Döndür / Çevir:",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=TEXT_SECONDARY
        ).pack(anchor="w", padx=8, pady=(4, 2))

        btn_row = ctk.CTkFrame(rot_box, fg_color="transparent")
        btn_row.pack(fill="x", padx=6, pady=(0, 6))

        self.btn_rot_ccw = ctk.CTkButton(
            btn_row, text="↶ 90° Sol", width=58, height=26,
            font=ctk.CTkFont(size=10), fg_color="#1E293B", hover_color="#334155",
            command=lambda: self.rotate_current_image(-90)
        )
        self.btn_rot_ccw.pack(side="left", padx=2, fill="x", expand=True)

        self.btn_rot_cw = ctk.CTkButton(
            btn_row, text="↷ 90° Sağ", width=58, height=26,
            font=ctk.CTkFont(size=10), fg_color="#1E293B", hover_color="#334155",
            command=lambda: self.rotate_current_image(90)
        )
        self.btn_rot_cw.pack(side="left", padx=2, fill="x", expand=True)

        self.btn_rot_180 = ctk.CTkButton(
            btn_row, text="↻ 180°", width=50, height=26,
            font=ctk.CTkFont(size=10), fg_color="#1E293B", hover_color="#334155",
            command=lambda: self.rotate_current_image(180)
        )
        self.btn_rot_180.pack(side="left", padx=2, fill="x", expand=True)

        self.btn_flip_h = ctk.CTkButton(
            btn_row, text="⇄ Aynala", width=52, height=26,
            font=ctk.CTkFont(size=10), fg_color="#1E293B", hover_color="#334155",
            command=lambda: self.flip_current_image(True)
        )
        self.btn_flip_h.pack(side="left", padx=2, fill="x", expand=True)

    # 2. Display Presets & Canvas Sizing
    def _build_display_card(self):
        card = self._create_card("2. Ekran & Boyutlandırma", "Presets & Canvas")

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 10))

        # Presets Menu
        lbl_preset = ctk.CTkLabel(content, text="Hazır Ekran Şablonu:", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY)
        lbl_preset.pack(anchor="w", pady=(2, 2))

        self.preset_options = [
            "128x64 (0.96\" OLED)",
            "128x32 (0.91\" OLED)",
            "64x48 (0.66\" OLED)",
            "240x240 (TFT)",
            "Orijinal Boyut",
            "Özel (Custom)"
        ]
        self.preset_menu = ctk.CTkOptionMenu(
            content,
            values=self.preset_options,
            font=ctk.CTkFont(size=11),
            fg_color="#1E293B",
            button_color="#334155",
            command=self._on_preset_selected
        )
        self.preset_menu.set("128x64 (0.96\" OLED)")
        self.preset_menu.pack(fill="x", pady=(0, 6))

        # Custom Dimensions Box
        dim_box = ctk.CTkFrame(content, fg_color="transparent")
        dim_box.pack(fill="x", pady=2)

        # Width
        w_box = ctk.CTkFrame(dim_box, fg_color="transparent")
        w_box.pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkLabel(w_box, text="Genişlik (W):", font=ctk.CTkFont(size=10), text_color=TEXT_MUTED).pack(anchor="w")
        self.entry_width = ctk.CTkEntry(w_box, height=28, font=ctk.CTkFont(size=11), fg_color=SURFACE_INPUT)
        self.entry_width.insert(0, "128")
        self.entry_width.pack(fill="x")
        self.entry_width.bind("<Return>", lambda e: self._on_manual_size_change())
        self.entry_width.bind("<FocusOut>", lambda e: self._on_manual_size_change())

        # Height
        h_box = ctk.CTkFrame(dim_box, fg_color="transparent")
        h_box.pack(side="right", fill="x", expand=True, padx=(4, 0))
        ctk.CTkLabel(h_box, text="Yükseklik (H):", font=ctk.CTkFont(size=10), text_color=TEXT_MUTED).pack(anchor="w")
        self.entry_height = ctk.CTkEntry(h_box, height=28, font=ctk.CTkFont(size=11), fg_color=SURFACE_INPUT)
        self.entry_height.insert(0, "64")
        self.entry_height.pack(fill="x")
        self.entry_height.bind("<Return>", lambda e: self._on_manual_size_change())
        self.entry_height.bind("<FocusOut>", lambda e: self._on_manual_size_change())

        # Scaling Mode
        ctk.CTkLabel(content, text="Ölçekleme Modu:", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(anchor="w", pady=(8, 2))
        self.scale_mode_menu = ctk.CTkSegmentedButton(
            content,
            values=[ScaleMode.FIT, ScaleMode.STRETCH, ScaleMode.CENTER_CROP],
            font=ctk.CTkFont(size=10),
            selected_color=ACCENT_BLUE,
            selected_hover_color=ACCENT_BLUE_HOVER,
            command=lambda v: self._trigger_change()
        )
        self.scale_mode_menu.set(ScaleMode.FIT)
        self.scale_mode_menu.pack(fill="x", pady=(0, 6))

        # Margin Fill Color
        ctk.CTkLabel(content, text="Kenar Dolgu Rengi (Padding):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(anchor="w", pady=(4, 2))
        self.bg_fill_menu = ctk.CTkSegmentedButton(
            content,
            values=[BackgroundFill.BLACK, BackgroundFill.WHITE],
            font=ctk.CTkFont(size=10),
            selected_color="#334155",
            selected_hover_color="#475569",
            command=lambda v: self._trigger_change()
        )
        self.bg_fill_menu.set(BackgroundFill.BLACK)
        self.bg_fill_menu.pack(fill="x")

    # 3. Pixel Art & Game Sprite Engine Card
    def _build_pixel_art_card(self):
        card = self._create_card("3. 🎮 AI Piksel Sanatı & Karakter Motoru", "Retro Sprite")

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 10))

        # ----------------- AI Action Bar -----------------
        ai_action_box = ctk.CTkFrame(content, fg_color="transparent")
        ai_action_box.pack(fill="x", pady=(2, 6))

        self.btn_generate_ai = ctk.CTkButton(
            ai_action_box,
            text="✨ AI Oyun Karakteri Oluştur",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=ACCENT_ORANGE,
            hover_color=ACCENT_ORANGE_HOVER,
            height=34,
            command=self._on_generate_ai_clicked
        )
        self.btn_generate_ai.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.btn_ai_settings = ctk.CTkButton(
            ai_action_box,
            text="⚙️",
            width=36,
            height=34,
            font=ctk.CTkFont(size=14),
            fg_color="#1E293B",
            hover_color="#334155",
            command=self.open_ai_settings
        )
        self.btn_ai_settings.pack(side="right")

        # AI Style Selector
        ctk.CTkLabel(
            content,
            text="AI Karakter Stili:",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_SECONDARY
        ).pack(anchor="w", pady=(2, 2))

        self.menu_ai_style = ctk.CTkOptionMenu(
            content,
            values=list(AI_STYLES.keys()),
            font=ctk.CTkFont(size=11),
            fg_color="#1E293B",
            button_color="#334155"
        )
        self.menu_ai_style.set("1-Bit OLED Sprite (Siyah Zemin)")
        self.menu_ai_style.pack(fill="x", pady=(0, 6))

        # Auto Face Focus Switch
        self.switch_face_crop = ctk.CTkSwitch(
            content,
            text="Yüz Odaklı Otomatik Kırpma (Face Focus)",
            font=ctk.CTkFont(size=11),
            progress_color=ACCENT_BLUE
        )
        self.switch_face_crop.select()  # ON by default
        self.switch_face_crop.pack(anchor="w", pady=(0, 8))

        # Subtle Separator for Manual Filters
        sep = ctk.CTkFrame(content, fg_color=BORDER_SUBTLE, height=1)
        sep.pack(fill="x", pady=(2, 6))

        ctk.CTkLabel(
            content,
            text="Hızlı Filtre & Manuel Ayarlar:",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=TEXT_MUTED
        ).pack(anchor="w", pady=(0, 4))

        # Quick preset buttons row
        preset_box = ctk.CTkFrame(content, fg_color="transparent")
        preset_box.pack(fill="x", pady=(0, 6))

        self.btn_auto_sprite = ctk.CTkButton(
            preset_box,
            text="⚡ Akıllı Filtre Modu",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            fg_color="#1E293B",
            hover_color="#334155",
            height=26,
            command=self.preset_auto_sprite
        )
        self.btn_auto_sprite.pack(side="left", fill="x", expand=True, padx=(0, 3))

        self.btn_gameboy_mode = ctk.CTkButton(
            preset_box,
            text="🕹️ Game Boy Modu",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            fg_color="#1E293B",
            hover_color="#334155",
            height=26,
            command=self.preset_gameboy_sprite
        )
        self.btn_gameboy_mode.pack(side="right", fill="x", expand=True, padx=(3, 0))

        # Pixel Block Size (Chunky retro pixels)
        ctk.CTkLabel(
            content,
            text="Piksel Blok Boyutu (Chunky Pixels):",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_SECONDARY
        ).pack(anchor="w", pady=(2, 2))

        self.seg_block_size = ctk.CTkSegmentedButton(
            content,
            values=["1x (Doğal)", "2x", "3x", "4x", "6x"],
            font=ctk.CTkFont(size=10),
            selected_color=ACCENT_BLUE,
            selected_hover_color=ACCENT_BLUE_HOVER,
            command=lambda v: self._trigger_change()
        )
        self.seg_block_size.set("1x (Doğal)")
        self.seg_block_size.pack(fill="x", pady=(0, 6))

        # Character Outline / Edge Contours Slider
        e_hdr = ctk.CTkFrame(content, fg_color="transparent")
        e_hdr.pack(fill="x", pady=(2, 0))
        ctk.CTkLabel(
            e_hdr,
            text="Karakter Konturu / Siyah Çizgiler:",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_SECONDARY
        ).pack(side="left")
        self.lbl_edge_val = ctk.CTkLabel(
            e_hdr,
            text="0%",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=ACCENT_BLUE
        )
        self.lbl_edge_val.pack(side="right")

        self.slider_edge = ctk.CTkSlider(
            content,
            from_=0.0,
            to=1.0,
            number_of_steps=20,
            button_color=ACCENT_BLUE,
            button_hover_color=ACCENT_BLUE_HOVER,
            command=self._on_edge_slider
        )
        self.slider_edge.set(0.0)
        self.slider_edge.pack(fill="x", pady=(0, 6))

        # Color Posterize / Shading Bands
        ctk.CTkLabel(
            content,
            text="Renk Kademesi (Retro Tonlama):",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_SECONDARY
        ).pack(anchor="w", pady=(2, 2))

        self.seg_posterize = ctk.CTkSegmentedButton(
            content,
            values=["Kapalı", "2 Ton", "4 Ton", "8 Ton"],
            font=ctk.CTkFont(size=10),
            selected_color="#334155",
            selected_hover_color="#475569",
            command=lambda v: self._trigger_change()
        )
        self.seg_posterize.set("Kapalı")
        self.seg_posterize.pack(fill="x", pady=(0, 2))

    # 4. Preprocessing Enhancements
    def _build_preprocess_card(self):
        card = self._create_card("4. Ön İşleme & Filtreler", "Görüntü İyileştirme")

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 10))

        # Brightness Slider
        b_hdr = ctk.CTkFrame(content, fg_color="transparent")
        b_hdr.pack(fill="x", pady=(2, 0))
        ctk.CTkLabel(b_hdr, text="Parlaklık (Brightness):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(side="left")
        self.lbl_brightness_val = ctk.CTkLabel(b_hdr, text="1.00x", font=ctk.CTkFont(family="Consolas", size=11), text_color=ACCENT_BLUE)
        self.lbl_brightness_val.pack(side="right")

        self.slider_brightness = ctk.CTkSlider(
            content, from_=0.0, to=2.5, number_of_steps=50,
            button_color=ACCENT_BLUE, button_hover_color=ACCENT_BLUE_HOVER,
            command=self._on_brightness_slider
        )
        self.slider_brightness.set(1.0)
        self.slider_brightness.pack(fill="x", pady=(0, 4))

        # Contrast Slider
        c_hdr = ctk.CTkFrame(content, fg_color="transparent")
        c_hdr.pack(fill="x", pady=(4, 0))
        ctk.CTkLabel(c_hdr, text="Kontrast (Contrast):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(side="left")
        self.lbl_contrast_val = ctk.CTkLabel(c_hdr, text="1.00x", font=ctk.CTkFont(family="Consolas", size=11), text_color=ACCENT_BLUE)
        self.lbl_contrast_val.pack(side="right")

        self.slider_contrast = ctk.CTkSlider(
            content, from_=0.1, to=3.0, number_of_steps=58,
            button_color=ACCENT_BLUE, button_hover_color=ACCENT_BLUE_HOVER,
            command=self._on_contrast_slider
        )
        self.slider_contrast.set(1.0)
        self.slider_contrast.pack(fill="x", pady=(0, 4))

        # Sharpness Slider
        s_hdr = ctk.CTkFrame(content, fg_color="transparent")
        s_hdr.pack(fill="x", pady=(4, 0))
        ctk.CTkLabel(s_hdr, text="Keskinleştirme (Sharpness):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(side="left")
        self.lbl_sharpness_val = ctk.CTkLabel(s_hdr, text="1.00x", font=ctk.CTkFont(family="Consolas", size=11), text_color=ACCENT_BLUE)
        self.lbl_sharpness_val.pack(side="right")

        self.slider_sharpness = ctk.CTkSlider(
            content, from_=0.0, to=3.0, number_of_steps=60,
            button_color=ACCENT_BLUE, button_hover_color=ACCENT_BLUE_HOVER,
            command=self._on_sharpness_slider
        )
        self.slider_sharpness.set(1.0)
        self.slider_sharpness.pack(fill="x", pady=(0, 8))

        # Reset Filters Button
        self.btn_reset_filters = ctk.CTkButton(
            content,
            text="🔄 Filtreleri Sıfırla (1.0x)",
            height=26,
            font=ctk.CTkFont(size=11),
            fg_color="#1E293B",
            hover_color="#334155",
            command=self.reset_filters
        )
        self.btn_reset_filters.pack(fill="x")

    # 5. Threshold & Dithering Engine
    def _build_dither_card(self):
        card = self._create_card("5. Eşikleme & Dithering", "Pikselleme Algoritmaları")

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 10))

        # Algorithm Menu
        ctk.CTkLabel(content, text="Dönüşüm / Dithering Yöntemi:", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(anchor="w", pady=(2, 2))
        self.algorithm_menu = ctk.CTkOptionMenu(
            content,
            values=[
                DitherAlgorithm.FLOYD_STEINBERG,
                DitherAlgorithm.ATKINSON,
                DitherAlgorithm.BAYER_4X4,
                DitherAlgorithm.SIMPLE
            ],
            font=ctk.CTkFont(size=11),
            fg_color="#1E293B",
            button_color="#334155",
            command=lambda v: self._trigger_change()
        )
        self.algorithm_menu.set(DitherAlgorithm.FLOYD_STEINBERG)
        self.algorithm_menu.pack(fill="x", pady=(0, 6))

        # Threshold Slider
        t_hdr = ctk.CTkFrame(content, fg_color="transparent")
        t_hdr.pack(fill="x", pady=(4, 0))
        ctk.CTkLabel(t_hdr, text="Eşik Değeri (Threshold):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(side="left")
        self.lbl_threshold_val = ctk.CTkLabel(t_hdr, text="128", font=ctk.CTkFont(family="Consolas", size=11, weight="bold"), text_color=ACCENT_ORANGE)
        self.lbl_threshold_val.pack(side="right")

        self.slider_threshold = ctk.CTkSlider(
            content, from_=0, to=255, number_of_steps=255,
            button_color=ACCENT_ORANGE, button_hover_color=ACCENT_ORANGE_HOVER,
            command=self._on_threshold_slider
        )
        self.slider_threshold.set(128)
        self.slider_threshold.pack(fill="x", pady=(0, 6))

        # Invert Colors Switch
        self.switch_invert = ctk.CTkSwitch(
            content,
            text="Renkleri Ters Çevir (Invert B/W)",
            font=ctk.CTkFont(size=11),
            progress_color=ACCENT_ORANGE,
            command=lambda: self._trigger_change()
        )
        self.switch_invert.pack(anchor="w", pady=(4, 2))

    # 6. Output Settings & Hardware
    def _build_output_card(self):
        card = self._create_card("6. Çıktı & Donanım Formatı", "C++ / Arduino")

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 10))

        # Output Format
        ctk.CTkLabel(content, text="Çıktı Formatı (Output Type):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(anchor="w", pady=(2, 2))
        self.output_format_menu = ctk.CTkOptionMenu(
            content,
            values=[
                OutputFormat.MONO_ADAFRUIT,
                OutputFormat.SSD1306_PAGES,
                OutputFormat.RGB565
            ],
            font=ctk.CTkFont(size=11),
            fg_color="#1E293B",
            button_color="#334155",
            command=lambda v: self._trigger_change()
        )
        self.output_format_menu.set(OutputFormat.MONO_ADAFRUIT)
        self.output_format_menu.pack(fill="x", pady=(0, 6))

        # Variable Name
        v_hdr = ctk.CTkFrame(content, fg_color="transparent")
        v_hdr.pack(fill="x", pady=(2, 2))
        ctk.CTkLabel(v_hdr, text="Değişken Adı (VAR NAME):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack(side="left")
        self.lbl_clean_var = ctk.CTkLabel(v_hdr, text="my_bitmap", font=ctk.CTkFont(family="Consolas", size=10), text_color=ACCENT_BLUE)
        self.lbl_clean_var.pack(side="right")

        self.entry_var_name = ctk.CTkEntry(content, height=28, font=ctk.CTkFont(size=11), fg_color=SURFACE_INPUT)
        self.entry_var_name.insert(0, "my_bitmap")
        self.entry_var_name.pack(fill="x", pady=(0, 6))
        self.entry_var_name.bind("<KeyRelease>", self._on_var_name_key)

        # Full Arduino Sketch Toggle
        self.switch_full_sketch = ctk.CTkSwitch(
            content,
            text="Arduino Tam Kod Şablonu (.ino)",
            font=ctk.CTkFont(size=11),
            progress_color=ACCENT_BLUE,
            command=lambda: self._trigger_change()
        )
        self.switch_full_sketch.pack(anchor="w", pady=(4, 2))

    # 7. Export Actions
    def _build_export_card(self):
        card = self._create_card("7. Dışa Aktarma & Kaydetme", "Export Tools")

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 10))

        # Copy Code Button
        self.btn_copy_code = ctk.CTkButton(
            content,
            text="📋 Kodu Kopyala",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#1E293B",
            hover_color="#334155",
            height=32,
            command=self._on_copy_code_clicked
        )
        self.btn_copy_code.pack(fill="x", pady=2)

        # Save .h Header File Button
        self.btn_save_header = ctk.CTkButton(
            content,
            text="💾 Header (.h) Olarak Kaydet",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#1E293B",
            hover_color="#334155",
            height=32,
            command=self._on_save_header_clicked
        )
        self.btn_save_header.pack(fill="x", pady=2)

        # Download Pixel Image Menu / Button
        self.btn_save_image = ctk.CTkButton(
            content,
            text="🖼️ Piksel Resmini İndir (PNG / JPG)",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=ACCENT_ORANGE,
            hover_color=ACCENT_ORANGE_HOVER,
            height=32,
            command=self._on_save_pixel_image_clicked
        )
        self.btn_save_image.pack(fill="x", pady=2)

    # -------------------------------------------------------------------------
    # Event Handlers & Sliders
    # -------------------------------------------------------------------------
    def _on_brightness_slider(self, val):
        self.lbl_brightness_val.configure(text=f"{val:.2f}x")
        self._trigger_change()

    def _on_contrast_slider(self, val):
        self.lbl_contrast_val.configure(text=f"{val:.2f}x")
        self._trigger_change()

    def _on_sharpness_slider(self, val):
        self.lbl_sharpness_val.configure(text=f"{val:.2f}x")
        self._trigger_change()

    def _on_threshold_slider(self, val):
        self.lbl_threshold_val.configure(text=str(int(val)))
        self._trigger_change()

    def _on_edge_slider(self, val):
        self.lbl_edge_val.configure(text=f"{int(val * 100)}%")
        self._trigger_change()

    def preset_auto_sprite(self):
        """Automatically converts real photo/illustration into an 8-bit/16-bit video game character!"""
        self.seg_block_size.set("2x")
        self.slider_edge.set(0.60)
        self.lbl_edge_val.configure(text="60%")
        self.seg_posterize.set("4 Ton")
        self.slider_contrast.set(1.4)
        self.lbl_contrast_val.configure(text="1.40x")
        self.slider_sharpness.set(2.0)
        self.lbl_sharpness_val.configure(text="2.00x")
        self.slider_threshold.set(130)
        self.lbl_threshold_val.configure(text="130")
        self.algorithm_menu.set(DitherAlgorithm.FLOYD_STEINBERG)
        self._trigger_change()

    def preset_gameboy_sprite(self):
        """Retro Game Boy style chunky pixel art."""
        self.seg_block_size.set("3x")
        self.slider_edge.set(0.75)
        self.lbl_edge_val.configure(text="75%")
        self.seg_posterize.set("2 Ton")
        self.slider_contrast.set(1.6)
        self.lbl_contrast_val.configure(text="1.60x")
        self.slider_sharpness.set(2.2)
        self.lbl_sharpness_val.configure(text="2.20x")
        self.slider_threshold.set(125)
        self.lbl_threshold_val.configure(text="125")
        self.algorithm_menu.set(DitherAlgorithm.BAYER_4X4)
        self._trigger_change()

    def _on_generate_ai_clicked(self):
        """Called when user clicks '✨ AI Oyun Karakteri Oluştur'."""
        if self.original_image is None:
            messagebox.showwarning("Uyarı", "Lütfen önce sol üstten bir fotoğraf yükleyin.")
            return

        style_name = self.menu_ai_style.get()
        auto_face = bool(self.switch_face_crop.get())

        if self.on_ai_generate_request:
            self.on_ai_generate_request(style_name, auto_face)

    def open_ai_settings(self):
        """Opens modal dialog to configure AI providers and API keys."""
        AISettingsDialog(self.winfo_toplevel(), on_save_callback=self._on_ai_settings_saved)

    def _on_ai_settings_saved(self, config):
        pass

    def set_ai_generating_state(self, is_generating: bool):
        """Toggles loading state and disables button during generation."""
        if is_generating:
            self.btn_generate_ai.configure(
                text="⏳ AI Çiziyor (Lütfen Bekleyin)...",
                state="disabled",
                fg_color="#334155"
            )
        else:
            self.btn_generate_ai.configure(
                text="✨ AI Oyun Karakteri Oluştur",
                state="normal",
                fg_color=ACCENT_ORANGE
            )

    def reset_filters(self):
        self.slider_brightness.set(1.0)
        self.lbl_brightness_val.configure(text="1.00x")
        self.slider_contrast.set(1.0)
        self.lbl_contrast_val.configure(text="1.00x")
        self.slider_sharpness.set(1.0)
        self.lbl_sharpness_val.configure(text="1.00x")
        self._trigger_change()

    def _on_var_name_key(self, event):
        raw = self.entry_var_name.get()
        sanitized = CodeGenerator.sanitize_var_name(raw)
        self.lbl_clean_var.configure(text=sanitized)
        self._trigger_change()

    def _on_preset_selected(self, choice: str):
        if "128x64" in choice:
            self._set_dimensions(128, 64)
        elif "128x32" in choice:
            self._set_dimensions(128, 32)
        elif "64x48" in choice:
            self._set_dimensions(64, 48)
        elif "240x240" in choice:
            self._set_dimensions(240, 240)
        elif "Orijinal Boyut" in choice:
            if self.original_image is not None:
                w, h = self.original_image.size
                self._set_dimensions(w, h)
        self._trigger_change()

    def _set_dimensions(self, w: int, h: int):
        self.entry_width.delete(0, "end")
        self.entry_width.insert(0, str(w))
        self.entry_height.delete(0, "end")
        self.entry_height.insert(0, str(h))

    def _on_manual_size_change(self):
        self.preset_menu.set("Özel (Custom)")
        self._trigger_change()

    # -------------------------------------------------------------------------
    # File Loading
    # -------------------------------------------------------------------------
    def _on_browse_file(self):
        filetypes = [
            ("Görsel Dosyaları", "*.png *.jpg *.jpeg *.bmp *.webp"),
            ("Tüm Dosyalar", "*.*")
        ]
        paths = filedialog.askopenfilenames(title="Görsel Seçin (Birden Fazla Seçilebilir)", filetypes=filetypes)
        if paths:
            self.load_images_from_paths(list(paths))

    def load_images_from_paths(self, paths: List[str]):
        if not paths:
            return
        self.loaded_image_paths = paths
        self.current_image_index = 0

        # Update selector dropdown
        options = [f"{i+1}. {os.path.basename(p)}" for i, p in enumerate(paths)]
        self.file_selector.configure(values=options)
        self.file_selector.set(options[0])

        self._load_current_image()

    def _on_file_select_changed(self, choice: str):
        try:
            idx = int(choice.split(".")[0]) - 1
            if 0 <= idx < len(self.loaded_image_paths):
                self.current_image_index = idx
                self._load_current_image()
        except (ValueError, IndexError):
            pass

    def _load_current_image(self):
        if not self.loaded_image_paths:
            return
        path = self.loaded_image_paths[self.current_image_index]
        try:
            img = Image.open(path)
            self.original_image = img
            w, h = img.size
            size_kb = os.path.getsize(path) / 1024.0
            base_name = os.path.basename(path)
            self.lbl_file_info.configure(
                text=f"📁 {base_name}\n📐 {w}x{h} px | {img.format} | {size_kb:.1f} KB"
            )

            # Auto suggest variable name from filename
            name_stem = os.path.splitext(base_name)[0]
            clean_stem = CodeGenerator.sanitize_var_name(name_stem)
            self.entry_var_name.delete(0, "end")
            self.entry_var_name.insert(0, clean_stem)
            self.lbl_clean_var.configure(text=clean_stem)

            # If "Orijinal Boyut" preset is active, update dimensions
            if "Orijinal Boyut" in self.preset_menu.get():
                self._set_dimensions(w, h)

            self._trigger_change()
        except Exception as e:
            messagebox.showerror("Görsel Yükleme Hatası", f"Görsel açılamadı:\n{e}")

    def rotate_current_image(self, angle: int):
        """Rotate loaded source image (90, -90, 180 degrees)."""
        if self.original_image is None:
            return
        self.original_image = ImageProcessor.rotate_image(self.original_image, angle)
        w, h = self.original_image.size
        if "Orijinal Boyut" in self.preset_menu.get():
            self._set_dimensions(w, h)
        self._update_file_info_text()
        self._trigger_change()

    def flip_current_image(self, horizontal: bool = True):
        """Flip loaded source image horizontally or vertically."""
        if self.original_image is None:
            return
        self.original_image = ImageProcessor.flip_image(self.original_image, horizontal)
        self._trigger_change()

    def _update_file_info_text(self):
        """Update file resolution and info banner."""
        if self.original_image is None:
            return
        w, h = self.original_image.size
        name = "Görsel"
        if self.loaded_image_paths and self.current_image_index < len(self.loaded_image_paths):
            name = os.path.basename(self.loaded_image_paths[self.current_image_index])
        self.lbl_file_info.configure(
            text=f"📁 {name}\n📐 {w}x{h} px | {self.original_image.format or 'RGB'}"
        )

    # -------------------------------------------------------------------------
    # Getters for Pipeline
    # -------------------------------------------------------------------------
    def get_target_size(self) -> (int, int):
        try:
            w = max(1, int(self.entry_width.get().strip()))
            h = max(1, int(self.entry_height.get().strip()))
            return w, h
        except ValueError:
            return 128, 64

    def get_scale_mode(self) -> str:
        return self.scale_mode_menu.get()

    def get_bg_fill(self) -> str:
        return self.bg_fill_menu.get()

    def get_pixel_art_settings(self) -> (int, float, int):
        bs_str = self.seg_block_size.get()
        if "2x" in bs_str:
            block_size = 2
        elif "3x" in bs_str:
            block_size = 3
        elif "4x" in bs_str:
            block_size = 4
        elif "6x" in bs_str:
            block_size = 6
        else:
            block_size = 1

        edge_val = float(self.slider_edge.get())

        post_str = self.seg_posterize.get()
        if "2 Ton" in post_str:
            post_levels = 2
        elif "4 Ton" in post_str:
            post_levels = 4
        elif "8 Ton" in post_str:
            post_levels = 8
        else:
            post_levels = 0

        return block_size, edge_val, post_levels

    def get_enhancements(self) -> (float, float, float):
        return (
            self.slider_brightness.get(),
            self.slider_contrast.get(),
            self.slider_sharpness.get()
        )

    def get_dither_settings(self) -> (str, int, bool):
        return (
            self.algorithm_menu.get(),
            int(self.slider_threshold.get()),
            bool(self.switch_invert.get())
        )

    def get_output_settings(self) -> (str, str, bool):
        return (
            self.output_format_menu.get(),
            self.entry_var_name.get().strip(),
            bool(self.switch_full_sketch.get())
        )

    # -------------------------------------------------------------------------
    # Export Actions Callbacks (set by master/controller)
    # -------------------------------------------------------------------------
    def set_export_handlers(self, on_copy: Callable, on_save_header: Callable, on_save_image: Callable):
        self._on_copy_code_clicked = on_copy
        self._on_save_header_clicked = on_save_header
        self._on_save_pixel_image_clicked = on_save_image

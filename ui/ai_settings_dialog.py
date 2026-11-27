"""
ui/ai_settings_dialog.py
AI Configuration Modal Dialog for Pix2Byte.
Allows user to select provider (OpenAI, Gemini, Replicate, Local),
enter and save API keys to config.json, and inspect GPU availability.
"""

import os
import tkinter as tk
import customtkinter as ctk
from typing import Optional, Callable
from ui.theme import (
    BG_DARK, SURFACE_CARD, SURFACE_INPUT, BORDER_SUBTLE,
    ACCENT_BLUE, ACCENT_BLUE_HOVER, ACCENT_ORANGE, ACCENT_ORANGE_HOVER,
    ACCENT_GREEN, ACCENT_RED, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED
)
from core.ai_sprite_generator import AISpriteGenerator


class AISettingsDialog(ctk.CTkToplevel):
    """Modal window for configuring AI Providers and API Keys."""

    def __init__(self, parent, on_save_callback: Optional[Callable] = None):
        super().__init__(parent)

        self.on_save = on_save_callback
        self.config = AISpriteGenerator.load_config()

        # Window Setup
        self.title("Pix2Byte — Yapay Zeka (AI) Ayarları")
        self.geometry("540x560")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)

        # Center on parent
        self.transient(parent)
        self.after(50, self._center_window, parent)

        # Build UI
        self._build_ui()

        # Make modal
        self.grab_set()

    def _center_window(self, parent):
        try:
            px = parent.winfo_x()
            py = parent.winfo_y()
            pw = parent.winfo_width()
            ph = parent.winfo_height()
            w, h = 540, 510
            x = max(50, px + (pw - w) // 2)
            y = max(50, py + (ph - h) // 2)
            self.geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            pass

    def _build_ui(self):
        # Header Container
        header = ctk.CTkFrame(self, fg_color=SURFACE_CARD, corner_radius=0, height=58)
        header.pack(fill="x")
        header.pack_propagate(False)

        h_inner = ctk.CTkFrame(header, fg_color="transparent")
        h_inner.pack(fill="both", expand=True, padx=20, pady=10)

        ctk.CTkLabel(
            h_inner,
            text="✨ Yapay Zeka (AI) Motoru Yapılandırması",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=TEXT_PRIMARY
        ).pack(side="left")

        # Main Body (Scrollable or Frame)
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)

        # Provider Selector
        ctk.CTkLabel(
            body,
            text="AI Sağlayıcısı Seçin:",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=TEXT_SECONDARY
        ).pack(anchor="w", pady=(0, 4))

        self.provider_seg = ctk.CTkSegmentedButton(
            body,
            values=["OpenAI", "Google Gemini", "Replicate", "Yerel Model"],
            font=ctk.CTkFont(size=11),
            selected_color=ACCENT_BLUE,
            selected_hover_color=ACCENT_BLUE_HOVER,
            command=self._on_provider_changed
        )
        current_prov = self.config.get("provider", "openai")
        prov_map = {
            "openai": "OpenAI",
            "gemini": "Google Gemini",
            "replicate": "Replicate",
            "local": "Yerel Model"
        }
        self.provider_seg.set(prov_map.get(current_prov, "OpenAI"))
        self.provider_seg.pack(fill="x", pady=(0, 14))

        # API Key Inputs Container
        self.keys_card = ctk.CTkFrame(body, fg_color=SURFACE_CARD, corner_radius=8, border_width=1, border_color=BORDER_SUBTLE)
        self.keys_card.pack(fill="x", pady=(0, 12))

        # OpenAI Key
        self.lbl_openai = ctk.CTkLabel(self.keys_card, text="OpenAI API Anahtarı (sk-...):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY)
        self.lbl_openai.pack(anchor="w", padx=14, pady=(12, 2))
        self.entry_openai = ctk.CTkEntry(self.keys_card, show="●", height=30, fg_color=SURFACE_INPUT)
        self.entry_openai.insert(0, self.config.get("openai_api_key", ""))
        self.entry_openai.pack(fill="x", padx=14, pady=(0, 8))

        # Gemini Key
        self.lbl_gemini = ctk.CTkLabel(self.keys_card, text="Google Gemini API Anahtarı (AIza...):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY)
        self.lbl_gemini.pack(anchor="w", padx=14, pady=(4, 2))
        self.entry_gemini = ctk.CTkEntry(self.keys_card, show="●", height=30, fg_color=SURFACE_INPUT)
        self.entry_gemini.insert(0, self.config.get("gemini_api_key", ""))
        self.entry_gemini.pack(fill="x", padx=14, pady=(0, 8))

        # Replicate Token
        self.lbl_replicate = ctk.CTkLabel(self.keys_card, text="Replicate API Token (r8_...):", font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY)
        self.lbl_replicate.pack(anchor="w", padx=14, pady=(4, 2))
        self.entry_replicate = ctk.CTkEntry(self.keys_card, show="●", height=30, fg_color=SURFACE_INPUT)
        self.entry_replicate.insert(0, self.config.get("replicate_api_token", ""))
        self.entry_replicate.pack(fill="x", padx=14, pady=(0, 8))

        # Show / Hide Keys Checkbox
        self.show_keys_var = tk.BooleanVar(value=False)
        self.chk_show = ctk.CTkCheckBox(
            self.keys_card,
            text="Anahtarları Açık Göster",
            font=ctk.CTkFont(size=11),
            variable=self.show_keys_var,
            command=self._toggle_show_keys
        )
        self.chk_show.pack(anchor="w", padx=14, pady=(0, 12))

        # Hardware & Local Status Banner
        has_gpu, gpu_msg = AISpriteGenerator.check_local_model_support()
        status_box = ctk.CTkFrame(body, fg_color="#0F172A", corner_radius=6, border_width=1, border_color="#1E293B")
        status_box.pack(fill="x", pady=(0, 10))

        status_icon = "🟢" if has_gpu else "ℹ️"
        ctk.CTkLabel(
            status_box,
            text=f"{status_icon} Donanım / GPU Durumu:\n{gpu_msg}",
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color=TEXT_SECONDARY,
            justify="left",
            anchor="w"
        ).pack(fill="x", padx=12, pady=6)

        # Pro-Tip Box
        tip_box = ctk.CTkFrame(body, fg_color="#131B2E", corner_radius=6, border_width=1, border_color="#0284C7")
        tip_box.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            tip_box,
            text="💡 Öneri: 2. örnekteki gibi pürüzsüz, sevimli chibi anime çizgileri için\n"
                 "OpenAI veya Google Gemini API anahtarınızı girmeniz önerilir.\n"
                 "(Gemini için aistudio.google.com adresinden ücretsiz anahtar alabilirsiniz).",
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color="#38BDF8",
            justify="left",
            anchor="w"
        ).pack(fill="x", padx=12, pady=6)

        # Action Buttons
        btn_box = ctk.CTkFrame(body, fg_color="transparent")
        btn_box.pack(fill="x", pady=(4, 0))

        self.btn_save = ctk.CTkButton(
            btn_box,
            text="💾 Ayarları Kaydet",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=ACCENT_BLUE,
            hover_color=ACCENT_BLUE_HOVER,
            height=34,
            command=self._on_save_clicked
        )
        self.btn_save.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_cancel = ctk.CTkButton(
            btn_box,
            text="Kapat",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color="#1E293B",
            hover_color="#334155",
            width=90,
            height=34,
            command=self.destroy
        )
        self.btn_cancel.pack(side="right", padx=(6, 0))

    def _toggle_show_keys(self):
        show_char = "" if self.show_keys_var.get() else "●"
        self.entry_openai.configure(show=show_char)
        self.entry_gemini.configure(show=show_char)
        self.entry_replicate.configure(show=show_char)

    def _on_provider_changed(self, choice: str):
        if choice == "Yerel Model":
            has_gpu, _ = AISpriteGenerator.check_local_model_support()
            if not has_gpu:
                # Inform user and guide
                pass

    def _on_save_clicked(self):
        inv_map = {
            "OpenAI": "openai",
            "Google Gemini": "gemini",
            "Replicate": "replicate",
            "Yerel Model": "local"
        }
        selected = self.provider_seg.get()
        self.config["provider"] = inv_map.get(selected, "openai")
        self.config["openai_api_key"] = self.entry_openai.get().strip()
        self.config["gemini_api_key"] = self.entry_gemini.get().strip()
        self.config["replicate_api_token"] = self.entry_replicate.get().strip()

        AISpriteGenerator.save_config(self.config)

        if self.on_save:
            self.on_save(self.config)

        self.destroy()

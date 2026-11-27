"""
main.py
Pix2Byte - OLED & Embedded Bitmap Dönüştürücü
Application Entry Point and Controller.
"""

import sys
import os
import math
import threading
from typing import Optional
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ui.theme import (
    BG_DARK, SURFACE_CARD, ACCENT_BLUE, ACCENT_ORANGE,
    ACCENT_GREEN, TEXT_PRIMARY, TEXT_MUTED
)
from ui.header import HeaderFrame
from ui.control_panel import ControlPanel
from ui.preview_panel import PreviewPanel
from core.image_processor import ImageProcessor
from core.code_generator import CodeGenerator, OutputFormat
from core.ai_sprite_generator import AISpriteGenerator, AI_STYLES


class Pix2ByteApp(ctk.CTk):
    """Main Application Window & State Controller."""

    def __init__(self):
        super().__init__()

        # Appearance & Window Configuration
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.title("Pix2Byte — OLED & Embedded Bitmap Dönüştürücü")
        self.geometry("1340x860")
        self.minsize(1080, 680)
        self.configure(fg_color=BG_DARK)

        # Set Window Icon
        ico_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "pix2byte.ico")
        if os.path.exists(ico_path):
            try:
                self.iconbitmap(ico_path)
            except Exception:
                pass

        # Current Pipeline State
        self.current_mask: Optional[np.ndarray] = None
        self.current_enhanced_rgb: Optional[Image.Image] = None
        self.current_bw_img: Optional[Image.Image] = None
        self.current_code_text: str = ""
        self.current_byte_count: int = 0

        # Build UI layout
        self._build_layout()

        # Setup export action delegates
        self.control_panel.set_export_handlers(
            on_copy=self.export_copy_code,
            on_save_header=self.export_save_header,
            on_save_image=self.export_save_pixel_image
        )

        # Connect AI generation delegate
        self.control_panel.on_ai_generate_request = self.start_ai_generation

        # Load initial demo graphic so the app starts with a live preview
        self._load_initial_demo_image()

    def _build_layout(self):
        # 1. Top Header
        self.header = HeaderFrame(self)
        self.header.pack(fill="x", side="top")

        # 2. Main Two-Column Container
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=10, pady=(10, 10))

        # Left Column: Scrollable Control Panel (width ~400px)
        self.left_col = ctk.CTkFrame(
            self.main_container,
            width=390,
            fg_color="transparent"
        )
        self.left_col.pack(side="left", fill="y", padx=(0, 6))
        self.left_col.pack_propagate(False)

        self.control_panel = ControlPanel(
            self.left_col,
            on_change_callback=self.run_pipeline
        )
        self.control_panel.pack(fill="both", expand=True)

        # Right Column: Tabbed Preview Workspace
        self.right_col = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.right_col.pack(side="right", fill="both", expand=True, padx=(6, 0))

        self.preview_panel = PreviewPanel(self.right_col)
        self.preview_panel.pack(fill="both", expand=True)

    def _load_initial_demo_image(self):
        """Creates an attractive built-in demo graphic on first launch."""
        w, h = 128, 64
        demo = Image.new("RGB", (w, h), (11, 15, 25))
        draw = ImageDraw.Draw(demo)

        # Draw a retro IC chip icon with glowing traces
        draw.rectangle([6, 6, w - 7, h - 7], outline=(14, 165, 233), width=2)
        draw.rectangle([14, 14, w - 15, h - 15], outline=(249, 115, 22), width=1)

        # Chip pins
        for x in range(24, w - 24, 10):
            draw.line([(x, 0), (x, 6)], fill=(200, 200, 200), width=2)
            draw.line([(x, h - 7), (x, h - 1)], fill=(200, 200, 200), width=2)

        # Centered text simulation
        draw.text((w // 2 - 34, h // 2 - 12), "PIX 2 BYTE", fill=(255, 255, 255))
        draw.text((w // 2 - 30, h // 2 + 2), "READY v1.0", fill=(14, 165, 233))

        self.control_panel.original_image = demo
        self.control_panel.lbl_file_info.configure(
            text="★ Demo Grafik Yüklendi\n📐 128x64 px | Hazır Şablon"
        )
        self.run_pipeline()

    # -------------------------------------------------------------------------
    # Core Image Processing Pipeline Execution
    # -------------------------------------------------------------------------
    def run_pipeline(self):
        """Processes current image with control panel parameters and updates previews."""
        src_image = self.control_panel.original_image
        if src_image is None:
            return

        try:
            target_size = self.control_panel.get_target_size()
            scale_mode = self.control_panel.get_scale_mode()
            bg_fill = self.control_panel.get_bg_fill()
            pixel_block_size, edge_strength, posterize_levels = self.control_panel.get_pixel_art_settings()
            brightness, contrast, sharpness = self.control_panel.get_enhancements()
            algorithm, threshold, invert = self.control_panel.get_dither_settings()
            output_format, var_name, full_sketch = self.control_panel.get_output_settings()

            # Execute ImageProcessor
            mask, enhanced_rgb, bw_img = ImageProcessor.process(
                image=src_image,
                target_size=target_size,
                scale_mode=scale_mode,
                bg_fill=bg_fill,
                brightness=brightness,
                contrast=contrast,
                sharpness=sharpness,
                pixel_block_size=pixel_block_size,
                edge_strength=edge_strength,
                posterize_levels=posterize_levels,
                algorithm=algorithm,
                threshold=threshold,
                invert=invert
            )

            # Store pipeline state
            self.current_mask = mask
            self.current_enhanced_rgb = enhanced_rgb
            self.current_bw_img = bw_img

            # Generate C++ Code
            code_text, byte_count = CodeGenerator.generate_cpp_code(
                mask=mask,
                rgb_image=enhanced_rgb,
                output_format=output_format,
                var_name=var_name,
                full_sketch=full_sketch
            )
            self.current_code_text = code_text
            self.current_byte_count = byte_count

            # Update previews (left canvas gets true source image, right gets simulated OLED)
            is_rgb = (output_format == OutputFormat.RGB565)
            self.preview_panel.update_image_to_byte_views(
                orig_img=src_image,
                mask=mask,
                code_text=code_text,
                byte_count=byte_count,
                is_rgb=is_rgb,
                rgb_img=enhanced_rgb
            )

            # Update Header statistics
            tw, th = target_size
            self.header.update_stats(f"Ekran: {tw}x{th} px | {byte_count} Bytes | {output_format.split()[0]}")
            self.header.update_status("Canlı Önizleme Güncellendi", ACCENT_GREEN)

        except Exception as e:
            self.header.update_status(f"Hata: {str(e)[:30]}", "#EF4444")
            print(f"Pipeline error: {e}", file=sys.stderr)

    # -------------------------------------------------------------------------
    # Export Actions
    # -------------------------------------------------------------------------
    def export_copy_code(self):
        """Copies generated C++ code to clipboard with visual feedback."""
        if not self.current_code_text:
            return

        self.clipboard_clear()
        self.clipboard_append(self.current_code_text)

        btn = self.control_panel.btn_copy_code
        btn.configure(text="✓ Kopyalandı!", fg_color=ACCENT_GREEN)
        self.header.update_status("Kod Panoya Kopyalandı!", ACCENT_GREEN)
        self.after(1600, lambda: btn.configure(text="📋 Kodu Kopyala", fg_color="#1E293B"))

    def export_save_header(self):
        """Saves generated code as .h or .ino file."""
        if not self.current_code_text:
            messagebox.showwarning("Uyarı", "Dışa aktarılacak kod bulunamadı.")
            return

        is_sketch = bool(self.control_panel.switch_full_sketch.get())
        default_ext = ".ino" if is_sketch else ".h"
        file_desc = "Arduino Taslağı (*.ino)" if is_sketch else "C/C++ Header (*.h)"

        var_name = CodeGenerator.sanitize_var_name(self.control_panel.entry_var_name.get())
        initial_file = f"{var_name}{default_ext}"

        file_path = filedialog.asksaveasfilename(
            title="Kodu Dosya Olarak Kaydet",
            initialfile=initial_file,
            defaultextension=default_ext,
            filetypes=[(file_desc, f"*{default_ext}"), ("Tüm Dosyalar", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(self.current_code_text)
                messagebox.showinfo("Başarılı", f"Dosya başarıyla kaydedildi:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Kayıt Hatası", f"Dosya kaydedilemedi:\n{e}")

    def export_save_pixel_image(self):
        """Exports processed bitmap as JPG or PNG (original or scaled pixel art)."""
        output_format = self.control_panel.output_format_menu.get()
        if output_format == OutputFormat.RGB565 and self.current_enhanced_rgb is not None:
            img_to_save = self.current_enhanced_rgb
        else:
            img_to_save = self.current_bw_img

        if img_to_save is None:
            messagebox.showwarning("Uyarı", "Kaydedilecek piksel görüntüsü yok.")
            return

        file_path = filedialog.asksaveasfilename(
            title="Piksel Resmini Kaydet",
            defaultextension=".png",
            filetypes=[("PNG Görseli (*.png)", "*.png"), ("JPEG Görseli (*.jpg)", "*.jpg")]
        )
        if not file_path:
            return

        # Prompt resolution choice
        choice = messagebox.askyesno(
            "Büyütme Seçeneği",
            "Görsel net piksel sanatı olarak (Image.Resampling.NEAREST ile 8x büyütülmüş) kaydedilsin mi?\n\n"
            "'Evet' : 8x Net Piksel Sanatı Çıktısı\n'Hayır' : 1x Orijinal Ekran Piksel Boyutu"
        )
        try:
            if choice:
                w, h = img_to_save.size
                scaled = img_to_save.resize((w * 8, h * 8), Image.Resampling.NEAREST)
                scaled.save(file_path)
            else:
                img_to_save.save(file_path)
            messagebox.showinfo("Başarılı", f"Piksel görüntüsü başarıyla kaydedildi:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Kayıt Hatası", f"Görüntü kaydedilemedi:\n{e}")

    # -------------------------------------------------------------------------
    # AI Sprite Generation Workflow (Multithreaded Background Execution)
    # -------------------------------------------------------------------------
    def start_ai_generation(self, style_name: str, auto_face_crop: bool):
        """Initiates AI Generation in a background thread to keep GUI responsive."""
        src_image = self.control_panel.original_image
        if src_image is None:
            return

        target_size = self.control_panel.get_target_size()
        self.control_panel.set_ai_generating_state(True)
        self.header.update_status("AI Oyun Karakteri Çiziliyor...", ACCENT_ORANGE)

        # Launch worker thread
        worker = threading.Thread(
            target=self._worker_ai_generate,
            args=(src_image, target_size, style_name, auto_face_crop),
            daemon=True
        )
        worker.start()

    def _worker_ai_generate(self, src_image, target_size, style_name, auto_face_crop):
        try:
            clean_img, mask, status_msg = AISpriteGenerator.generate_ai_sprite(
                source_image=src_image,
                target_size=target_size,
                style_name=style_name,
                auto_face_crop=auto_face_crop
            )
            # Schedule GUI update on main thread
            self.after(0, lambda: self._on_ai_generation_completed(clean_img, mask, status_msg))
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._on_ai_generation_failed(err_msg))

    def _on_ai_generation_completed(self, clean_img: Image.Image, mask: np.ndarray, status_msg: str):
        # Update original image to the newly generated AI sprite
        self.control_panel.original_image = clean_img
        w, h = clean_img.size
        self.control_panel.lbl_file_info.configure(
            text=f"✨ AI Karakter Portresi\n📐 {w}x{h} px | 1-bit OLED Sprite"
        )
        self.control_panel.set_ai_generating_state(False)

        # Re-run pipeline to update previews, PROGMEM arrays, and stats
        self.run_pipeline()
        self.header.update_status("AI Karakteri Hazır! ✓", ACCENT_GREEN)

    def _on_ai_generation_failed(self, error_text: str):
        self.control_panel.set_ai_generating_state(False)
        self.header.update_status("AI Üretim Hatası!", "#EF4444")
        messagebox.showerror("AI Üretim Hatası", f"İşlem tamamlanamadı:\n{error_text}")


def main():
    app = Pix2ByteApp()
    app.mainloop()


if __name__ == "__main__":
    main()

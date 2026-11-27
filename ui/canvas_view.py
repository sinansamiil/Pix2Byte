"""
ui/canvas_view.py
Interactive Hardware Screen Simulation Canvas for Pix2Byte.
Supports:
- OLED Monochromatic simulation (White, Ice Blue, Yellow-Blue dual zone, Matrix Green)
- Full-color RGB preview (for RGB565 TFT)
- Pixel grid rendering
- Pan & Zoom (Mouse wheel, Zoom In/Out, Fit-to-screen, 100%)
- High performance PIL-rendered bitmap caching for instant 60 FPS redraws
"""

import tkinter as tk
import customtkinter as ctk
from typing import Optional, Tuple
import numpy as np
from PIL import Image, ImageTk, ImageDraw

from ui.theme import (
    SURFACE_CARD, SURFACE_INPUT, BORDER_SUBTLE,
    ACCENT_BLUE, ACCENT_ORANGE, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    OLED_THEMES
)


class HardwareCanvasView(ctk.CTkFrame):
    """
    Simulated Hardware Display Canvas with zoom, pan, grid and color themes.
    """

    def __init__(
        self,
        master,
        title: str = "Önizleme",
        is_simulation: bool = True,
        **kwargs
    ):
        super().__init__(
            master,
            fg_color=SURFACE_CARD,
            corner_radius=8,
            border_width=1,
            border_color=BORDER_SUBTLE,
            **kwargs
        )
        self.title_text = title
        self.is_simulation = is_simulation

        # State
        self.mask_data: Optional[np.ndarray] = None
        self.rgb_data: Optional[Image.Image] = None
        self.current_theme_name: str = "Beyaz (White OLED)"
        self.show_grid: bool = True
        self.zoom_scale: float = 1.0
        self.auto_fit: bool = True

        # Pan state
        self.pan_x: float = 0.0
        self.pan_y: float = 0.0
        self._drag_start_x = 0
        self._drag_start_y = 0

        # Cached PhotoImage to prevent GC
        self._photo_image: Optional[ImageTk.PhotoImage] = None

        self._build_ui()

    def _build_ui(self):
        # Header Toolbar
        self.toolbar = ctk.CTkFrame(self, fg_color="transparent", height=36)
        self.toolbar.pack(fill="x", padx=10, pady=(8, 4))

        # Title Label
        self.lbl_title = ctk.CTkLabel(
            self.toolbar,
            text=self.title_text,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=TEXT_PRIMARY
        )
        self.lbl_title.pack(side="left")

        # Dimensions & Zoom Info Label
        self.lbl_info = ctk.CTkLabel(
            self.toolbar,
            text="-",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=TEXT_MUTED
        )
        self.lbl_info.pack(side="left", padx=10)

        # Right side controls: Zoom buttons
        btn_box = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        btn_box.pack(side="right")

        self.btn_fit = ctk.CTkButton(
            btn_box,
            text="Fit",
            width=36,
            height=24,
            font=ctk.CTkFont(size=11),
            fg_color="#1E293B",
            hover_color="#334155",
            command=self.set_fit_mode
        )
        self.btn_fit.pack(side="left", padx=2)

        self.btn_zoom_out = ctk.CTkButton(
            btn_box,
            text="-",
            width=28,
            height=24,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#1E293B",
            hover_color="#334155",
            command=self.zoom_out
        )
        self.btn_zoom_out.pack(side="left", padx=2)

        self.btn_zoom_in = ctk.CTkButton(
            btn_box,
            text="+",
            width=28,
            height=24,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#1E293B",
            hover_color="#334155",
            command=self.zoom_in
        )
        self.btn_zoom_in.pack(side="left", padx=2)

        # Canvas Frame Container
        self.canvas_container = ctk.CTkFrame(
            self,
            fg_color="#05070B",
            corner_radius=6,
            border_width=1,
            border_color="#151C2C"
        )
        self.canvas_container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Tkinter Canvas
        self.canvas = tk.Canvas(
            self.canvas_container,
            bg="#05070B",
            highlightthickness=0,
            bd=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Bindings
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_motion)

    # -------------------------------------------------------------------------
    # Data Setters
    # -------------------------------------------------------------------------
    def set_image(self, img: Image.Image):
        """Set source RGB image directly (for original source canvas)."""
        self.rgb_data = img
        self.mask_data = None
        self._update_info()
        self.render()

    def set_mask(self, mask: np.ndarray, is_rgb: bool = False, rgb_img: Optional[Image.Image] = None):
        """Set pixel mask (H, W) or RGB image for rendering."""
        self.mask_data = mask
        self.rgb_data = rgb_img if is_rgb else None
        self._update_info()
        self.render()

    def set_theme(self, theme_name: str):
        """Change OLED color theme."""
        self.current_theme_name = theme_name
        self.render()

    def set_grid(self, enabled: bool):
        """Toggle pixel grid."""
        self.show_grid = enabled
        self.render()

    def _update_info(self):
        if not self.is_simulation and self.rgb_data is not None:
            w, h = self.rgb_data.size
            zoom_str = f"Fit ({int(self.zoom_scale * 100)}%)" if self.auto_fit else f"{int(self.zoom_scale * 100)}%"
            self.lbl_info.configure(text=f"{w}x{h} px | {zoom_str}")
        elif self.mask_data is not None:
            h, w = self.mask_data.shape
            zoom_str = f"Fit ({int(self.zoom_scale * 100)}%)" if self.auto_fit else f"{int(self.zoom_scale * 100)}%"
            self.lbl_info.configure(text=f"{w}x{h} px | {zoom_str}")
        elif self.rgb_data is not None:
            w, h = self.rgb_data.size
            zoom_str = f"Fit ({int(self.zoom_scale * 100)}%)" if self.auto_fit else f"{int(self.zoom_scale * 100)}%"
            self.lbl_info.configure(text=f"{w}x{h} px | {zoom_str}")
        else:
            self.lbl_info.configure(text="-")

    # -------------------------------------------------------------------------
    # Zoom & Pan Operations
    # -------------------------------------------------------------------------
    def set_fit_mode(self):
        self.auto_fit = True
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.render()

    def zoom_in(self):
        self.auto_fit = False
        self.zoom_scale = min(32.0, self.zoom_scale * 1.3)
        self.render()

    def zoom_out(self):
        self.auto_fit = False
        self.zoom_scale = max(0.2, self.zoom_scale / 1.3)
        self.render()

    def _on_mouse_wheel(self, event):
        self.auto_fit = False
        if event.delta > 0:
            self.zoom_scale = min(32.0, self.zoom_scale * 1.15)
        else:
            self.zoom_scale = max(0.2, self.zoom_scale / 1.15)
        self.render()

    def _on_drag_start(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def _on_drag_motion(self, event):
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self.pan_x += dx
        self.pan_y += dy
        self.auto_fit = False
        self.render()

    def _on_canvas_resize(self, event):
        if self.auto_fit:
            self.render()

    # -------------------------------------------------------------------------
    # High-Performance Rendering Pipeline
    # -------------------------------------------------------------------------
    def render(self):
        """Renders either OLED simulation or original image onto the canvas."""
        c_w = self.canvas.winfo_width()
        c_h = self.canvas.winfo_height()
        if c_w <= 1 or c_h <= 1:
            return

        self.canvas.delete("all")

        # Determine source dimensions
        if not self.is_simulation and self.rgb_data is not None:
            src_w, src_h = self.rgb_data.size
        elif self.mask_data is not None:
            src_h, src_w = self.mask_data.shape
        elif self.rgb_data is not None:
            src_w, src_h = self.rgb_data.size
        else:
            # Draw placeholder when no image is loaded
            self.canvas.create_text(
                c_w // 2, c_h // 2,
                text="Görsel Bekleniyor...",
                fill=TEXT_MUTED,
                font=("Segoe UI", 12)
            )
            return

        # Calculate zoom factor
        if self.auto_fit:
            margin = 24
            scale_x = (c_w - margin) / src_w
            scale_y = (c_h - margin) / src_h
            self.zoom_scale = max(0.1, min(scale_x, scale_y))
            self.pan_x = 0.0
            self.pan_y = 0.0

        scale = self.zoom_scale
        disp_w = max(1, int(round(src_w * scale)))
        disp_h = max(1, int(round(src_h * scale)))

        # ---------------- Simulation Rendering ----------------
        if self.is_simulation:
            rendered_pil = self._render_oled_simulation(disp_w, disp_h, scale)
        else:
            # Original Image view
            if self.rgb_data is not None:
                rendered_pil = self.rgb_data.resize((disp_w, disp_h), Image.Resampling.NEAREST if scale >= 2 else Image.Resampling.BILINEAR)
            else:
                rendered_pil = Image.fromarray((self.mask_data.astype(np.uint8)) * 255).resize((disp_w, disp_h), Image.Resampling.NEAREST)

        # Center on canvas + panning
        center_x = (c_w // 2) + self.pan_x
        center_y = (c_h // 2) + self.pan_y

        # Draw outer subtle display bezel / border
        half_w = disp_w // 2
        half_h = disp_h // 2
        self.canvas.create_rectangle(
            center_x - half_w - 2, center_y - half_h - 2,
            center_x + half_w + 2, center_y + half_h + 2,
            outline="#2A374A", width=1, fill="#020408"
        )

        self._photo_image = ImageTk.PhotoImage(rendered_pil)
        self.canvas.create_image(center_x, center_y, image=self._photo_image)

        self._update_info()

    def _render_oled_simulation(self, disp_w: int, disp_h: int, scale: float) -> Image.Image:
        """Constructs an authentic glowing OLED or TFT pixel representation."""
        theme = OLED_THEMES.get(self.current_theme_name, OLED_THEMES["Beyaz (White OLED)"])
        is_dual = theme.get("dual", False)

        # 1. If RGB color preview
        if self.rgb_data is not None and not is_dual:
            base_img = self.rgb_data.resize((disp_w, disp_h), Image.Resampling.NEAREST)
            if self.show_grid and scale >= 4:
                return self._apply_pixel_grid(base_img, scale, "#000000")
            return base_img

        # 2. Monochromatic OLED simulation
        src_h, src_w = self.mask_data.shape

        if is_dual:
            # Yellow top (rows 0..15), Cyan bottom (rows 16+)
            rgb_arr = np.zeros((src_h, src_w, 3), dtype=np.uint8)

            def hex_to_rgb(hex_code):
                hex_code = hex_code.lstrip('#')
                return tuple(int(hex_code[i:i+2], 16) for i in (0, 2, 4))

            on_top = hex_to_rgb(theme["on_top"])
            off_top = hex_to_rgb(theme["off_top"])
            on_bot = hex_to_rgb(theme["on_bottom"])
            off_bot = hex_to_rgb(theme["off_bottom"])

            split_row = min(16, src_h)

            # Top rows
            top_mask = self.mask_data[:split_row, :]
            rgb_arr[:split_row, :, :] = np.where(top_mask[:, :, None], on_top, off_top)

            # Bottom rows
            if src_h > split_row:
                bot_mask = self.mask_data[split_row:, :]
                rgb_arr[split_row:, :, :] = np.where(bot_mask[:, :, None], on_bot, off_bot)

            sim_img = Image.fromarray(rgb_arr, mode="RGB")
        else:
            # Single color OLED (White, Blue, Green)
            def hex_to_rgb(hex_code):
                hex_code = hex_code.lstrip('#')
                return tuple(int(hex_code[i:i+2], 16) for i in (0, 2, 4))

            on_color = hex_to_rgb(theme["on"])
            off_color = hex_to_rgb(theme["off"])

            rgb_arr = np.where(self.mask_data[:, :, None], on_color, off_color).astype(np.uint8)
            sim_img = Image.fromarray(rgb_arr, mode="RGB")

        # Scale to display dimensions using NEAREST to preserve discrete pixels
        scaled_img = sim_img.resize((disp_w, disp_h), Image.Resampling.NEAREST)

        # Apply pixel grid if zoom is large enough and toggle is on
        if self.show_grid and scale >= 3.0:
            grid_color = "#000000" if not is_dual else "#080B10"
            scaled_img = self._apply_pixel_grid(scaled_img, scale, grid_color)

            # Draw dual-zone divider line if applicable
            if is_dual and src_h > 16:
                draw = ImageDraw.Draw(scaled_img)
                y_div = int(round(16 * scale))
                draw.line([(0, y_div), (disp_w, y_div)], fill="#1E293B", width=max(1, int(scale * 0.4)))

        return scaled_img

    @staticmethod
    def _apply_pixel_grid(img: Image.Image, scale: float, grid_color: str) -> Image.Image:
        """Overlays subtle pixel gaps for physical hardware matrix look."""
        draw = ImageDraw.Draw(img)
        w, h = img.size

        step = scale
        # Vertical grid lines
        x = step
        while x < w:
            draw.line([(int(x), 0), (int(x), h)], fill=grid_color, width=1)
            x += step

        # Horizontal grid lines
        y = step
        while y < h:
            draw.line([(0, int(y)), (w, int(y))], fill=grid_color, width=1)
            y += step

        return img

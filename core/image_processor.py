"""
core/image_processor.py
Pix2Byte image processing engine: Resizing, cropping, enhancements,
thresholding, and advanced dithering algorithms (Floyd-Steinberg, Atkinson, Bayer 4x4).
"""

from typing import Tuple, Optional
import numpy as np
from PIL import Image, ImageEnhance, ImageOps


class DitherAlgorithm:
    SIMPLE = "Simple Threshold"
    FLOYD_STEINBERG = "Floyd-Steinberg Dithering"
    ATKINSON = "Atkinson Dithering"
    BAYER_4X4 = "Bayer 4x4 Ordered Dithering"


class ScaleMode:
    FIT = "Fit / Letterbox"
    STRETCH = "Stretch"
    CENTER_CROP = "Center Crop"


class BackgroundFill:
    BLACK = "BLACK"
    WHITE = "WHITE"


# Standard 4x4 Bayer Dithering Matrix (image2cpp calibrated)
BAYER_MAP_IMAGE2CPP = np.array([
    [ 15, 135,  45, 165],
    [195,  75, 225, 105],
    [ 60, 180,  30, 150],
    [240, 120, 210,  90]
], dtype=np.float32)


class ImageProcessor:
    """Core image processing pipeline for Pix2Byte."""

    @staticmethod
    def rotate_image(image: Image.Image, angle: int) -> Image.Image:
        """
        Rotates PIL Image by angle (90, 180, 270) expanding the canvas if needed.
        """
        if angle == 90:
            return image.transpose(Image.Transpose.ROTATE_270)  # Clockwise 90
        elif angle == -90 or angle == 270:
            return image.transpose(Image.Transpose.ROTATE_90)   # Counter-Clockwise 90
        elif angle == 180:
            return image.transpose(Image.Transpose.ROTATE_180)
        return image

    @staticmethod
    def flip_image(image: Image.Image, horizontal: bool = True) -> Image.Image:
        """Flips PIL Image horizontally or vertically."""
        if horizontal:
            return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        else:
            return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    @staticmethod
    def apply_pixelation(image: Image.Image, block_size: int) -> Image.Image:
        """
        Downsamples image into discrete chunky macro-pixels (retro pixel art look).
        Uses area/bilinear downsample and sharp NEAREST upsample.
        """
        if block_size <= 1:
            return image
        w, h = image.size
        small_w = max(1, w // block_size)
        small_h = max(1, h // block_size)
        small = image.resize((small_w, small_h), Image.Resampling.BILINEAR)
        return small.resize((w, h), Image.Resampling.NEAREST)

    @staticmethod
    def apply_posterize(image: Image.Image, levels: int) -> Image.Image:
        """
        Quantizes continuous color/grayscale tones into discrete game shading bands.
        levels can be 2, 4, 8.
        """
        if levels <= 0 or levels >= 16:
            return image
        # Map levels (2, 4, 8) to bit depth (1, 2, 3 bits per channel)
        bits = 1 if levels <= 2 else (2 if levels <= 4 else 3)
        return ImageOps.posterize(image.convert("RGB"), bits)

    @staticmethod
    def apply_edge_contours(image: Image.Image, edge_strength: float) -> Image.Image:
        """
        Detects character outlines (Sobel gradient) and darkens contours
        to give the bold black outlines seen in video game sprites.
        """
        if edge_strength <= 0.02:
            return image

        gray = np.array(image.convert("L"), dtype=np.float32)
        h, w = gray.shape

        # Fast 2D Sobel gradient in numpy
        gx = np.zeros_like(gray)
        gy = np.zeros_like(gray)
        gx[:, 1:-1] = gray[:, 2:] - gray[:, :-2]
        gy[1:-1, :] = gray[2:, :] - gray[:-2, :]
        edge_mag = np.hypot(gx, gy)

        max_e = np.max(edge_mag)
        if max_e > 1e-4:
            norm_edges = edge_mag / max_e
        else:
            return image

        # Darkening mask for contours
        darken_factor = np.clip(1.0 - (norm_edges * (edge_strength * 1.8)), 0.0, 1.0)

        arr = np.array(image.convert("RGB"), dtype=np.float32)
        arr = arr * darken_factor[:, :, None]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    @staticmethod
    def prepare_base_image(
        image: Image.Image,
        target_size: Tuple[int, int],
        scale_mode: str = ScaleMode.FIT,
        bg_fill: str = BackgroundFill.BLACK
    ) -> Image.Image:
        """
        Resize/crop source image to target_size (width, height) using the chosen scale mode
        and background padding color. Handles transparency cleanly.
        """
        target_w, target_h = target_size
        target_w = max(1, int(target_w))
        target_h = max(1, int(target_h))

        # Handle RGBA/transparency by pasting on solid background
        bg_color = (0, 0, 0) if bg_fill == BackgroundFill.BLACK else (255, 255, 255)
        if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
            canvas = Image.new("RGB", image.size, bg_color)
            if image.mode != "RGBA":
                image = image.convert("RGBA")
            canvas.paste(image, mask=image.split()[-1])
            src = canvas
        else:
            src = image.convert("RGB")

        src_w, src_h = src.size

        if scale_mode == ScaleMode.STRETCH:
            return src.resize((target_w, target_h), Image.Resampling.LANCZOS)

        elif scale_mode == ScaleMode.CENTER_CROP:
            # Scale so that both dimensions cover the target, then crop center
            scale = max(target_w / src_w, target_h / src_h)
            new_w = max(1, int(round(src_w * scale)))
            new_h = max(1, int(round(src_h * scale)))
            scaled = src.resize((new_w, new_h), Image.Resampling.LANCZOS)

            left = (new_w - target_w) // 2
            top = (new_h - target_h) // 2
            right = left + target_w
            bottom = top + target_h
            return scaled.crop((left, top, right, bottom))

        else:  # ScaleMode.FIT / Letterbox (default)
            scale = min(target_w / src_w, target_h / src_h)
            new_w = max(1, int(round(src_w * scale)))
            new_h = max(1, int(round(src_h * scale)))
            scaled = src.resize((new_w, new_h), Image.Resampling.LANCZOS)

            out_img = Image.new("RGB", (target_w, target_h), bg_color)
            offset_x = (target_w - new_w) // 2
            offset_y = (target_h - new_h) // 2
            out_img.paste(scaled, (offset_x, offset_y))
            return out_img

    @staticmethod
    def apply_enhancements(
        image: Image.Image,
        brightness: float = 1.0,
        contrast: float = 1.0,
        sharpness: float = 1.0
    ) -> Image.Image:
        """Apply brightness, contrast and sharpness enhancements."""
        img = image
        if abs(brightness - 1.0) > 1e-4:
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(max(0.0, brightness))

        if abs(contrast - 1.0) > 1e-4:
            enhancer = ImageEnhance.Contrast(img)
            img = enhancer.enhance(max(0.0, contrast))

        if abs(sharpness - 1.0) > 1e-4:
            enhancer = ImageEnhance.Sharpness(img)
            img = enhancer.enhance(max(0.0, sharpness))

        return img

    @staticmethod
    def simple_threshold(gray_arr: np.ndarray, threshold: int) -> np.ndarray:
        """
        Binary cutoff thresholding (exact 1:1 match with image2cpp).
        Values >= threshold become True (white/lit), < threshold become False (black/off).
        """
        return gray_arr >= threshold

    @staticmethod
    def floyd_steinberg_dither(gray_arr: np.ndarray, threshold: int) -> np.ndarray:
        """
        Floyd-Steinberg error diffusion dithering with dynamic threshold control.
        Threshold intuitively darkens or lightens the dithered photograph:
        threshold=128 is neutral, >128 darkens (more black pixels), <128 brightens.
        """
        h, w = gray_arr.shape
        # Dynamic brightness shift based on threshold slider
        shift = (128.0 - float(threshold)) * 1.2
        adjusted = np.clip(gray_arr.astype(np.float32) + shift, 0.0, 255.0)

        # Pad with 1 pixel margin
        buf = np.pad(adjusted, ((0, 1), (1, 1)), mode='edge')
        out = np.zeros((h, w), dtype=bool)

        for y in range(h):
            row_y = y
            row_yp1 = y + 1
            for x in range(w):
                bx = x + 1  # 1-indexed due to horizontal padding
                old_val = buf[row_y, bx]
                new_val = 255.0 if old_val >= 128.0 else 0.0
                err = old_val - new_val
                out[y, x] = (new_val == 255.0)

                # Floyd-Steinberg error diffusion weights:
                # [x+1, y]     += 7/16 * err
                # [x-1, y+1]   += 3/16 * err
                # [x,   y+1]   += 5/16 * err
                # [x+1, y+1]   += 1/16 * err
                buf[row_y, bx + 1]     += err * (7.0 / 16.0)
                buf[row_yp1, bx - 1]   += err * (3.0 / 16.0)
                buf[row_yp1, bx]       += err * (5.0 / 16.0)
                buf[row_yp1, bx + 1]   += err * (1.0 / 16.0)

        return out

    @staticmethod
    def atkinson_dither(gray_arr: np.ndarray, threshold: int) -> np.ndarray:
        """
        Macintosh Atkinson error diffusion dithering with responsive threshold control.
        Diffuses 6/8 of the error across 6 neighboring pixels for high contrast retro details.
        """
        h, w = gray_arr.shape
        shift = (128.0 - float(threshold)) * 1.2
        adjusted = np.clip(gray_arr.astype(np.float32) + shift, 0.0, 255.0)

        buf = np.pad(adjusted, ((0, 2), (2, 2)), mode='edge')
        out = np.zeros((h, w), dtype=bool)
        w_factor = 1.0 / 8.0

        for y in range(h):
            for x in range(w):
                bx = x + 2  # 2-indexed due to horizontal padding
                old_val = buf[y, bx]
                new_val = 255.0 if old_val >= 128.0 else 0.0
                err = old_val - new_val
                out[y, x] = (new_val == 255.0)

                part = err * w_factor
                buf[y, bx + 1]     += part
                buf[y, bx + 2]     += part
                buf[y + 1, bx - 1] += part
                buf[y + 1, bx]     += part
                buf[y + 1, bx + 1] += part
                buf[y + 2, bx]     += part

        return out

    @staticmethod
    def bayer_4x4_dither(gray_arr: np.ndarray, threshold: int) -> np.ndarray:
        """
        Bayer 4x4 ordered dithering calibrated exactly to image2cpp formula.
        map = (pixel + bayerThresholdMap[x%4][y%4]) / 2 >= threshold.
        """
        h, w = gray_arr.shape
        tile_y = (h + 3) // 4
        tile_x = (w + 3) // 4
        tiled_bayer = np.tile(BAYER_MAP_IMAGE2CPP, (tile_y, tile_x))[:h, :w]

        combined = (gray_arr.astype(np.float32) + tiled_bayer) / 2.0
        return combined >= float(threshold)

    @classmethod
    def process(
        cls,
        image: Image.Image,
        target_size: Tuple[int, int],
        scale_mode: str = ScaleMode.FIT,
        bg_fill: str = BackgroundFill.BLACK,
        brightness: float = 1.0,
        contrast: float = 1.0,
        sharpness: float = 1.0,
        pixel_block_size: int = 1,
        edge_strength: float = 0.0,
        posterize_levels: int = 0,
        algorithm: str = DitherAlgorithm.FLOYD_STEINBERG,
        threshold: int = 128,
        invert: bool = False
    ) -> Tuple[np.ndarray, Image.Image, Image.Image]:
        """
        Full pipeline:
        1. Scale & Crop to target_size
        2. Enhance (Brightness, Contrast, Sharpness)
        3. Retro Pixel Art Processing (Edge Outlines, Posterization, Chunky Pixel Block)
        4. Convert to Grayscale
        5. Dither / Threshold to 1-bit binary mask (True = White, False = Black)
        6. Apply color inversion if requested

        Returns:
            - binary_mask: np.ndarray of shape (H, W), dtype bool (True = on/white, False = off/black)
            - enhanced_rgb: PIL.Image of shape (target_w, target_h), Mode RGB
            - bw_image: PIL.Image of shape (target_w, target_h), Mode L (0 or 255)
        """
        # Step 1: Base prep
        base_rgb = cls.prepare_base_image(image, target_size, scale_mode, bg_fill)

        # Step 2: Enhancements
        enhanced_rgb = cls.apply_enhancements(base_rgb, brightness, contrast, sharpness)

        # Step 3: Retro Game Pixel Art Processing
        if edge_strength > 0.01:
            enhanced_rgb = cls.apply_edge_contours(enhanced_rgb, edge_strength)

        if posterize_levels > 0:
            enhanced_rgb = cls.apply_posterize(enhanced_rgb, posterize_levels)

        if pixel_block_size > 1:
            enhanced_rgb = cls.apply_pixelation(enhanced_rgb, pixel_block_size)

        # Step 4: Grayscale conversion
        gray_img = enhanced_rgb.convert("L")
        gray_arr = np.array(gray_img, dtype=np.uint8)

        # Step 5: Dithering / Thresholding
        thresh = max(0, min(255, int(threshold)))
        if algorithm == DitherAlgorithm.SIMPLE:
            mask = cls.simple_threshold(gray_arr, thresh)
        elif algorithm == DitherAlgorithm.FLOYD_STEINBERG:
            mask = cls.floyd_steinberg_dither(gray_arr, thresh)
        elif algorithm == DitherAlgorithm.ATKINSON:
            mask = cls.atkinson_dither(gray_arr, thresh)
        elif algorithm == DitherAlgorithm.BAYER_4X4:
            mask = cls.bayer_4x4_dither(gray_arr, thresh)
        else:
            mask = cls.floyd_steinberg_dither(gray_arr, thresh)

        # Step 5: Invert if requested
        if invert:
            mask = np.logical_not(mask)

        # Produce B&W PIL Image for display and export
        bw_arr = (mask.astype(np.uint8)) * 255
        bw_img = Image.fromarray(bw_arr, mode="L")

        return mask, enhanced_rgb, bw_img

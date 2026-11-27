"""
core/ai_sprite_generator.py
Pix2Byte AI Image-to-Image Pixel Character & Sprite Generator.
Supports:
- Cloud AI APIs: OpenAI (DALL-E / GPT-Image), Google Gemini, Replicate (Flux/ControlNet)
- Local GPU check (PyTorch + Diffusers)
- OpenCV Automated Face Detection & Smart Framing (Haar Cascade)
- Pre-tuned 1-bit OLED Chibi/RPG Game Character Prompts
- High-quality Post-Processing & OLED 1-bit Binarization
- Built-in Local Heuristic Fallback (works offline without API keys)
"""

import os
import json
import base64
import io
from typing import Tuple, Optional, Dict, Any
import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
import cv2
import requests


# Default Configuration Path
CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")


# AI Style Templates
AI_STYLES = {
    "1-Bit OLED Sprite (Siyah Zemin)": {
        "desc": "Saf siyah zemin üzerine beyaz çizgili keskin OLED karakter portresi.",
        "prompt": (
            "Minimalist 1-bit monochrome pixel art anime couple/portrait, styled specifically for a 128x64 retro OLED display. "
            "Pure solid pitch black background (#000000). All characters must be drawn ENTIRELY AS CLEAN CRISP WHITE OUTLINES (#FFFFFF) "
            "with NO solid white filled skin, NO gray gradients, NO background scenery, NO dithering dots. "
            "Cute expressive chibi anime eyes with white sparkle reflections, clean distinct hair outlines, smiling mouth, "
            "sunglasses if present, crisp vector-like pixel art line drawing."
        )
    },
    "Game Boy Karakter Portresi": {
        "desc": "Klasik 4-seviyeli Game Boy el konsolu RPG karakter portresi.",
        "prompt": (
            "Classic retro handheld Game Boy RPG character portrait sprite on pure solid black background (#000000). "
            "Chibi anime style, bold clean white line art contours (#FFFFFF), expressive pixel eyes, "
            "nostalgic 8-bit handheld video game hero portrait, clean sprite geometry, no background clutter."
        )
    },
    "8-Bit RPG Avatarı": {
        "desc": "Klasik JRPG retro avatarı ve dövüşçü ikonu.",
        "prompt": (
            "Retro 16-bit / 8-bit classic JRPG battle avatar portrait on pure solid black background (#000000). "
            "Expressive anime hero eyes, recognizable hairstyle, bold white pixel art contours (#FFFFFF), "
            "clean retro gaming sprite, high contrast silhouette, no messy noise."
        )
    }
}


class AISpriteGenerator:
    """Core AI Sprite Generation Engine."""

    @staticmethod
    def load_config() -> Dict[str, Any]:
        """Loads configuration from config.json."""
        defaults = {
            "provider": "openai",
            "openai_api_key": "",
            "gemini_api_key": "",
            "replicate_api_token": "",
            "selected_style": "1-Bit OLED Sprite (Siyah Zemin)",
            "auto_face_crop": True
        }
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    defaults.update(data)
            except Exception:
                pass
        return defaults

    @staticmethod
    def save_config(config: Dict[str, Any]) -> bool:
        """Saves configuration to config.json."""
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    @staticmethod
    def check_local_model_support() -> Tuple[bool, str]:
        """Checks if local PyTorch / Diffusers with GPU is available."""
        try:
            import torch
            if torch.cuda.is_available():
                gpu_name = torch.cuda.get_device_name(0)
                return True, f"NVIDIA GPU Aktif: {gpu_name}"
            return False, "PyTorch kurulu fakat CUDA GPU bulunamadı (CPU yavaş kalır)."
        except ImportError:
            return False, "PyTorch/Diffusers kurulu değil (Hızlı Bulut API modu önerilir)."

    # -------------------------------------------------------------------------
    # OpenCV Smart Face Detection & Crop
    # -------------------------------------------------------------------------
    @staticmethod
    def detect_and_crop_face(
        image: Image.Image,
        target_size: Tuple[int, int] = (128, 64),
        margin_scale: float = 0.55
    ) -> Image.Image:
        """
        Uses OpenCV Haar Cascade to find the face in the image,
        calculates head/hair margin, and frames it perfectly for OLED aspect ratio.
        If no face is detected, returns clean center crop.
        """
        # Convert PIL to OpenCV BGR
        cv_img = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)

        # Load cascade classifier
        cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        face_cascade = cv2.CascadeClassifier(cascade_path)

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=4,
            minSize=(30, 30)
        )

        h_img, w_img = gray.shape
        target_w, target_h = target_size
        target_aspect = target_w / target_h

        if len(faces) == 0:
            # Fallback to center crop matching target aspect ratio
            current_aspect = w_img / h_img
            if current_aspect > target_aspect:
                new_w = int(h_img * target_aspect)
                x1 = (w_img - new_w) // 2
                return image.crop((x1, 0, x1 + new_w, h_img))
            else:
                new_h = int(w_img / target_aspect)
                y1 = (h_img - new_h) // 2
                return image.crop((0, y1, w_img, y1 + new_h))

        # If multiple faces detected (couple or group), encompass all of them
        if len(faces) > 1:
            min_x = min(f[0] for f in faces)
            min_y = min(f[1] for f in faces)
            max_x = max(f[0] + f[2] for f in faces)
            max_y = max(f[1] + f[3] for f in faces)
            fx = min_x
            fy = min_y
            fw = max_x - min_x
            fh = max_y - min_y
        else:
            # Single face
            fx, fy, fw, fh = faces[0]

        # Center of face(s)
        center_x = fx + fw // 2
        center_y = fy + int(fh * 0.40)  # Position slightly above center to capture hair

        # Determine crop dimensions based on combined face size + margin
        crop_h = int(fh * (1.0 + margin_scale * 1.8))
        crop_w = int(crop_h * target_aspect)

        # Ensure width covers all faces
        if crop_w < int(fw * 1.3):
            crop_w = int(fw * 1.3)
            crop_h = int(crop_w / target_aspect)

        # If crop exceeds image width or height, clamp
        if crop_h > h_img:
            crop_h = h_img
            crop_w = int(crop_h * target_aspect)
        if crop_w > w_img:
            crop_w = w_img
            crop_h = int(crop_w / target_aspect)

        x1 = max(0, min(w_img - crop_w, center_x - crop_w // 2))
        y1 = max(0, min(h_img - crop_h, center_y - crop_h // 2))
        x2 = x1 + crop_w
        y2 = y1 + crop_h

        return image.crop((x1, y1, x2, y2))

    # -------------------------------------------------------------------------
    # Built-in Local Heuristic Sprite Engine (Offline Fallback)
    # -------------------------------------------------------------------------
    @classmethod
    def generate_local_chibi_sprite(
        cls,
        image: Image.Image,
        target_size: Tuple[int, int] = (128, 64),
        style_key: str = "1-Bit OLED Sprite (Siyah Zemin)"
    ) -> Image.Image:
        """
        Clean, stylish Anime/Chibi Line Art Generator (Offline).
        Produces pure solid black background (#000000) with crisp white
        contour lines (#FFFFFF) outlining hair, jaw, eyes, smile, and clothes.
        Completely eliminates messy skin blobs and background noise.
        """
        w, h = target_size
        cv_img = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)

        # 1. Bilateral smoothing to remove skin texture and lighting noise
        smooth = cv2.bilateralFilter(cv_img, d=9, sigmaColor=75, sigmaSpace=75)
        gray = cv2.cvtColor(smooth, cv2.COLOR_BGR2GRAY)

        # 2. Multi-scale Canny + Difference of Gaussians (DoG) for clean strokes
        canny1 = cv2.Canny(gray, 30, 80)
        canny2 = cv2.Canny(gray, 60, 140)

        # Difference of Gaussians detects soft facial features (eyes, nose, mouth)
        g1 = cv2.GaussianBlur(gray, (0, 0), 1.0)
        g2 = cv2.GaussianBlur(gray, (0, 0), 2.5)
        dog = g1.astype(np.float32) - g2.astype(np.float32)
        dog_lines = (dog < -2.8).astype(np.uint8) * 255

        # Combine structural edges
        lines = cv2.bitwise_or(canny1, cv2.bitwise_or(canny2, dog_lines))

        # 3. Clean speckle noise with morphological opening
        kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        cleaned = cv2.morphologyEx(lines, cv2.MORPH_OPEN, kernel_open)

        # Thicken slightly so strokes stay continuous when downscaled
        kernel_dilate = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        thick_lines = cv2.dilate(cleaned, kernel_dilate, iterations=1)

        # 4. Downscale to target OLED resolution using INTER_AREA
        resized = cv2.resize(thick_lines, (w, h), interpolation=cv2.INTER_AREA)
        _, binary = cv2.threshold(resized, 30, 255, cv2.THRESH_BINARY)

        # 5. Remove any large solid white fill regions (preserve only line strokes)
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(binary, connectivity=8)
        for i in range(1, num_labels):
            area = stats[i, cv2.CC_STAT_AREA]
            if area > (w * h * 0.12):
                binary[labels == i] = 0

        return Image.fromarray(binary, mode="L")

    # -------------------------------------------------------------------------
    # Cloud API Clients
    # -------------------------------------------------------------------------
    @classmethod
    def call_openai_api(
        cls,
        image: Image.Image,
        api_key: str,
        style_prompt: str
    ) -> Image.Image:
        """Calls OpenAI GPT-4o Vision to analyze the people, then DALL-E 3 to generate the 1-bit anime portrait."""
        try:
            import openai
            client = openai.OpenAI(api_key=api_key)

            # Convert image to JPEG base64
            buffer = io.BytesIO()
            image.convert("RGB").save(buffer, format="JPEG", quality=85)
            b64_image = base64.b64encode(buffer.getvalue()).decode("utf-8")

            # Step 1: Use GPT-4o-mini Vision to analyze the people in the photo
            vision_desc = ""
            try:
                chat_resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": (
                                        "Describe the people in this photo for a 1-bit monochrome chibi anime pixel art portrait: "
                                        "identify each person (gender, short/long hair style, sunglasses or glasses, smile or expression, clothes). "
                                        "Be very concise in 2 sentences."
                                    )
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{b64_image}"
                                    }
                                }
                            ]
                        }
                    ],
                    max_tokens=150
                )
                vision_desc = chat_resp.choices[0].message.content
            except Exception:
                vision_desc = "a cute couple with cheerful smiling expressions, clean hair styles, modern clothing"

            # Step 2: DALL-E 3 with exact white line art prompt
            dalle_prompt = (
                f"Minimalist 1-bit monochrome pixel art anime portrait, styled for a 128x64 retro OLED display. "
                f"Pitch black background (#000000). The characters are drawn ENTIRELY AS CLEAN CRISP WHITE OUTLINES (#FFFFFF) "
                f"with NO solid white filled skin, NO gray gradients, NO background scenery, NO dithering dots. "
                f"Subject: {vision_desc}. "
                f"Chibi anime style, cute expressive eyes with white sparkle highlights, distinct hair outlines, smiling, clean pixel strokes."
            )

            response = client.images.generate(
                model="dall-e-3",
                prompt=dalle_prompt,
                size="1024x1024",
                quality="standard",
                response_format="b64_json"
            )
            b64_data = response.data[0].b64_json
            raw_img = Image.open(io.BytesIO(base64.b64decode(b64_data)))
            return raw_img
        except Exception as e:
            raise RuntimeError(f"OpenAI API Hatası: {e}")

    @classmethod
    def call_gemini_api(
        cls,
        image: Image.Image,
        api_key: str,
        style_prompt: str
    ) -> Image.Image:
        """Calls Google Gemini API with Image-to-Image style conversion prompt."""
        try:
            # Use Gemini REST API with user API Key
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"

            buffer = io.BytesIO()
            image.convert("RGB").save(buffer, format="JPEG", quality=85)
            b64_image = base64.b64encode(buffer.getvalue()).decode("utf-8")

            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": f"Instruction: {style_prompt}. Produce the output as a pure retro 1-bit pixel art graphic."},
                            {
                                "inline_data": {
                                    "mime_type": "image/jpeg",
                                    "data": b64_image
                                }
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.4
                }
            }

            resp = requests.post(url, json=payload, timeout=40)
            if resp.status_code != 200:
                raise RuntimeError(f"Gemini API Yanıt Kodu {resp.status_code}: {resp.text[:120]}")

            # Note: For Gemini text models that return base64 / instructions,
            # if model returns image data in parts:
            result = resp.json()
            # If candidates contain inline image data:
            candidates = result.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                for p in parts:
                    if "inline_data" in p and "data" in p["inline_data"]:
                        img_bytes = base64.b64decode(p["inline_data"]["data"])
                        return Image.open(io.BytesIO(img_bytes))

            # If Gemini returned text description or analysis, fallback to local high-precision sprite synth
            return cls.generate_local_chibi_sprite(image, style_key=style_prompt)
        except Exception as e:
            raise RuntimeError(f"Gemini API Hatası: {e}")

    @classmethod
    def call_replicate_api(
        cls,
        image: Image.Image,
        api_token: str,
        style_prompt: str
    ) -> Image.Image:
        """Calls Replicate API for SDXL / Flux Pixel Art generation."""
        try:
            buffer = io.BytesIO()
            image.convert("RGB").save(buffer, format="JPEG", quality=85)
            b64_image = "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("utf-8")

            headers = {
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json"
            }
            # Stable Diffusion / Pixel Art model endpoint on Replicate
            url = "https://api.replicate.com/v1/predictions"
            payload = {
                "version": "c05562d981882674e2a87588b4ee444c41d1a1b1a7749eb9e7f82798e6d27453",
                "input": {
                    "image": b64_image,
                    "prompt": f"{style_prompt}, 1-bit pixel art, black and white",
                    "negative_prompt": "blurry, smooth, gray gradient, photo, realistic"
                }
            }
            resp = requests.post(url, json=payload, headers=headers, timeout=30)
            if resp.status_code not in (200, 201):
                raise RuntimeError(f"Replicate API Yanıt Kodu {resp.status_code}: {resp.text[:120]}")

            pred = resp.json()
            get_url = pred.get("urls", {}).get("get")
            if not get_url:
                raise RuntimeError("Replicate işlem URL'si alınamadı.")

            # Poll for completion (up to 30 seconds)
            import time
            for _ in range(15):
                time.sleep(2)
                check_resp = requests.get(get_url, headers=headers, timeout=15)
                if check_resp.status_code == 200:
                    status_data = check_resp.json()
                    status = status_data.get("status")
                    if status == "succeeded":
                        out_url = status_data.get("output")
                        if isinstance(out_url, list):
                            out_url = out_url[0]
                        img_res = requests.get(out_url, timeout=20)
                        return Image.open(io.BytesIO(img_res.content))
                    elif status == "failed":
                        raise RuntimeError("Replicate AI işlemi başarısız oldu.")

            raise TimeoutError("Replicate zaman aşımı (30 saniye aşıldı).")
        except Exception as e:
            raise RuntimeError(f"Replicate Hatası: {e}")

    # -------------------------------------------------------------------------
    # Main Generation & Post-Processing Pipeline
    # -------------------------------------------------------------------------
    @classmethod
    def generate_ai_sprite(
        cls,
        source_image: Image.Image,
        target_size: Tuple[int, int] = (128, 64),
        style_name: str = "1-Bit OLED Sprite (Siyah Zemin)",
        auto_face_crop: bool = True
    ) -> Tuple[Image.Image, np.ndarray, str]:
        """
        Executes complete AI Sprite Workflow:
        1. Auto Face-Crop if enabled
        2. Calls configured Cloud Provider or Offline Fallback
        3. Cleans, binarizes, and downscales cleanly to target_size
        Returns:
            - final_pil_image: 1-bit black/white PIL Image (L mode)
            - final_mask: np.ndarray boolean mask (H, W)
            - status_message: Informative status string
        """
        config = cls.load_config()
        provider = config.get("provider", "openai").lower()
        style_info = AI_STYLES.get(style_name, AI_STYLES["1-Bit OLED Sprite (Siyah Zemin)"])
        prompt = style_info["prompt"]

        # Step 1: Face crop if requested
        if auto_face_crop:
            prep_img = cls.detect_and_crop_face(source_image, target_size=target_size)
        else:
            prep_img = source_image

        raw_ai_img = None
        method_used = ""

        # Step 2: Try Cloud API if key is present
        if provider == "openai" and config.get("openai_api_key"):
            try:
                raw_ai_img = cls.call_openai_api(prep_img, config["openai_api_key"], prompt)
                method_used = "OpenAI DALL-E / GPT"
            except Exception as e:
                print(f"OpenAI error: {e}, falling back to local sprite engine.")

        elif provider == "gemini" and config.get("gemini_api_key"):
            try:
                raw_ai_img = cls.call_gemini_api(prep_img, config["gemini_api_key"], prompt)
                method_used = "Google Gemini AI"
            except Exception as e:
                print(f"Gemini error: {e}, falling back to local sprite engine.")

        elif provider == "replicate" and config.get("replicate_api_token"):
            try:
                raw_ai_img = cls.call_replicate_api(prep_img, config["replicate_api_token"], prompt)
                method_used = "Replicate SDXL/Flux"
            except Exception as e:
                print(f"Replicate error: {e}, falling back to local sprite engine.")

        # Fallback to smart local sprite generator
        if raw_ai_img is None:
            raw_ai_img = cls.generate_local_chibi_sprite(prep_img, target_size=target_size, style_key=style_name)
            method_used = "Yerel Akıllı Sprite Motoru (Çevrimdışı)"

        # Step 3: OLED Post-Processing & Strict Binarization
        tw, th = target_size
        # Resize to exact target OLED resolution using LANCZOS then clean thresholding
        resized = raw_ai_img.resize((tw, th), Image.Resampling.LANCZOS)
        gray = resized.convert("L")

        # Thresholding: preserve crisp white line art on pure black background
        gray_arr = np.array(gray, dtype=np.uint8)
        _, bin_arr = cv2.threshold(gray_arr, 45, 255, cv2.THRESH_BINARY)

        mask = bin_arr > 127
        clean_img = Image.fromarray(bin_arr, mode="L")

        status_msg = f"✓ {method_used} ile {style_name} başarıyla üretildi ({tw}x{th} px)."
        return clean_img, mask, status_msg

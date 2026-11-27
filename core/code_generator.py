"""
core/code_generator.py
Pix2Byte C++ PROGMEM code generator & reverse Byte-to-Image decoder.
Supports:
- MONO 1-bit (Adafruit_GFX Horizontal)
- SSD1306 Vertical Pages (LSB-top)
- RGB565 (16-bit Color TFT)
- Complete standalone Arduino (.ino) sketch generation
- C++ variable name sanitization
- Reverse decoding from hex byte arrays back to PIL images
"""

import re
import math
from typing import Tuple, List, Optional
import numpy as np
from PIL import Image


class OutputFormat:
    MONO_ADAFRUIT = "MONO 1-bit (Adafruit_GFX Horizontal)"
    SSD1306_PAGES = "SSD1306 Vertical Pages (LSB-top)"
    RGB565 = "RGB565 (16-bit Renkli TFT)"


class CodeGenerator:
    """Handles bitmap to C++ PROGMEM conversion and reverse byte decoding."""

    @staticmethod
    def sanitize_var_name(name: str) -> str:
        """Sanitizes user input into a valid C++ identifier."""
        if not name or not name.strip():
            return "bitmap_data"

        # Turkish character translation table
        tr_map = {
            'ç': 'c', 'Ç': 'C',
            'ğ': 'g', 'Ğ': 'G',
            'ı': 'i', 'I': 'I',
            'İ': 'I',
            'ö': 'o', 'Ö': 'O',
            'ş': 's', 'Ş': 'S',
            'ü': 'u', 'Ü': 'U'
        }
        clean = ""
        for char in name.strip():
            clean += tr_map.get(char, char)

        # Replace non-alphanumeric with underscore
        clean = re.sub(r'[^a-zA-Z0-9_]', '_', clean)
        # Collapse multiple underscores
        clean = re.sub(r'_+', '_', clean)
        # Strip leading/trailing underscores
        clean = clean.strip('_')

        # If empty or starts with digit
        if not clean:
            clean = "bitmap_data"
        elif clean[0].isdigit():
            clean = "bmp_" + clean

        return clean

    @staticmethod
    def encode_mono_adafruit(mask: np.ndarray) -> bytes:
        """
        Packs 2D boolean mask (H, W) into Adafruit_GFX horizontal 1-bit bitmap.
        True = 1 (on/white), False = 0 (off/black).
        MSB-first: bit 7 is pixel 0, bit 6 is pixel 1, etc.
        Each row is padded to whole byte boundary (ceil(W/8)).
        """
        h, w = mask.shape
        bytes_per_row = (w + 7) // 8
        out = bytearray(h * bytes_per_row)

        idx = 0
        for y in range(h):
            for byte_idx in range(bytes_per_row):
                val = 0
                for bit in range(8):
                    x = byte_idx * 8 + bit
                    if x < w and mask[y, x]:
                        val |= (1 << (7 - bit))
                out[idx] = val
                idx += 1

        return bytes(out)

    @staticmethod
    def encode_ssd1306_pages(mask: np.ndarray) -> bytes:
        """
        Packs 2D boolean mask (H, W) into SSD1306 vertical page arrangement.
        Pages of 8 vertical pixels: page = 0..(ceil(H/8) - 1).
        Iterates x from 0..W-1 for each page.
        LSB-top: Bit 0 is row page*8, Bit 7 is row page*8 + 7.
        Total bytes: W * ceil(H/8).
        """
        h, w = mask.shape
        pages = (h + 7) // 8
        out = bytearray(w * pages)

        idx = 0
        for p in range(pages):
            y_base = p * 8
            for x in range(w):
                val = 0
                for bit in range(8):
                    y = y_base + bit
                    if y < h and mask[y, x]:
                        val |= (1 << bit)
                out[idx] = val
                idx += 1

        return bytes(out)

    @staticmethod
    def encode_rgb565(rgb_image: Image.Image) -> List[int]:
        """
        Encodes RGB PIL Image into list of 16-bit uint16 values (RGB565).
        R: 5 bits (0..31)
        G: 6 bits (0..63)
        B: 5 bits (0..31)
        """
        arr = np.array(rgb_image.convert("RGB"), dtype=np.uint16)
        r = (arr[:, :, 0] * 31) // 255
        g = (arr[:, :, 1] * 63) // 255
        b = (arr[:, :, 2] * 31) // 255
        rgb565 = (r << 11) | (g << 5) | b
        return rgb565.flatten().tolist()

    @classmethod
    def generate_cpp_code(
        cls,
        mask: np.ndarray,
        rgb_image: Optional[Image.Image],
        output_format: str,
        var_name: str,
        full_sketch: bool = False
    ) -> Tuple[str, int]:
        """
        Generates C++ PROGMEM code or full Arduino .ino sketch.
        Returns:
            - code_string: Formatted C++ / Arduino code
            - byte_count: Total size in bytes in Flash / RAM
        """
        clean_name = cls.sanitize_var_name(var_name)
        h, w = mask.shape

        if output_format == OutputFormat.RGB565 and rgb_image is not None:
            data_16 = cls.encode_rgb565(rgb_image)
            byte_count = len(data_16) * 2

            # Format 16-bit hex values
            hex_lines = []
            row_items = []
            for i, val in enumerate(data_16):
                row_items.append(f"0x{val:04X}")
                if (i + 1) % 12 == 0 or (i + 1) == len(data_16):
                    hex_lines.append("    " + ", ".join(row_items) + ("," if (i + 1) < len(data_16) else ""))
                    row_items = []

            array_body = "\n".join(hex_lines)

            if full_sketch:
                code = f"""// ====================================================================
// Generated by Pix2Byte - OLED & Embedded Bitmap Dönüştürücü
// Resolution : {w}x{h} px
// Format     : RGB565 (16-bit Renkli TFT)
// Total Size : {byte_count} bytes
// ====================================================================

#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h> // Example TFT library
#include <SPI.h>

#define TFT_CS   10
#define TFT_DC    9
#define TFT_RST   8

Adafruit_ST7789 tft = Adafruit_ST7789(TFT_CS, TFT_DC, TFT_RST);

const int {clean_name}_width = {w};
const int {clean_name}_height = {h};

// RGB565 16-bit Color Bitmap Data
const uint16_t {clean_name}[{len(data_16)}] PROGMEM = {{
{array_body}
}};

void setup() {{
  Serial.begin(115200);
  tft.init(240, 240); // Change to match your screen resolution
  tft.fillScreen(0x0000);

  // Draw RGB565 Bitmap
  int x = (240 - {clean_name}_width) / 2;
  int y = (240 - {clean_name}_height) / 2;
  tft.drawRGBBitmap(x, y, {clean_name}, {clean_name}_width, {clean_name}_height);
}}

void loop() {{
  // Idle loop
}}
"""
            else:
                code = f"""// ====================================================================
// Generated by Pix2Byte - OLED & Embedded Bitmap Dönüştürücü
// Resolution : {w}x{h} px
// Format     : RGB565 (16-bit Renkli TFT)
// Total Size : {byte_count} bytes
// ====================================================================

#include <avr/pgmspace.h>

const int {clean_name}_width = {w};
const int {clean_name}_height = {h};

const uint16_t {clean_name}[{len(data_16)}] PROGMEM = {{
{array_body}
}};
"""
            return code, byte_count

        # Monochromatic formats
        if output_format == OutputFormat.SSD1306_PAGES:
            raw_bytes = cls.encode_ssd1306_pages(mask)
            fmt_desc = "SSD1306 Vertical Pages (LSB-top)"
        else:
            raw_bytes = cls.encode_mono_adafruit(mask)
            fmt_desc = "MONO 1-bit (Adafruit_GFX Horizontal)"

        byte_count = len(raw_bytes)

        # Format 8-bit hex lines (16 bytes per line)
        hex_lines = []
        row_items = []
        for i, b in enumerate(raw_bytes):
            row_items.append(f"0x{b:02X}")
            if (i + 1) % 16 == 0 or (i + 1) == len(raw_bytes):
                hex_lines.append("    " + ", ".join(row_items) + ("," if (i + 1) < len(raw_bytes) else ""))
                row_items = []

        array_body = "\n".join(hex_lines)

        if full_sketch:
            code = f"""// ====================================================================
// Generated by Pix2Byte - OLED & Embedded Bitmap Dönüştürücü
// Resolution : {w}x{h} px
// Format     : {fmt_desc}
// Total Size : {byte_count} bytes
// ====================================================================

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
#define SCREEN_ADDRESS 0x3C

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

const int {clean_name}_width = {w};
const int {clean_name}_height = {h};

// Bitmap data in PROGMEM (Flash Memory)
const unsigned char {clean_name}[] PROGMEM = {{
{array_body}
}};

void setup() {{
  Serial.begin(115200);

  // Initialize SSD1306 OLED Display (I2C address: 0x3C or 0x3D)
  if (!display.begin(SSD1306_SWITCHCAPVCC, SCREEN_ADDRESS)) {{
    Serial.println(F("Hata: SSD1306 ekrani bulunamadi!"));
    for (;;); // Stop execution
  }}

  display.clearDisplay();

  // Draw bitmap centered on display
  int x = (SCREEN_WIDTH - {clean_name}_width) / 2;
  int y = (SCREEN_HEIGHT - {clean_name}_height) / 2;
  display.drawBitmap(x, y, {clean_name}, {clean_name}_width, {clean_name}_height, SSD1306_WHITE);
  display.display();
}}

void loop() {{
  // Main loop
}}
"""
        else:
            code = f"""// ====================================================================
// Generated by Pix2Byte - OLED & Embedded Bitmap Dönüştürücü
// Resolution : {w}x{h} px
// Format     : {fmt_desc}
// Total Size : {byte_count} bytes
// ====================================================================

#include <avr/pgmspace.h>

const int {clean_name}_width = {w};
const int {clean_name}_height = {h};

const unsigned char {clean_name}[] PROGMEM = {{
{array_body}
}};
"""
        return code, byte_count

    # -------------------------------------------------------------------------
    # Byte to Image Reverse Decoder
    # -------------------------------------------------------------------------
    @staticmethod
    def parse_hex_tokens(text: str) -> List[int]:
        """
        Extracts integer byte/word values from arbitrary C/C++ code, hex arrays, or lists.
        Handles '0x1F', '0X1F', '$1F', '1Fh', or plain decimal/hex numbers.
        Prioritizes array contents inside { ... } when present to avoid picking up #define hex constants.
        """
        # Remove C-style and C++ comments
        cleaned = re.sub(r'//.*', '', text)
        cleaned = re.sub(r'/\*.*?\*/', '', cleaned, flags=re.DOTALL)

        # If inside curly braces { ... }, extract whatever is inside the array
        match_braces = re.findall(r'\{([^}]+)\}', cleaned)
        if match_braces:
            # Pick the largest brace block (usually the bitmap array)
            target_content = max(match_braces, key=len)
        else:
            target_content = cleaned

        tokens = []

        # Find all 0x... or $... hex tokens
        explicit_hex = re.findall(r'(?:0x|\$)([0-9a-fA-F]+)', target_content)
        if explicit_hex:
            for t in explicit_hex:
                tokens.append(int(t, 16))
            return tokens

        # Find ...h tokens (assembly style e.g. FFh)
        h_style = re.findall(r'\b([0-9a-fA-F]+)[hH]\b', target_content)
        if h_style:
            for t in h_style:
                tokens.append(int(t, 16))
            return tokens

        # Plain comma or whitespace separated values
        raw_parts = re.split(r'[,;\s]+', target_content)
        for part in raw_parts:
            part = part.strip()
            if not part:
                continue
            try:
                if part.startswith(('0x', '0X')):
                    tokens.append(int(part, 16))
                else:
                    tokens.append(int(part, 10))
            except ValueError:
                try:
                    tokens.append(int(part, 16))
                except ValueError:
                    pass

        return tokens

    @classmethod
    def decode_byte_array_to_image(
        cls,
        text_data: str,
        width: int,
        height: int,
        output_format: str
    ) -> Tuple[Optional[Image.Image], Optional[np.ndarray], str]:
        """
        Decodes pasted C++ hex byte array back into an image.
        Returns:
            - decoded_image: PIL Image (L mode for mono, RGB for RGB565)
            - mask: np.ndarray boolean mask (for OLED simulation)
            - message: Success/warning/error message
        """
        if width <= 0 or height <= 0:
            return None, None, "Hata: Genişlik ve yükseklik 0'dan büyük olmalıdır."

        tokens = cls.parse_hex_tokens(text_data)
        if not tokens:
            return None, None, "Hata: Geçerli hex byte dizisi bulunamadı."

        # Case 1: RGB565
        if output_format == OutputFormat.RGB565:
            expected_pixels = width * height
            if len(tokens) < expected_pixels:
                msg = f"Uyarı: {expected_pixels} piksel bekleniyordu, ancak {len(tokens)} değer bulundu. Kalan pikseller siyah yapıldı."
                tokens.extend([0] * (expected_pixels - len(tokens)))
            else:
                msg = f"Başarılı: {len(tokens)} adet RGB565 piksel okundu."

            tokens = tokens[:expected_pixels]
            arr_16 = np.array(tokens, dtype=np.uint16).reshape((height, width))

            # Decode RGB565
            r = ((arr_16 >> 11) & 0x1F) * 255 // 31
            g = ((arr_16 >> 5) & 0x3F) * 255 // 63
            b = (arr_16 & 0x1F) * 255 // 31

            rgb_arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
            img = Image.fromarray(rgb_arr, mode="RGB")
            # Create a grayscale threshold mask for simulation
            gray = np.array(img.convert("L"))
            mask = gray >= 128
            return img, mask, msg

        # Case 2: Monochromatic formats
        mask = np.zeros((height, width), dtype=bool)

        if output_format == OutputFormat.SSD1306_PAGES:
            pages = (height + 7) // 8
            expected_bytes = width * pages
            if len(tokens) < expected_bytes:
                msg = f"Uyarı: {expected_bytes} byte bekleniyordu, {len(tokens)} bulundu. Eksikler 0x00 ile dolduruldu."
                tokens.extend([0] * (expected_bytes - len(tokens)))
            else:
                msg = f"Başarılı: {len(tokens)} byte okundu ({width}x{height} SSD1306 Sayfa Dizilimi)."

            idx = 0
            for p in range(pages):
                y_base = p * 8
                for x in range(width):
                    b = tokens[idx] & 0xFF
                    idx += 1
                    for bit in range(8):
                        y = y_base + bit
                        if y < height:
                            mask[y, x] = bool((b >> bit) & 1)

        else:  # MONO_ADAFRUIT Horizontal
            bytes_per_row = (width + 7) // 8
            expected_bytes = height * bytes_per_row
            if len(tokens) < expected_bytes:
                msg = f"Uyarı: {expected_bytes} byte bekleniyordu, {len(tokens)} bulundu. Eksikler 0x00 ile dolduruldu."
                tokens.extend([0] * (expected_bytes - len(tokens)))
            else:
                msg = f"Başarılı: {len(tokens)} byte okundu ({width}x{height} Adafruit_GFX Yatay)."

            idx = 0
            for y in range(height):
                for byte_idx in range(bytes_per_row):
                    b = tokens[idx] & 0xFF
                    idx += 1
                    for bit in range(8):
                        x = byte_idx * 8 + bit
                        if x < width:
                            mask[y, x] = bool((b >> (7 - bit)) & 1)

        # Convert mask to PIL Image (Mode 'L')
        img_arr = (mask.astype(np.uint8)) * 255
        img = Image.fromarray(img_arr, mode="L")
        return img, mask, msg

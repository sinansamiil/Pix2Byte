"""
create_icon.py
Generates a modern, high-resolution application icon (.ico and .png) for Pix2Byte.
Features:
- Deep space dark background (#0B0F19)
- Electric blue OLED glow border (#0EA5E9)
- Embedded OLED display screen with pixel grid
- High-contrast orange (#F97316) and electric blue (#0EA5E9) brand typography & glowing bits
- Saves multi-resolution Windows .ico (16, 32, 48, 64, 128, 256 px)
"""

import os
from PIL import Image, ImageDraw, ImageFont


def create_pix2byte_icon():
    os.makedirs("assets", exist_ok=True)
    size = 512  # Render at 512x512 super-sampled for crisp downscaling
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Outer Squircle / Rounded Rectangle Background
    pad = 24
    radius = 110
    bg_color = (11, 15, 25, 255)       # #0B0F19
    border_color = (14, 165, 233, 255) # Electric blue #0EA5E9
    glow_color = (14, 165, 233, 60)

    # Subtle outer glow
    for g in range(8, 0, -2):
        draw.rounded_rectangle(
            [pad - g, pad - g, size - pad + g, size - pad + g],
            radius=radius + g,
            outline=glow_color,
            width=2
        )

    # Main rounded card body
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=bg_color,
        outline=border_color,
        width=8
    )

    # 2. Simulated OLED Screen Bezel inside
    disp_left = 64
    disp_top = 64
    disp_right = size - 64
    disp_bottom = size - 64
    disp_radius = 48
    draw.rounded_rectangle(
        [disp_left, disp_top, disp_right, disp_bottom],
        radius=disp_radius,
        fill=(5, 8, 14, 255),
        outline=(30, 41, 59, 255),
        width=4
    )

    # 3. Glowing OLED Pixel Matrix (Top area)
    grid_start_y = 110
    grid_end_y = 230
    pixel_size = 18
    gap = 8

    # Draw an authentic glowing bitmap pattern (like a microchip / heart / byte waveform)
    cols = 13
    rows = 4
    start_x = (size - (cols * (pixel_size + gap))) // 2

    pattern = [
        [0, 1, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1, 0],
        [1, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 1],
        [0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0],
        [0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0]
    ]

    for r in range(rows):
        y = grid_start_y + r * (pixel_size + gap)
        for c in range(cols):
            x = start_x + c * (pixel_size + gap)
            is_active = pattern[r][c]
            if is_active:
                # Electric blue lit pixel with soft glow
                draw.rectangle([x - 1, y - 1, x + pixel_size + 1, y + pixel_size + 1], fill=(14, 165, 233, 100))
                draw.rectangle([x, y, x + pixel_size, y + pixel_size], fill=(56, 189, 248, 255))
            else:
                # Dim unlit pixel
                draw.rectangle([x, y, x + pixel_size, y + pixel_size], fill=(15, 23, 42, 180))

    # 4. Horizontal Glowing Divider (Yellow/Cyan SSD1306 vibe)
    div_y = 250
    draw.line([(disp_left + 24, div_y), (disp_right - 24, div_y)], fill=(250, 204, 21, 200), width=3)

    # 5. Bold Typography: "P 2 B"
    # P in Orange (#F97316)
    p_x, p_y = 120, 290
    draw.rounded_rectangle([p_x, p_y, p_x + 70, p_y + 110], radius=16, fill=(249, 115, 22, 255))
    draw.rounded_rectangle([p_x + 24, p_y + 20, p_x + 70, p_y + 60], radius=8, fill=(5, 8, 14, 255))
    draw.rectangle([p_x + 24, p_y + 60, p_x + 70, p_y + 110], fill=(5, 8, 14, 255))

    # "2" in Electric Blue Badge
    badge_cx, badge_cy = 256, 345
    badge_r = 44
    draw.ellipse(
        [badge_cx - badge_r, badge_cy - badge_r, badge_cx + badge_r, badge_cy + badge_r],
        fill=(14, 165, 233, 255)
    )
    # Draw simple sharp "2" inside badge
    draw.arc([badge_cx - 22, badge_cy - 30, badge_cx + 20, badge_cy + 2], start=180, end=0, fill=(255, 255, 255), width=8)
    draw.line([(badge_cx + 20, badge_cy - 14), (badge_cx - 20, badge_cy + 20)], fill=(255, 255, 255), width=8)
    draw.line([(badge_cx - 22, badge_cy + 20), (badge_cx + 22, badge_cy + 20)], fill=(255, 255, 255), width=8)

    # B in Electric Blue (#0EA5E9)
    b_x, b_y = 325, 290
    draw.rounded_rectangle([b_x, b_y, b_x + 70, b_y + 110], radius=16, fill=(14, 165, 233, 255))
    draw.rounded_rectangle([b_x + 24, b_y + 16, b_x + 48, b_y + 48], radius=6, fill=(5, 8, 14, 255))
    draw.rounded_rectangle([b_x + 24, b_y + 62, b_x + 48, b_y + 94], radius=6, fill=(5, 8, 14, 255))

    # 6. Subtle binary bits at the bottom: "0 1 0 1 1 0"
    bit_text = "0 1 0 1 1 0 1 1"
    draw.text((size // 2 - 80, 420), bit_text, fill=(100, 116, 139, 200), spacing=4)

    # 7. Downsample to standard sizes and export multi-layer .ico and .png
    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    ico_images = [img.resize(s, Image.Resampling.LANCZOS) for s in sizes]

    ico_path = os.path.join("assets", "pix2byte.ico")
    png_path = os.path.join("assets", "pix2byte.png")

    # Save PNG
    ico_images[0].save(png_path, format="PNG")

    # Save Multi-resolution Windows ICO
    ico_images[0].save(
        ico_path,
        format="ICO",
        sizes=[(s[0], s[1]) for s in sizes],
        append_images=ico_images[1:]
    )
    print(f"Icons generated successfully: {ico_path} and {png_path}")


if __name__ == "__main__":
    create_pix2byte_icon()

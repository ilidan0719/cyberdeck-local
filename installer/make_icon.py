"""Genera el ícono Cyberpunk/Neón cyberdeck.ico para Windows (.exe e instalador)."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

OUT_PATH = Path(__file__).resolve().parent / "cyberdeck.ico"


def generate_icon(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Fondo redondeado negro profundo con borde neón cian
    pad = int(size * 0.06)
    radius = int(size * 0.22)
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=(6, 7, 13, 255),
        outline=(0, 240, 255, 255),
        width=max(4, size // 28),
    )

    # 2x2 teclas neón estilo Stream Deck Cyberpunk
    inner = int(size * 0.21)
    gap = int(size * 0.08)
    key_size = (size - inner * 2 - gap) // 2
    key_r = max(4, key_size // 5)
    colors = [
        ((0, 240, 255, 255), (0, 240, 255, 55)),      # Cian
        ((255, 43, 214, 255), (255, 43, 214, 55)),    # Fucsia
        ((168, 85, 247, 255), (168, 85, 247, 55)),    # Violeta
        ((57, 255, 20, 255), (57, 255, 20, 50)),      # Verde neón
    ]

    for idx in range(4):
        row, col = divmod(idx, 2)
        x0 = inner + col * (key_size + gap)
        y0 = inner + row * (key_size + gap)
        x1 = x0 + key_size
        y1 = y0 + key_size
        outline, fill = colors[idx]
        draw.rounded_rectangle(
            [x0, y0, x1, y1],
            radius=key_r,
            fill=fill,
            outline=outline,
            width=max(3, size // 36),
        )
        # Punto luminoso central
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        dot_r = max(3, key_size // 7)
        draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=outline)

    return img


if __name__ == "__main__":
    base = generate_icon(256)
    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    base.save(OUT_PATH, format="ICO", sizes=sizes)
    print(f"Icono generado: {OUT_PATH}")

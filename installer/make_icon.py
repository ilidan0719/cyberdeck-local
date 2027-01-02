"""Genera íconos Cyberpunk/Neón para Windows (.ico) y la app móvil Android/iOS (PNG)."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_ICO = Path(__file__).resolve().parent / "cyberdeck.ico"
MOBILE_ASSETS = ROOT_DIR / "mobile" / "assets"


def generate_logo(size: int = 1024, transparent_bg: bool = False) -> Image.Image:
    bg_color = (0, 0, 0, 0) if transparent_bg else (6, 7, 13, 255)
    img = Image.new("RGBA", (size, size), bg_color)
    draw = ImageDraw.Draw(img)

    # Marco redondeado negro profundo con borde neón cian
    pad = int(size * 0.08)
    radius = int(size * 0.22)
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=(6, 7, 13, 255),
        outline=(0, 240, 255, 255),
        width=max(4, size // 32),
    )

    # 2x2 teclas neón estilo Stream Deck Cyberpunk
    inner = int(size * 0.23)
    gap = int(size * 0.08)
    key_size = (size - inner * 2 - gap) // 2
    key_r = max(4, key_size // 5)
    colors = [
        ((0, 240, 255, 255), (0, 240, 255, 65)),      # Cian
        ((255, 43, 214, 255), (255, 43, 214, 65)),    # Fucsia
        ((168, 85, 247, 255), (168, 85, 247, 65)),    # Violeta
        ((57, 255, 20, 255), (57, 255, 20, 58)),      # Verde neón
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
            width=max(3, size // 40),
        )
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        dot_r = max(3, key_size // 7)
        draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=outline)

    return img


def generate_splash(width: int = 1284, height: int = 2778) -> Image.Image:
    canvas = Image.new("RGBA", (width, height), (6, 7, 13, 255))
    logo = generate_logo(560, transparent_bg=True)
    canvas.alpha_composite(logo, ((width - logo.width) // 2, (height - logo.height) // 2))
    return canvas


if __name__ == "__main__":
    # Windows .ico
    win_base = generate_logo(256, transparent_bg=True)
    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    win_base.save(OUT_ICO, format="ICO", sizes=sizes)
    print(f"Icono Windows generado: {OUT_ICO}")

    # Mobile PNG assets
    MOBILE_ASSETS.mkdir(parents=True, exist_ok=True)
    icon_1024 = generate_logo(1024, transparent_bg=False)
    icon_1024.save(MOBILE_ASSETS / "icon.png", format="PNG")

    adaptive = generate_logo(1024, transparent_bg=True)
    # Escala ligeramente para zona segura de adaptive icon de Android
    safe = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    resized = adaptive.resize((720, 720), Image.Resampling.LANCZOS)
    safe.alpha_composite(resized, (152, 152))
    safe.save(MOBILE_ASSETS / "adaptive-icon.png", format="PNG")

    splash = generate_splash()
    splash.save(MOBILE_ASSETS / "splash.png", format="PNG")
    print(f"Assets móviles generados en: {MOBILE_ASSETS}")

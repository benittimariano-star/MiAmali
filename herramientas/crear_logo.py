#!/usr/bin/env python3
"""Genera el logo circular (medallón) para la web a partir de LOGO.jpeg.
Salida: img/logo/logo.webp, img/logo/logo-chico.webp, favicon.png"""
from pathlib import Path
from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / "LOGO.jpeg"
CENTRO = (540, 527)      # centro del aro dorado en el original
RADIO = 445              # incluye las hojas

im = Image.open(ORIGEN).convert("RGB")
caja = (CENTRO[0] - RADIO, CENTRO[1] - RADIO, CENTRO[0] + RADIO, CENTRO[1] + RADIO)
rec = im.crop(caja)

def medallon(lado):
    grande = rec.resize((lado * 2, lado * 2), Image.LANCZOS)
    mascara = Image.new("L", grande.size, 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, grande.size[0] - 1, grande.size[1] - 1), fill=255)
    out = grande.convert("RGBA")
    out.putalpha(mascara)
    return out.resize((lado, lado), Image.LANCZOS)

(RAIZ / "img" / "logo").mkdir(parents=True, exist_ok=True)
medallon(720).save(RAIZ / "img" / "logo" / "logo.webp", "WEBP", quality=90, method=6)
medallon(192).save(RAIZ / "img" / "logo" / "logo-chico.webp", "WEBP", quality=90, method=6)
medallon(256).save(RAIZ / "favicon.png", "PNG", optimize=True)
print("Logo generado.")

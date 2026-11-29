#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mi Amali - actualizador del catálogo.

Lee las fotos de la carpeta IMAGENES/, las mejora, genera las versiones
optimizadas para la web (img/productos/) y escribe datos/productos.js
(y datos/productos.json) con el catálogo completo.

Convención de nombre de archivo:
    Nombre del producto-PRECIO.jpeg            -> 1 foto
    Nombre del producto1.1-PRECIO.jpeg         -> variante 1, foto 1
    Nombre del producto1.2-PRECIO.jpeg         -> variante 1, foto 2
    Nombre del producto2-PRECIO.jpeg           -> variante 2, foto principal
    Nombre del producto2.1-PRECIO.jpeg         -> variante 2, foto extra

El número va PEGADO al nombre (sin espacio). El precio va después del guion
y es en pesos argentinos (15000, 15.000 y 15,000 se leen igual).

Uso:  python herramientas/actualizar.py
Requiere:  Python 3.9+ y Pillow  (pip install pillow)
"""
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

try:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageStat
except ImportError:
    sys.exit("Falta Pillow. Instalalo con:  pip install pillow")

RAIZ = Path(__file__).resolve().parent.parent
ORIGINALES = RAIZ / "IMAGENES"
SALIDA = RAIZ / "img" / "productos"
DATOS = RAIZ / "datos"
AJUSTES = DATOS / "ajustes.json"

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp"}
LADO_GRANDE = 1400          # px, lado mayor de la foto ampliada
ANCHO_MINI = 720            # px, ancho de la miniatura de tarjeta
CALIDAD_GRANDE = 84
CALIDAD_MINI = 82

PATRON_ARCHIVO = re.compile(r"^(?P<nombre>.*?)\s*-\s*(?P<precio>\d[\d.,]*)$")
PATRON_VARIANTE = re.compile(r"^(?P<nombre>.*?[^\s\d])(?P<mayor>\d+)(?:\.(?P<menor>\d+))?$")


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t or "producto"


def leer_archivo(ruta):
    """Devuelve dict con nombre, mayor, menor, precio o None si no cumple el formato."""
    m = PATRON_ARCHIVO.match(ruta.stem.strip())
    if not m:
        return None
    precio = int(re.sub(r"[.,]", "", m["precio"]))
    base = m["nombre"].strip()
    v = PATRON_VARIANTE.match(base)
    if v:
        nombre, mayor, menor = v["nombre"].strip(), int(v["mayor"]), v["menor"]
        menor = int(menor) if menor is not None else 0
    else:
        nombre, mayor, menor = base, 0, 0
    return {"ruta": ruta, "nombre": nombre, "mayor": mayor, "menor": menor, "precio": precio}


def mejorar(im):
    """Retoque suave y parejo: orientación, niveles, luz, calidez, color y nitidez."""
    im = ImageOps.exif_transpose(im).convert("RGB")
    # niveles sobre la luminosidad, sin tocar el tono (no cambia los colores del hilo)
    im = ImageOps.autocontrast(im, cutoff=0.3, preserve_tone=True)
    lum = ImageStat.Stat(im.convert("L")).mean[0] / 255.0
    objetivo = 0.42
    if 0.05 < lum < objetivo:
        g = max(0.80, math.log(objetivo) / math.log(lum))   # aclara fotos oscuras, con tope
        lut = [round(255 * ((i / 255.0) ** g)) for i in range(256)]
        im = im.point(lut * 3)
    r, g_, b = im.split()
    r = r.point(lambda v: min(255, int(v * 1.012)))          # calidez muy leve
    b = b.point(lambda v: int(v * 0.985))
    im = Image.merge("RGB", (r, g_, b))
    im = ImageEnhance.Color(im).enhance(1.05)
    return im


def mini_completa(im):
    """Foto entera centrada sobre un fondo suave hecho con la misma foto desenfocada (formato 3:4)."""
    ancho, alto = ANCHO_MINI, round(ANCHO_MINI * 4 / 3)
    fondo = ImageOps.fit(im, (ancho, alto), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
    fondo = ImageEnhance.Brightness(fondo).enhance(1.08)
    frente = im.copy()
    frente.thumbnail((ancho, alto), Image.LANCZOS)
    fondo.paste(frente, ((ancho - frente.size[0]) // 2, (alto - frente.size[1]) // 2))
    return fondo


def recorte_mini(im, foco):
    """Recorta a 3:4 (vertical) o 4:3 (horizontal) alrededor del punto de foco (x, y de 0 a 1)."""
    w, h = im.size
    objetivo = 3 / 4 if h >= w else 4 / 3
    if w / h > objetivo:       # demasiado ancha: recorta a los lados
        nw = round(h * objetivo)
        x0 = round(min(max(foco[0] * w - nw / 2, 0), w - nw))
        box = (x0, 0, x0 + nw, h)
    else:                      # demasiado alta: recorta arriba/abajo
        nh = round(w / objetivo)
        y0 = round(min(max(foco[1] * h - nh / 2, 0), h - nh))
        box = (0, y0, w, y0 + nh)
    c = im.crop(box)
    alto = round(ANCHO_MINI / objetivo) if objetivo < 1 else round(ANCHO_MINI * 3 / 4)
    ancho = ANCHO_MINI if objetivo < 1 else ANCHO_MINI
    return c.resize((ancho, alto), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.0, 45, 3))


def main():
    if not ORIGINALES.is_dir():
        sys.exit(f"No encuentro la carpeta de fotos: {ORIGINALES}")
    SALIDA.mkdir(parents=True, exist_ok=True)
    DATOS.mkdir(exist_ok=True)

    ajustes = {"config": {}, "productos": {}}
    if AJUSTES.exists():
        ajustes = json.loads(AJUSTES.read_text(encoding="utf-8"))
    por_producto = ajustes.get("productos", {})

    fotos, ignoradas = [], []
    for ruta in sorted(ORIGINALES.iterdir()):
        if ruta.suffix.lower() not in EXTENSIONES:
            continue
        info = leer_archivo(ruta)
        (fotos if info else ignoradas).append(info or ruta.name)

    grupos = {}
    for f in fotos:
        grupos.setdefault((f["nombre"].lower(), f["mayor"]), []).append(f)

    mayores_por_nombre = {}
    for (n, mayor) in grupos:
        mayores_por_nombre.setdefault(n, set()).add(mayor)

    productos, generados = [], set()
    for (n, mayor), lista in sorted(grupos.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        lista.sort(key=lambda f: f["menor"])
        base = lista[0]["nombre"]
        multiples = len([m for m in mayores_por_nombre[n] if m]) > 1
        titulo = f"{base} {mayor}" if (mayor and multiples) else base
        pid = slug(titulo)
        precios = sorted({f["precio"] for f in lista})
        if len(precios) > 1:
            print(f"  AVISO: '{titulo}' tiene precios distintos {precios}; uso {lista[0]['precio']}.")
        extra = por_producto.get(pid, {})
        foco = extra.get("foco", [0.5, 0.5])
        completa = bool(extra.get("completa", False))

        imagenes = []
        for i, f in enumerate(lista, start=1):
            with Image.open(f["ruta"]) as src:
                im = mejorar(src)
            grande = im.copy()
            grande.thumbnail((LADO_GRANDE, LADO_GRANDE), Image.LANCZOS)
            grande = grande.filter(ImageFilter.UnsharpMask(1.2, 55, 3))
            if completa and i == 1:
                mini = mini_completa(im)
            else:
                mini = recorte_mini(im, foco if i == 1 else [0.5, foco[1]])
            n_grande, n_mini = f"{pid}-{i}.webp", f"{pid}-{i}-mini.webp"
            grande.save(SALIDA / n_grande, "WEBP", quality=CALIDAD_GRANDE, method=6)
            mini.save(SALIDA / n_mini, "WEBP", quality=CALIDAD_MINI, method=6)
            generados.update({n_grande, n_mini})
            imagenes.append({
                "grande": f"img/productos/{n_grande}",
                "mini": f"img/productos/{n_mini}",
                "ancho": mini.size[0], "alto": mini.size[1],
                "anchoGrande": grande.size[0], "altoGrande": grande.size[1],
            })

        if extra.get("ocultar"):
            continue
        productos.append({
            "id": pid,
            "nombre": titulo,
            "precio": lista[0]["precio"],
            "descripcion": extra.get("descripcion", ""),
            "etiqueta": extra.get("etiqueta", ""),
            "fotos": imagenes,
        })

    orden = ajustes.get("orden", [])
    if orden:
        pos = {pid: i for i, pid in enumerate(orden)}
        productos.sort(key=lambda p: pos.get(p["id"], len(orden)))

    # limpiar archivos de productos que ya no existen
    for viejo in SALIDA.iterdir():
        if viejo.suffix == ".webp" and viejo.name not in generados:
            try:
                viejo.unlink()
            except OSError:
                print(f"  AVISO: no pude borrar {viejo.name}; borralo a mano.")

    catalogo = {"config": ajustes.get("config", {}), "productos": productos}
    (DATOS / "productos.json").write_text(json.dumps(catalogo, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATOS / "productos.js").write_text(
        "// Archivo generado por herramientas/actualizar.py. No editar a mano.\n"
        "window.MI_AMALI = " + json.dumps(catalogo, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )

    print(f"Listo: {len(productos)} productos, {len(fotos)} fotos procesadas.")
    for p in productos:
        print(f"  - {p['nombre']}  ${p['precio']:,}".replace(",", ".") + f"  ({len(p['fotos'])} foto/s)")
    for nombre in ignoradas:
        print(f"  IGNORADA (nombre sin '-PRECIO'): {nombre}")


if __name__ == "__main__":
    main()

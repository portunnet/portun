"""Iconos de Android de Portun (mipmap-*) a partir de assets/portun-1024.png (salida de rasterizar.py).

Por densidad: ic_launcher.png y ic_launcher_round.png (icono completo), ic_launcher_foreground.png (solo la puerta
de cobre, en la zona segura del icono adaptable de 108 dp) e ic_stat_logo.png (silueta blanca para la barra de
notificaciones). El fondo del icono adaptable es el color obsidiana #0E1116 (values/ic_launcher_background.xml).
"""
import pathlib
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).parent.resolve()
OUT = HERE / 'assets' / 'android'
big = Image.open(HERE / 'assets' / 'portun-1024.png').convert('RGBA')
FONDO = (14, 17, 22)

# Puerta de cobre: píxeles claramente más claros que el fondo obsidiana (el ojo de la cerradura queda transparente).
puerta = Image.new('RGBA', big.size, (0, 0, 0, 0))
src, dst = big.load(), puerta.load()
for y in range(big.height):
    for x in range(big.width):
        r, g, b, a = src[x, y]
        if a > 0 and r > 90 and r > b + 40:
            dst[x, y] = (r, g, b, a)
puerta = puerta.crop(puerta.getbbox())

def adaptable(n108):
    """Primer plano de 108 dp: la puerta ocupa ~60 dp de alto, centrada (zona segura de 66 dp)."""
    lienzo = Image.new('RGBA', (n108, n108), (0, 0, 0, 0))
    alto = round(n108 * 60 / 108)
    ancho = round(puerta.width * alto / puerta.height)
    p = puerta.resize((ancho, alto), Image.LANCZOS)
    lienzo.paste(p, ((n108 - ancho) // 2, (n108 - alto) // 2), p)
    return lienzo

def redondo(n):
    """Círculo obsidiana con la puerta al 56 % del diámetro."""
    escala = 4
    m = n * escala
    img = Image.new('RGBA', (m, m), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((0, 0, m - 1, m - 1), fill=FONDO + (255,))
    alto = round(m * 0.56)
    ancho = round(puerta.width * alto / puerta.height)
    p = puerta.resize((ancho, alto), Image.LANCZOS)
    img.paste(p, ((m - ancho) // 2, (m - alto) // 2), p)
    return img.resize((n, n), Image.LANCZOS)

def notificacion(n):
    """Silueta blanca de la puerta (Android pinta el icono de notificación con su alfa)."""
    alto = round(n * 20 / 24)
    ancho = round(puerta.width * alto / puerta.height)
    p = puerta.resize((ancho, alto), Image.LANCZOS)
    blanca = Image.new('RGBA', p.size, (255, 255, 255, 0))
    blanca.putalpha(p.getchannel('A'))
    lienzo = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    lienzo.paste(blanca, ((n - ancho) // 2, (n - alto) // 2), blanca)
    return lienzo

for nombre, n in (('mdpi', 48), ('hdpi', 72), ('xhdpi', 96), ('xxhdpi', 144), ('xxxhdpi', 192)):
    d = OUT / f'mipmap-{nombre}'
    d.mkdir(parents=True, exist_ok=True)
    big.resize((n, n), Image.LANCZOS).save(d / 'ic_launcher.png')
    redondo(n).save(d / 'ic_launcher_round.png')
    adaptable(round(n * 108 / 48)).save(d / 'ic_launcher_foreground.png')
    notificacion(round(n / 2)).save(d / 'ic_stat_logo.png')
print('escritos en', OUT)

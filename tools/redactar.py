#!/usr/bin/env python3
"""Tapa zonas de una imagen (datos sensibles). Uso: redactar.py img.png x1,y1,x2,y2 [...]"""
import sys
from PIL import Image, ImageDraw
im = Image.open(sys.argv[1]).convert("RGB"); d = ImageDraw.Draw(im)
for box in sys.argv[2:]:
    x1, y1, x2, y2 = map(int, box.split(",")); d.rectangle((x1, y1, x2, y2), fill=(200, 200, 200))
im.save(sys.argv[1])

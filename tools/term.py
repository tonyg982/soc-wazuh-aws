#!/usr/bin/env python3
"""Convierte texto de terminal en una captura PNG (ventana oscura con título).
Uso: term.py salida.png "título" archivo.txt   (o '-' para leer de stdin)"""
import sys, html
from playwright.sync_api import sync_playwright
out, title, src = sys.argv[1:4]
text = sys.stdin.read() if src == "-" else open(src, encoding="utf-8", errors="replace").read()
import re
text = re.sub(r"189\.203\.237\.61", "<TU-IP>", text)
lines = text.rstrip("\n").split("\n")[:60]
body = "\n".join(html.escape(l[:170]) for l in lines)
page = f"""<html><body style="margin:0;background:#1e1e2e">
<div style="display:inline-block;min-width:900px;font-family:'JetBrainsMono Nerd Font Mono',monospace;font-size:14px">
<div style="background:#313244;color:#cdd6f4;padding:8px 14px;font-family:sans-serif;font-size:13px">&#9679; &#9679; &#9679; &nbsp; {html.escape(title)}</div>
<pre style="margin:0;padding:14px;color:#cdd6f4;line-height:1.35">{body}</pre></div></body></html>"""
with sync_playwright() as p:
    b = p.firefox.launch(); pg = b.new_page(viewport={"width": 1000, "height": 300})
    pg.set_content(page); pg.locator("div").first.screenshot(path=out); b.close()

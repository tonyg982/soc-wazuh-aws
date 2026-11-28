#!/usr/bin/env python3
"""Capturas de la consola web de AWS usando las credenciales del CLI (federación de AWS).
Tapa la franja superior derecha (ID de cuenta y usuario). Uso: aws_console.py carpeta nombre=url [...]"""
import sys, json, time, pathlib, configparser, urllib.parse, urllib.request
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
c = configparser.ConfigParser(); c.read(pathlib.Path.home() / ".aws/credentials"); s = c["default"]
sess = json.dumps({"sessionId": s["aws_access_key_id"], "sessionKey": s["aws_secret_access_key"], "sessionToken": s["aws_session_token"]})
tok = json.load(urllib.request.urlopen("https://signin.aws.amazon.com/federation?Action=getSigninToken&Session=" + urllib.parse.quote_plus(sess), timeout=30))["SigninToken"]
first = sys.argv[2].split("=", 1)[1]
login = ("https://signin.aws.amazon.com/federation?Action=login&Issuer=lab&Destination=" + urllib.parse.quote_plus(first) + "&SigninToken=" + tok)
with sync_playwright() as p:
    b = p.firefox.launch(); pg = b.new_context(viewport={"width": 1600, "height": 900}).new_page(); pg.set_default_timeout(60000)
    pg.goto(login)
    for i, it in enumerate(sys.argv[2:]):
        name, url = it.split("=", 1)
        if i: pg.goto(url)
        time.sleep(14)
        for t in ("Accept", "Aceptar", "Decline", "Close"):   # banners
            try: pg.get_by_role("button", name=t, exact=True).first.click(timeout=1500)
            except Exception: pass
        time.sleep(2)
        f = out / f"{name}.png"; pg.screenshot(path=str(f))
        im = Image.open(f).convert("RGB"); d = ImageDraw.Draw(im); d.rectangle((1100, 0, 1600, 58), fill=(35, 47, 62))
        import re as _r
        for fr in pg.frames:
            for pat in (_r.compile(r"\d{12}"), _r.compile(r"\d{4}-\d{4}-\d{4}"), _r.compile(r"lasallebajio")):
                try:
                    for loc in fr.get_by_text(pat).all():
                        bb = loc.bounding_box()
                        if bb: d.rectangle((bb["x"] - 2, bb["y"] - 2, bb["x"] + bb["width"] + 2, bb["y"] + bb["height"] + 2), fill=(190, 190, 190))
                except Exception: pass
        im.save(f)
    b.close()

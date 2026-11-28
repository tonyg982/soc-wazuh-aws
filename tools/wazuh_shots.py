#!/usr/bin/env python3
"""Captura pantallas del dashboard de Wazuh.
Uso: wazuh_shots.py IP_WAZUH carpeta_salida nombre=ruta [nombre=ruta ...]
La contraseña se lee de scripts/secrets.env (no se sube a git)."""
import sys, re, time, pathlib
from playwright.sync_api import sync_playwright
ip, outdir, *items = sys.argv[1:]
root = pathlib.Path(__file__).resolve().parent.parent
pw = re.search(r'"(.*)"', (root / "scripts/secrets.env").read_text()).group(1)
pathlib.Path(outdir).mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.firefox.launch()
    ctx = b.new_context(ignore_https_errors=True, viewport={"width": 1600, "height": 900})
    pg = ctx.new_page(); pg.set_default_timeout(60000)
    pg.goto(f"https://{ip}/app/login"); pg.get_by_placeholder("Username").wait_for(); time.sleep(3)
    pg.screenshot(path=f"{outdir}/00_login.png")
    pg.get_by_placeholder("Username").fill("admin"); pg.get_by_placeholder("Password").fill(pw)
    pg.get_by_placeholder("Password").press("Enter"); pg.wait_for_load_state("networkidle"); time.sleep(8)
    for it in items:
        name, path = it.split("=", 1)
        path, _, query = path.partition("|")   # opcional: ruta|consulta DQL
        pg.goto(f"https://{ip}{path}"); pg.wait_for_load_state("networkidle"); time.sleep(10)
        if query:
            box = pg.locator("textarea.osdQueryBar__textarea").first; box.click(); box.fill(query); box.press("Enter"); time.sleep(8)
        pg.screenshot(path=f"{outdir}/{name}.png")
    b.close()

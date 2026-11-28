#!/usr/bin/env python3
"""Arma el video demostrativo: diapositivas con subtítulos + recorrido en vivo del dashboard de Wazuh.
Uso: video.py IP_WAZUH   (salida: video/demo_soc_wazuh.mp4)"""
import sys, re, time, subprocess, pathlib, shutil
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ip = sys.argv[1]
R = pathlib.Path(__file__).resolve().parent.parent
W, H = 1600, 900
tmp = R / "video" / "_tmp"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
F = lambda s, b=False: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", s)

def slide(name, title, caption, img=None):
    im = Image.new("RGB", (W, H), (24, 28, 40)); d = ImageDraw.Draw(im)
    d.text((40, 24), title, font=F(34, True), fill=(255, 255, 255))
    if img:
        pic = Image.open(R / img).convert("RGB"); pic.thumbnail((W - 80, H - 230))
        im.paste(pic, ((W - pic.width) // 2, 90))
    else:
        d.text((40, 300), caption.split("|")[0], font=F(44, True), fill=(120, 190, 255))
    d.rectangle((0, H - 120, W, H), fill=(10, 12, 20))
    for i, line in enumerate(caption.split("|")[1:] if not img else caption.split("|")):
        d.text((40, H - 105 + i * 38), line, font=F(26), fill=(235, 235, 235))
    p = tmp / f"{name}.png"; im.save(p); return p

def clip(png, secs, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(secs), "-i", str(png), "-vf", "fps=25,format=yuv420p",
                    "-c:v", "libx264", str(out)], check=True)

parts = []
def add_slide(name, secs, *a, **k):
    out = tmp / f"{name}.mp4"; clip(slide(name, *a, **k), secs, out); parts.append(out)

add_slide("00", 6, "Operación de un SOC básico en AWS con Wazuh", "SOC con Wazuh en AWS|Seguridad en la nube y entornos virtualizados|Demostración: red, SIEM, agente, CloudTrail y análisis de eventos")
add_slide("01", 7, "Arquitectura", "VPC con subred pública, NACL y 2 Security Groups. EC2-01 (Wazuh) y EC2-02 (agente).|CloudTrail guarda en un bucket S3 privado; el módulo AWS de Wazuh lo lee con el rol de la instancia.", "img/arquitectura_wazuh.png")
for i, (n, c) in enumerate([("01_vpc_subred", "Fase 1: VPC 10.20.0.0/16 y subred pública 10.20.1.0/24 creadas con la CLI de AWS."),
                            ("03_nacl", "Fase 1: la NACL (sin estado) solo permite SSH/HTTPS/HTTP desde la IP del administrador."),
                            ("04_security_groups", "Fase 1: Security Groups. Los puertos 1514 y 1515 solo se abren entre los dos servidores."),
                            ("05_instancias", "Fase 1: dos EC2 (t3.large para Wazuh, t3.micro para el agente) con IMDSv2 obligatorio.")]):
    add_slide(f"02_{i}", 7, "Fase 1: infraestructura base", c, f"img/fase1/{n}.png")
add_slide("03", 7, "Fase 2: servidor SIEM", "Wazuh Indexer, Manager, Dashboard y Filebeat activos; dashboard por HTTPS (443).", "img/fase2/02_servicios.png")

# ---- recorrido en vivo ----
pw = re.search(r'"(.*)"', (R / "scripts/secrets.env").read_text()).group(1)
CAP = """(t)=>{let d=document.getElementById('cap');if(!d){d=document.createElement('div');d.id='cap';
d.style.cssText='position:fixed;left:0;right:0;bottom:0;z-index:99999;background:rgba(10,12,20,.92);color:#fff;font:26px sans-serif;padding:16px 30px';document.body.appendChild(d)}d.textContent=t}"""
rec = tmp / "rec"
with sync_playwright() as p:
    b = p.firefox.launch()
    ctx = b.new_context(ignore_https_errors=True, viewport={"width": W, "height": H}, record_video_dir=str(rec), record_video_size={"width": W, "height": H})
    pg = ctx.new_page(); pg.set_default_timeout(60000)
    def cap(t, secs):
        pg.evaluate(CAP, t); time.sleep(secs)
    def go(path, wait=9):
        pg.goto(f"https://{ip}{path}"); pg.wait_for_load_state("networkidle"); time.sleep(wait)
    pg.goto(f"https://{ip}/app/login"); pg.get_by_placeholder("Username").wait_for(); time.sleep(2)
    cap("Fase 2: acceso HTTPS al dashboard de Wazuh (EC2-01)", 3)
    pg.get_by_placeholder("Username").fill("admin"); pg.get_by_placeholder("Password").fill(pw); pg.get_by_placeholder("Password").press("Enter"); time.sleep(12)
    go("/app/endpoints-summary"); cap("Fase 3: el agente ec2-02-agente está activo y reportando", 7)
    go("/app/file-integrity-monitoring#/overview/?tab=fim&tabView=events&agentId=001", 10); cap("Fase 3: FIM en tiempo real - archivo creado, modificado y eliminado en /var/www/html", 9)
    go("/app/threat-hunting#/overview/?tab=general&tabView=events&agentId=001", 6)
    box = pg.locator("textarea.osdQueryBar__textarea").first; box.click(); box.fill("rule.id:(5710 or 5712)"); box.press("Enter"); time.sleep(7)
    cap("Fase 3: intentos de login SSH con usuarios inexistentes; la regla 5712 detecta fuerza bruta (nivel 10)", 9)
    go("/app/amazon-web-services#/overview/?tab=aws&tabView=events&agentId=000", 10); cap("Fase 4: eventos de CloudTrail (S3) leídos por el módulo AWS de Wazuh", 6)
    cap("Cambios de Security Group hechos con aws-cli quedan auditados: Create, Authorize, Revoke, Delete", 9)
    go("/app/threat-hunting#/overview/?tab=general", 12); cap("Fase 5: vista global - ambas fuentes (sistema operativo y AWS) en un solo SIEM", 8)
    ctx.close(); b.close()
vid = next(rec.glob("*.webm"))
live = tmp / "live.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-vf", f"scale={W}:{H},fps=25,format=yuv420p", "-c:v", "libx264", str(live)], check=True)
parts.append(live)

add_slide("10", 7, "Fase 4: CloudTrail y S3", "Trail multi-región con eventos de administración hacia un bucket S3 privado y cifrado.", "img/fase4/01_trail.png")
add_slide("11", 7, "Fase 4: módulo AWS de Wazuh", "El módulo lee el bucket usando el rol de la instancia (LabInstanceProfile), sin llaves.", "img/fase4/03_modulo_aws_wazuh.png")
add_slide("12", 7, "Fase 5: análisis - FIM", "Evidencia: ruta, usuario, hash antes/después y diff del archivo. Técnica MITRE: Stored Data Manipulation.", "img/fase5/03_detalle_fim.png")
add_slide("13", 7, "Fase 5: análisis - CloudTrail", "Quién (rol voclabs), desde dónde (aws-cli) y qué cambió (SSH abierto a 0.0.0.0/0).", "img/fase5/04_detalle_cloudtrail.png")
add_slide("14", 8, "Conclusiones", "Conclusiones|Un solo SIEM correlaciona el sistema operativo y la nube.|Controles: acceso por IP /32, NACL + SG, IMDSv2, bucket privado, alertas de cambios de SG.")
lst = tmp / "list.txt"; lst.write_text("".join(f"file '{x}'\n" for x in parts))
out = R / "video" / "demo_soc_wazuh.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
print("video:", out)

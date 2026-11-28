#!/usr/bin/env python3
"""Video demostrativo v2: recorrido EN VIVO por la consola de AWS y por Wazuh, con un círculo amarillo
que sigue al mouse y marca cada clic. Tapa el ID de cuenta y el usuario durante la grabación.
Uso: video2.py IP_WAZUH   ->   video/demo_soc_wazuh.mp4"""
import sys, re, json, time, pathlib, shutil, subprocess, configparser, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ip = sys.argv[1]
R = pathlib.Path(__file__).resolve().parent.parent
W, H = 1600, 900
tmp = R / "video" / "_tmp"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
F = lambda s, b=False: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", s)
state = dict(re.findall(r'(\w+)="(.*)"', (R / "scripts/state.env").read_text()))
pw = re.search(r'"(.*)"', (R / "scripts/secrets.env").read_text()).group(1)

# ---------- diapositivas ----------
def slide(name, title, caption, img=None):
    im = Image.new("RGB", (W, H), (24, 28, 40)); d = ImageDraw.Draw(im)
    d.text((40, 24), title, font=F(34, True), fill=(255, 255, 255))
    lines = caption.split("|")
    if img:
        pic = Image.open(R / img).convert("RGB"); pic.thumbnail((W - 80, H - 230)); im.paste(pic, ((W - pic.width) // 2, 90))
    else:
        d.text((40, 300), lines[0], font=F(44, True), fill=(120, 190, 255)); lines = lines[1:]
    d.rectangle((0, H - 120, W, H), fill=(10, 12, 20))
    for i, l in enumerate(lines): d.text((40, H - 105 + i * 38), l, font=F(26), fill=(235, 235, 235))
    p = tmp / f"{name}.png"; im.save(p); return p

parts = []
def add_slide(name, secs, *a, **k):
    out = tmp / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(secs), "-i", str(slide(name, *a, **k)),
                    "-vf", "fps=25,format=yuv420p", "-c:v", "libx264", str(out)], check=True)
    parts.append(out)

add_slide("00", 6, "Operación de un SOC básico en AWS con Wazuh", "SOC con Wazuh en AWS|Seguridad en la nube y entornos virtualizados|Demostración en vivo: consola de AWS y panel de Wazuh. El círculo amarillo marca cada clic.")
add_slide("01", 7, "Arquitectura", "Dos servidores en una red privada de AWS: uno con Wazuh (el vigilante) y otro vigilado.|CloudTrail anota todo lo que se hace en la cuenta y Wazuh lee esas notas desde un bucket S3.", "img/arquitectura_wazuh.png")

# ---------- JS: círculo amarillo + tapado de datos sensibles ----------
INIT = r"""
(()=>{
 if(window.__v2) return; window.__v2=1;
 const go=()=>{
  const c=document.createElement('div');
  c.style.cssText='position:fixed;left:0;top:0;width:38px;height:38px;border-radius:50%;background:rgba(255,215,0,.40);border:4px solid #ffd400;box-shadow:0 0 12px #ffd400;pointer-events:none;z-index:2147483647;display:none;transform:translate(-50%,-50%)';
  document.documentElement.appendChild(c);
  ['mousemove','pointermove','mouseover','mousedown','mouseup','click'].forEach(t=>addEventListener(t,e=>{c.style.display='block';c.style.left=e.clientX+'px';c.style.top=e.clientY+'px'},true));
  addEventListener('mousedown',e=>{const r=document.createElement('div');
   r.style.cssText='position:fixed;left:'+e.clientX+'px;top:'+e.clientY+'px;width:38px;height:38px;border-radius:50%;border:5px solid #ff9800;pointer-events:none;z-index:2147483646';
   document.documentElement.appendChild(r);
   r.animate([{transform:'translate(-50%,-50%) scale(.6)',opacity:1},{transform:'translate(-50%,-50%) scale(3)',opacity:0}],{duration:700}).onfinish=()=>r.remove();
   c.style.background='rgba(255,140,0,.75)';setTimeout(()=>c.style.background='rgba(255,215,0,.40)',250)},true);
  if(location.hostname.includes('console.aws.amazon.com')){
   const b=document.createElement('div');b.style.cssText='position:fixed;right:0;top:0;width:520px;height:58px;background:#232f3e;z-index:2147483645;pointer-events:none';
   document.documentElement.appendChild(b);}
  const re=/\b\d{12}\b|\b\d{4}-\d{4}-\d{4}\b|[\w.=+-]+@[\w.-]+\.[a-z]{2,}/;
  setInterval(()=>{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
   while(n=w.nextNode()){if(re.test(n.nodeValue)&&n.parentElement&&n.parentElement.tagName!=='SCRIPT'&&n.parentElement.tagName!=='STYLE'){
     n.parentElement.style.setProperty('background','#bdbdbd','important');n.parentElement.style.setProperty('color','#bdbdbd','important');}}},900);
 };
 if(document.readyState==='loading') addEventListener('DOMContentLoaded',go); else go();
})();
"""
CAP = """(t)=>{let d=document.getElementById('cap');if(!d){d=document.createElement('div');d.id='cap';
d.style.cssText='position:fixed;left:0;right:0;bottom:0;z-index:2147483640;background:rgba(10,12,20,.93);color:#fff;font:26px sans-serif;padding:16px 30px';document.documentElement.appendChild(d)}d.textContent=t}"""

# ---------- recorrido en vivo ----------
c = configparser.ConfigParser(); c.read(pathlib.Path.home() / ".aws/credentials"); s = c["default"]
sess = json.dumps({"sessionId": s["aws_access_key_id"], "sessionKey": s["aws_secret_access_key"], "sessionToken": s["aws_session_token"]})
tok = json.load(urllib.request.urlopen("https://signin.aws.amazon.com/federation?Action=getSigninToken&Session=" + urllib.parse.quote_plus(sess), timeout=30))["SigninToken"]
CON = "https://us-east-1.console.aws.amazon.com"
def login_url(dest): return "https://signin.aws.amazon.com/federation?Action=login&Issuer=lab&Destination=" + urllib.parse.quote_plus(dest) + "&SigninToken=" + tok

rec = tmp / "rec"
with sync_playwright() as p:
    b = p.firefox.launch()
    ctx = b.new_context(ignore_https_errors=True, viewport={"width": W, "height": H}, record_video_dir=str(rec), record_video_size={"width": W, "height": H})
    ctx.add_init_script(INIT)
    pg = ctx.new_page(); pg.set_default_timeout(30000)
    pos = [800, 450]
    def cap(t, secs=0): pg.evaluate(CAP, t); time.sleep(secs)
    def mv(x, y, steps=8):
        pg.mouse.move(x, y, steps=steps); time.sleep(.9); pg.mouse.move(x + 1, y + 1); time.sleep(.2); pg.mouse.move(x, y); time.sleep(.5); pos[:] = [x, y]
    BOX = "e=>{let n=e;while(n&&(n.getBoundingClientRect().width<2||n.getBoundingClientRect().height<2))n=n.parentElement;if(!n)return null;const r=n.getBoundingClientRect();return [r.x,r.y,r.width,r.height]}"
    def click(loc, wait=1.5, idx=0):
        try:
            r = loc.nth(idx).evaluate(BOX, timeout=5000)
            x, y = r[0] + r[2] / 2, r[1] + r[3] / 2
            mv(x, y); time.sleep(.3); pg.mouse.click(x, y); time.sleep(wait); return True
        except Exception as e:
            print("  (clic omitido)", str(e)[:70]); return False
    def goto(url, wait=11):
        pg.goto(url); time.sleep(wait); mv(pos[0], pos[1], 2)
    def typ(text, delay=70): pg.keyboard.type(text, delay=delay)
    def click_row(t, wait=3, first=False, x=278):
        ys = []
        for fr in pg.frames:
            try: locs = fr.get_by_text(t).all()
            except Exception: continue
            for l in locs:
                try: bb = l.bounding_box(timeout=1500)
                except Exception: continue
                if bb and 250 < bb["y"] < 800 and bb["x"] > 240: ys.append(bb["y"] + bb["height"] / 2)
        if not ys: print("  (fila no encontrada)", t); time.sleep(wait); return False
        y = min(ys) if first else max(ys)
        mv(x, y); time.sleep(.3); pg.mouse.click(x, y); time.sleep(wait); return True

    # ----- Consola de AWS -----
    pg.goto(login_url(f"{CON}/vpcconsole/home?region=us-east-1#vpcs:search=vpc-soc")); time.sleep(13); mv(900, 400, 3)
    cap("Consola de AWS: la red (VPC) del proyecto, creada con la línea de comandos", 3)
    click_row("vpc-soc", 3)
    for url, txt, wait, key in [
        (f"{CON}/vpcconsole/home?region=us-east-1#subnets:search=subnet-publica", "La subred pública, donde viven los dos servidores", 3, "subnet-publica"),
        (f"{CON}/vpcconsole/home?region=us-east-1#RouteTables:search=rt-publica", "La tabla de rutas: el tráfico a Internet sale por el Internet Gateway", 3, "rt-publica"),
        (f"{CON}/vpcconsole/home?region=us-east-1#acls:search=nacl-soc", "La NACL: primer filtro de seguridad, a nivel de subred", 3, "nacl-soc"),
        (f"{CON}/vpcconsole/home?region=us-east-1#securityGroups:search=soc-", "Los Security Groups: segundo filtro, uno por servidor", 4, "soc-wazuh")]:
        goto(url, 10); cap(txt); click_row(key, wait)
    goto(f"{CON}/ec2/home?region=us-east-1#Instances:search=ec2-0", 15); cap("Los dos servidores: ec2-01-wazuh (el vigilante) y ec2-02-agente (el vigilado)", 2)
    click_row("ec2-01-wazuh", 4, x=284)
    goto(f"{CON}/cloudtrailv2/home?region=us-east-1#/trails", 11); cap("CloudTrail: el trail que anota todo lo que se hace en la cuenta", 2)
    click_row("trail-soc", 3, x=286)
    goto(f"{CON}/cloudtrailv2/home?region=us-east-1#/events?EventName=AuthorizeSecurityGroupIngress", 12)
    cap("Historial: aquí queda quién abrió un puerto del Security Group y cuándo", 3)
    click_row("AuthorizeSecurityGro", 4, first=True, x=265)
    goto(f"https://us-east-1.console.aws.amazon.com/s3/buckets/{state['BUCKET']}?region=us-east-1&tab=permissions", 12)
    cap("El bucket S3 donde CloudTrail guarda sus registros: privado, sin acceso público", 3)
    pg.mouse.wheel(0, 500); time.sleep(3)

    # ----- Wazuh -----
    goto(f"https://{ip}/app/login", 9)
    cap("Panel de Wazuh (el SIEM): entramos por HTTPS", 1)
    click(pg.get_by_placeholder("Username"), .6); typ("admin")
    click(pg.get_by_placeholder("Password"), .6); typ(pw, 40)
    click(pg.get_by_text("Log in", exact=True), 12)
    goto(f"https://{ip}/app/endpoints-summary", 9); cap("El agente del servidor vigilado está conectado y activo", 2)
    click(pg.get_by_text("ec2-02-agente").first, 6)
    goto(f"https://{ip}/app/file-integrity-monitoring#/overview/?tab=fim&tabView=events&agentId=001", 11)
    cap("Vigilancia de archivos: Wazuh vio que un archivo apareció, cambió y fue borrado", 3)
    click(pg.locator('[data-test-subj="docTableExpandToggleColumn"]'), 6)
    goto(f"https://{ip}/app/threat-hunting#/overview/?tab=general&tabView=events&agentId=001", 11)
    cap("Intentos de entrar por SSH con usuarios que no existen: se filtran las alertas", 1)
    click(pg.locator("textarea.osdQueryBar__textarea"), .8); typ("rule.id:(5710 or 5712)", 60); pg.keyboard.press("Enter"); time.sleep(7)
    cap("La regla 5712 (nivel 10) detecta fuerza bruta al juntar muchos intentos seguidos", 6)
    goto(f"https://{ip}/app/amazon-web-services#/overview/?tab=aws&tabView=events&agentId=000", 12)
    cap("Los registros de CloudTrail llegan a Wazuh: cada cambio en la cuenta es una alerta", 3)
    click(pg.locator('[data-test-subj="docTableExpandToggleColumn"]'), 6)
    goto(f"https://{ip}/app/threat-hunting#/overview/?tab=general", 12); cap("Vista general: el sistema operativo y AWS en un solo lugar", 3)
    pg.mouse.wheel(0, 500); time.sleep(5)
    ctx.close(); b.close()

vid = next(rec.glob("*.webm")); live = tmp / "live.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-vf", f"scale={W}:{H},fps=25,format=yuv420p", "-c:v", "libx264", str(live)], check=True)
parts.append(live)
add_slide("10", 8, "Qué se detectó con la prueba del archivo", "Wazuh guarda la huella del archivo antes y después y la línea que cambió (técnica MITRE: manipulación de datos).", "img/fase5/03_detalle_fim.png")
add_slide("11", 8, "Qué se detectó en la nube", "Quién (rol voclabs), con qué herramienta (aws-cli) y qué cambió: SSH abierto a todo Internet.", "img/fase5/04_detalle_cloudtrail.png")
add_slide("12", 9, "Conclusiones", "Conclusiones|Un solo SIEM junta lo que pasa en el servidor y lo que pasa en la cuenta de AWS.|Controles: acceso solo desde una IP, dos filtros de red, bucket privado y alertas de cambios.")
lst = tmp / "list.txt"; lst.write_text("".join(f"file '{x}'\n" for x in parts))
out = R / "video" / "demo_soc_wazuh.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
print("video:", out)

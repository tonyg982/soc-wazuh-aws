import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
fig,ax=plt.subplots(figsize=(16,9.6)); ax.set_xlim(0,160); ax.set_ylim(0,96); ax.axis("off")
AWS="#232F3E"; ORG="#ED7100"; GRN="#7AA116"; PUR="#8C4FFF"; RED="#DD344C"; BLU="#147EBA"
def box(x,y,w,h,label,ec,fc="none",ls="-",lw=2,fs=10,tc=None,lab_pos="tl"):
    ax.add_patch(Rectangle((x,y),w,h,ec=ec,fc=fc,ls=ls,lw=lw))
    ax.text(x+1.2,y+h-1.2,label,fontsize=fs,color=tc or ec,va="top",ha="left",fontweight="bold")
def node(x,y,w,h,title,sub,color):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.3,rounding_size=1.2",ec=color,fc="white",lw=2.2))
    ax.add_patch(Rectangle((x,y+h-4.2),w,4.2,ec=color,fc=color,lw=0))
    ax.text(x+w/2,y+h-2.1,title,color="white",fontsize=9.5,ha="center",va="center",fontweight="bold")
    ax.text(x+w/2,y+(h-4.2)/2,sub,color=AWS,fontsize=8.3,ha="center",va="center")
def arrow(p,q,txt="",color=AWS,ls="-",off=(0,1.6),rad=0.0,fs=8):
    ax.annotate("",xy=q,xytext=p,arrowprops=dict(arrowstyle="-|>",color=color,lw=1.9,ls=ls,connectionstyle=f"arc3,rad={rad}"))
    if txt: ax.text((p[0]+q[0])/2+off[0],(p[1]+q[1])/2+off[1],txt,fontsize=fs,color=color,ha="center",va="bottom",fontweight="bold",bbox=dict(fc="white",ec="none",pad=0.8,alpha=0.9))
ax.text(80,94,"Arquitectura propuesta: SOC básico en AWS con Wazuh (SIEM)",fontsize=15,ha="center",fontweight="bold",color=AWS)
ax.text(80,91.2,"Seguridad en la nube y entornos virtualizados  |  Proyecto final  |  AWS Learner Lab, región us-east-1",fontsize=9.5,ha="center",color="#555")
box(1,2,158,86,"Nube AWS (cuenta Learner Lab)",AWS,lw=2.5,fs=11)
box(4,5,150,78,"Región us-east-1",BLU,ls="--",fs=10)
# VPC
box(7,9,112,55,"VPC  10.20.0.0/16",GRN,lw=2.2,fs=10.5)
box(11,13,82,47,"Subred pública  10.20.1.0/24",GRN,ls="--",fs=9.5)
ax.add_patch(Rectangle((11,13),82,47,ec=RED,fc="none",lw=1.4,ls=":")); ax.text(92,14.2,"NACL personalizada: SSH/HTTPS solo desde la IP del administrador",fontsize=7.8,color=RED,ha="right",va="bottom",fontweight="bold")
node(15,28,34,22,"EC2-01  Wazuh SIEM","Amazon Linux 2023\nWazuh Server + Indexer + Dashboard\nEBS gp3 50 GiB\nPerfil: LabInstanceProfile",ORG)
node(55,28,34,22,"EC2-02  Servidor monitoreado","Amazon Linux 2023 + Apache (sitio web)\nWazuh Agent\nEBS gp3 10 GiB\nCapacidad: FIM + registros SSH",ORG)
ax.text(32,26,"SG-wazuh",fontsize=9,color=RED,ha="center",fontweight="bold",bbox=dict(fc="#FDECEE",ec=RED,pad=2))
ax.text(72,26,"SG-agente",fontsize=9,color=RED,ha="center",fontweight="bold",bbox=dict(fc="#FDECEE",ec=RED,pad=2))
ax.text(32,23.2,"22 y 443 desde la IP del admin\n1514 y 1515 desde SG-agente",fontsize=7.6,ha="center",va="top",color=AWS)
ax.text(72,23.2,"22 y 80 desde la IP del admin\nsalida libre hacia SG-wazuh",fontsize=7.6,ha="center",va="top",color=AWS)
arrow((55,39),(49,39),"1514/1515\neventos del agente",PUR,off=(0,1.2),fs=7.6)
node(96,13,21,11,"Tabla de rutas","0.0.0.0/0 → IGW\n10.20.0.0/16 → local",BLU)
node(108,30,22,12,"Internet Gateway","Entrada y salida\na Internet",PUR)
arrow((89,36),(108,36),"",PUR)
node(124,50,28,14,"Administrador","HTTPS :443 al dashboard\nSSH :22 (solo su IP /32)",AWS)
arrow((138,50),(124,42),"",AWS)
# servicios regionales fuera de la VPC
node(124,68,28,12,"API de AWS","Acciones administrativas\n(consola, CLI)",AWS)
node(90,68,30,12,"AWS CloudTrail","Trail de eventos\nde administración",RED)
node(45,68,30,12,"Amazon S3","Bucket privado\n(registros de CloudTrail)",GRN)
arrow((124,74),(120,74),"",AWS); arrow((90,74),(75,74),"entrega de logs",RED,off=(0,1.2),fs=7.6)
arrow((55,68),(36,50.5),"módulo AWS de Wazuh\n(lee el bucket con el rol\nde la instancia)",GRN,off=(19,-4),fs=7.6)
# fila de leyenda
ax.text(8,6.3,"Flujo 1: EC2-02 (agente) → EC2-01 (Wazuh)    |    Flujo 2: acciones en AWS → CloudTrail → S3 → módulo AWS de Wazuh    |    Sin IP elástica ni NAT Gateway (control de costos)",fontsize=8.2,color=AWS)
plt.savefig("img/arquitectura_wazuh.png",dpi=140,bbox_inches="tight",facecolor="white")

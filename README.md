# SOC básico en AWS con Wazuh

Proyecto final de **Seguridad en la nube y entornos virtualizados** (La Salle Bajío, Mtro. Oscar Augusto Moreno Ortega).
Se despliega un **SIEM (Wazuh)** en AWS Learner Lab y se le conectan dos fuentes de información:

1. **Un servidor EC2** con el agente de Wazuh (integridad de archivos y registros de SSH).
2. **CloudTrail → S3**, leído por el módulo AWS de Wazuh (quién hizo qué en la cuenta).

Todo se hizo con la **CLI de AWS** y scripts reproducibles (carpeta [`scripts/`](scripts/)). Cada ejecución guarda su bitácora en [`logs/`](logs/).

> **Video de demostración:** [`video/demo_soc_wazuh.mp4`](video/demo_soc_wazuh.mp4) (3 min, con subtítulos).

## Contenido

1. [Arquitectura](#arquitectura)
2. [Requisitos y costos](#requisitos-y-costos)
3. [Fase 1. Infraestructura base](#fase-1-infraestructura-base)
4. [Fase 2. Servidor SIEM (Wazuh)](#fase-2-servidor-siem-wazuh)
5. [Fase 3. Agente en EC2-02 y alertas](#fase-3-agente-en-ec2-02-y-alertas)
6. [Fase 4. CloudTrail → S3 → Wazuh](#fase-4-cloudtrail--s3--wazuh)
7. [Fase 5. Investigación y auditoría](#fase-5-investigación-y-auditoría)
8. [Evidencia en la consola de AWS](#evidencia-en-la-consola-web-de-aws)
9. [Problemas encontrados](#problemas-encontrados-y-cómo-se-resolvieron)
10. [Cómo reproducirlo y limpiar](#cómo-reproducirlo-y-limpiar)

## Arquitectura

![Arquitectura](img/arquitectura_wazuh.png)

- El administrador entra solo desde **su IP (/32)** por SSH (22), HTTPS (443) y HTTP (80).
- Dentro de la VPC `10.20.0.0/16` hay una subred pública con dos servidores: **EC2-01** (Wazuh Server + Indexer + Dashboard) y **EC2-02** (sitio Apache + agente).
- Los puertos **1514/1515** de Wazuh solo se abren **entre los dos servidores** (Security Group a Security Group).
- **CloudTrail** guarda los eventos de administración en un **bucket S3 privado**; el módulo AWS de Wazuh lo lee con el **rol de la instancia** (`LabInstanceProfile`), sin llaves.
- Sin IP elástica ni NAT Gateway (no hacen falta y cuestan).

## Requisitos y costos

| Recurso | Detalle |
| --- | --- |
| Cuenta | AWS Learner Lab (créditos limitados), región `us-east-1` |
| Herramientas locales | AWS CLI v2, `ssh`, `bash` |
| EC2-01 | `t3.large` (2 vCPU, 8 GiB; el Learner Lab no permite tipos mayores), 50 GiB gp3 |
| EC2-02 | `t3.micro`, 10 GiB gp3 |
| Costo aproximado | menos de 2 USD en total; las instancias se apagan al terminar cada sesión |

## Fase 1. Infraestructura base

Script: [`scripts/01-red.sh`](scripts/01-red.sh) y [`scripts/02-instancias.sh`](scripts/02-instancias.sh). Los valores (rangos, tamaños) están en [`scripts/config.env`](scripts/config.env).

**Paso 1.1. VPC y subred pública.**
Se crea la VPC `10.20.0.0/16` con DNS habilitado y la subred `10.20.1.0/24` que asigna IP pública al lanzar.

![VPC y subred](img/fase1/01_vpc_subred.png)

**Paso 1.2. Internet Gateway y tabla de rutas.**
La ruta `0.0.0.0/0` apunta al Internet Gateway; la local `10.20.0.0/16` queda por defecto.

![Rutas e IGW](img/fase1/02_rutas_igw.png)

**Paso 1.3. NACL (filtro de subred, sin estado).**
Como la NACL no recuerda conexiones, se permiten explícitamente entrada y respuesta. SSH, HTTPS y HTTP solo desde la IP del administrador; 1514/1515 solo dentro de la subred.

![NACL](img/fase1/03_nacl.png)

**Paso 1.4. Security Groups (filtro por servidor, con estado).**
Uno por instancia. `soc-wazuh` acepta 1514/1515 únicamente desde `soc-agente`.

![Security Groups](img/fase1/04_security_groups.png)

**Paso 1.5. Llave SSH y las dos EC2.**
Llave `ed25519`, Amazon Linux 2023, **IMDSv2 obligatorio**, perfil `LabInstanceProfile`.

![Instancias](img/fase1/05_instancias.png)

**Paso 1.6. Conectividad comprobada.**
SSH funciona y el servidor sale a Internet (necesario para instalar Wazuh).

![SSH y conectividad](img/fase1/06_ssh_conectividad.png)

## Fase 2. Servidor SIEM (Wazuh)

Instalación con el instalador asistido de Wazuh 4.14 en EC2-01 (tarda unos 9 minutos):

```bash
curl -sO https://packages.wazuh.com/4.14/wazuh-install.sh
sudo bash wazuh-install.sh -a        # Indexer + Server + Dashboard en un solo equipo
```

**Paso 2.1. Servicios activos.** Indexer, Manager, Dashboard y Filebeat en `active`; puertos 443, 1514, 1515 y 55000 en escucha.

![Servicios](img/fase2/02_servicios.png)

**Paso 2.2. Acceso HTTPS al dashboard.** `https://<IP-pública-de-EC2-01>` (certificado autofirmado).

![Login](img/fase2/00_login.png)

**Paso 2.3. Comprobaciones internas del dashboard.** API, versión y patrones de índice en verde.

![Dashboard](img/fase2/01_dashboard.png)

**Paso 2.4. Vista general.** Agente activo y alertas por severidad.

![Overview](img/fase2/03_overview.png)

## Fase 3. Agente en EC2-02 y alertas

Script: [`scripts/03-agente.sh`](scripts/03-agente.sh). Instala Apache (el sitio a vigilar), el agente de Wazuh con la **misma versión que el servidor**, lo registra con la IP privada de EC2-01 y activa **FIM en tiempo real** sobre `/var/www/html`:

```xml
<directories realtime="yes" check_all="yes" report_changes="yes">/var/www/html</directories>
```

**Paso 3.1. Agente registrado y activo.**

![Agente conectado](img/fase3/01_agente_conectado.png)

**Paso 3.2. Configuración en EC2-02.** Servidor apuntando a `10.20.1.63` y FIM en tiempo real iniciado.

![Agente EC2-02](img/fase3/02_agente_ec2_02.png)

**Paso 3.3. Agente visible en el dashboard.**

![Agentes](img/fase3/01_agentes.png)

**Paso 3.4. Pruebas que generan alertas** ([`scripts/04-pruebas-agente.sh`](scripts/04-pruebas-agente.sh) y [`scripts/08-demo-eventos.sh`](scripts/08-demo-eventos.sh)):

- *Integridad de archivos:* se modifica `index.html` y se crea/cambia/borra un `backdoor.php`.
- *Fuerza bruta SSH:* 10 a 12 intentos con usuarios inexistentes desde el equipo del administrador.

**Paso 3.5. Alertas recibidas en el manager.**

![Alertas en el manager](img/fase3/03_alertas_manager.png)

**Paso 3.6. FIM en el dashboard.**

![FIM](img/fase3/02_fim.png)

**Paso 3.7. Eventos de seguridad (Threat Hunting).**

![Threat Hunting](img/fase3/03_eventos_seguridad.png)

## Fase 4. CloudTrail → S3 → Wazuh

**Paso 4.1. Bucket privado y trail.** [`scripts/05-cloudtrail.sh`](scripts/05-cloudtrail.sh) crea un bucket con bloqueo de acceso público, cifrado AES-256 y una política que solo permite escribir a CloudTrail; después un trail multi-región con eventos de administración y validación de archivos.

![Trail](img/fase4/01_trail.png)
![Bucket privado](img/fase4/02_bucket_privado.png)

**Paso 4.2. Módulo AWS de Wazuh.** [`scripts/07-wazuh-aws.sh`](scripts/07-wazuh-aws.sh) agrega este bloque en `ossec.conf` de EC2-01. No lleva llaves: usa el rol de la instancia.

![Módulo AWS](img/fase4/03_modulo_aws_wazuh.png)

**Paso 4.3. Eventos de administración permitidos.** [`scripts/06-eventos-aws.sh`](scripts/06-eventos-aws.sh) crea un Security Group de prueba, le abre el puerto 22 a todo Internet, lo revierte y lo borra, y etiqueta una instancia. Es justo el tipo de cambio riesgoso que un SOC debe notar.

**Paso 4.4. Alertas de CloudTrail en Wazuh.** Regla `80202` por cada evento, con `aws-cli` como origen.

![Alertas CloudTrail](img/fase4/04_alertas_cloudtrail.png)

**Paso 4.5. Módulo de Amazon Web Services en el dashboard.**

![Dashboard AWS](img/fase4/05_modulo_aws.png)

**Paso 4.6. Eventos de CloudTrail.**

![Eventos AWS](img/fase4/06_eventos_aws.png)

## Fase 5. Investigación y auditoría

### Hallazgos

| # | Fuente | Evento | Regla Wazuh | Origen real | Qué significa |
| --- | --- | --- | --- | --- | --- |
| 1 | Agente (FIM) | `index.html` cambió | 550 (nivel 7) | Prueba: `sudo` por SSH como `ec2-user` | Alguien alteró el sitio (defacement). Wazuh guarda hash antes/después y el cambio exacto |
| 2 | Agente (FIM) | `backdoor.php` creado, modificado y borrado | 554, 550, 553 | Prueba | Patrón típico de una *web shell*: aparece, se usa y se borra para ocultarse |
| 3 | Agente (logs SSH) | Logins con usuarios inexistentes | 5710 (nivel 5) y 5712 (nivel 10) | Prueba desde la IP del administrador | Intento de adivinar usuarios. La regla 5712 correlaciona muchos intentos seguidos |
| 4 | CloudTrail | `CreateSecurityGroup`, `AuthorizeSecurityGroupIngress` (0.0.0.0/0), `RevokeSecurityGroupIngress`, `DeleteSecurityGroup`, `CreateTags` | 80202 (nivel 3) | Rol `voclabs`, `aws-cli` | Un cambio administrativo expuso un puerto al mundo y luego se revirtió. Queda quién, cuándo y desde qué herramienta |

**Hallazgo 1 y 2. Integridad de archivos.** El cambio se detectó en tiempo real por el modo `realtime`.

![Detalle FIM](img/fase5/03_detalle_fim.png)
![Eventos FIM](img/fase5/02_fim_cambio.png)

**Hallazgo 3. Fuerza bruta SSH.** Muchas alertas de nivel 5 se agrupan en una de nivel 10.

![SSH fuerza bruta](img/fase5/01_ssh_fuerza_bruta.png)

**Hallazgo 4. Cambio de red en la nube.** El evento de CloudTrail muestra identidad, herramienta y el rango abierto.

![Detalle CloudTrail](img/fase5/04_detalle_cloudtrail.png)

**Visión MITRE ATT&CK.** Wazuh asocia las alertas a técnicas (Valid Accounts, Brute Force, Stored Data Manipulation, Sudo).

![MITRE](img/fase5/05_mitre.png)

### Controles preventivos y respuesta

| Riesgo | Control preventivo | Acción de respuesta |
| --- | --- | --- |
| Alteración del sitio / web shell | Sitio en modo solo lectura, despliegue desde repositorio, sin ejecución de PHP en carpetas de carga, mínimo privilegio con `sudo` | Aislar la instancia, comparar con el hash anterior, restaurar desde respaldo, rotar credenciales |
| Fuerza bruta SSH | Solo llaves (sin contraseña), acceso restringido por IP /32 (SG + NACL), Session Manager en lugar de SSH abierto | *Active response* de Wazuh (`firewall-drop`) o bloqueo en el SG/NACL |
| Cambios riesgosos en AWS | Permisos mínimos, regla de AWS Config para SSH abierto, políticas de organización (SCP) | Revertir el cambio, revisar CloudTrail para ver quién lo hizo, revocar sesión |
| Detección débil de AWS | Subir de nivel la regla cuando `cidrIp` sea `0.0.0.0/0` (regla personalizada), alarma por EventBridge | Notificar al equipo y abrir incidente |

### Decisiones de seguridad aplicadas

- Acceso administrativo únicamente desde una IP /32 en NACL y Security Groups (dos capas).
- Puertos de Wazuh abiertos solo entre los dos servidores.
- IMDSv2 obligatorio en ambas instancias.
- Bucket de CloudTrail privado, cifrado y con política restringida.
- Lectura del bucket con el rol de la instancia, sin llaves guardadas.
- Sin IP elástica ni NAT Gateway; instancias apagadas fuera de las sesiones de trabajo.

## Evidencia en la consola web de AWS

Los mismos recursos creados por CLI, vistos en la consola de AWS (el ID de cuenta y el usuario están tapados). Las instancias aparecen detenidas porque se apagaron al terminar la sesión.

| Recurso | Captura |
| --- | --- |
| VPC `vpc-soc` | ![VPC](img/consola/01_vpc.png) |
| Subred pública | ![Subred](img/consola/02_subred.png) |
| Tabla de rutas | ![Rutas](img/consola/03_rutas.png) |
| Internet Gateway | ![IGW](img/consola/04_igw.png) |
| NACL | ![NACL](img/consola/05_nacl.png) |
| Security Groups | ![SGs](img/consola/06_security_groups.png) |
| Instancias EC2 | ![EC2](img/consola/07_ec2.png) |
| Trail de CloudTrail | ![Trail](img/consola/08_cloudtrail.png) |
| Historial de eventos (cambios de Security Group) | ![Eventos](img/consola/09_cloudtrail_eventos.png) |
| Bucket S3 (acceso público bloqueado y política) | ![S3](img/consola/10_s3_bucket.png) |

Estas capturas se tomaron con [`tools/aws_console.py`](tools/aws_console.py), que entra a la consola con las credenciales temporales del Learner Lab.

## Problemas encontrados y cómo se resolvieron

| Problema | Causa | Solución |
| --- | --- | --- |
| `InvalidParameterValue` al crear el Security Group `sg-agente` | AWS no permite nombres de grupo que empiecen con `sg-` | Se renombraron a `soc-agente` y `soc-wazuh` (la etiqueta `Name` conserva `sg-…`); se limpió y repitió la fase |
| El agente aparecía como `Pending` justo después de iniciar | El registro y la primera conexión tardan unos segundos | Se esperó hasta ver `Active` |
| Los primeros eventos de escritura de CloudTrail (generados justo al crear el trail) nunca llegaron a S3, aunque sí aparecían en el historial de CloudTrail | No se identificó la causa; ocurrió al arrancar el trail | Se repitió `06-eventos-aws.sh` con el trail ya activo; los nuevos eventos llegaron en menos de un minuto |
| Los eventos de CloudTrail no generaban alertas | Wazuh solo alerta sobre los nombres de evento de su lista (`aws-eventnames`) y los de lectura no están | Se generaron eventos de escritura (Security Groups, tags) que sí están en la lista |
| El diagrama mencionaba WordPress | Se usó un sitio Apache de prueba | Se corrigió el diagrama |

Limitaciones: el sitio de EC2-02 es una página estática de prueba (no WordPress); las capturas de AWS son de la CLI y de la consola web, y las de Wazuh del dashboard.

## Cómo reproducirlo y limpiar

```bash
cd scripts
cp config.env config.env.bak      # revisa región, rangos y tamaños
./01-red.sh                        # Fase 1: red
./02-instancias.sh                 # Fase 1: EC2
# Fase 2: instalar Wazuh en EC2-01 (ver arriba)
./03-agente.sh                     # Fase 3: agente + FIM
./04-pruebas-agente.sh             # Fase 3: alertas de prueba
./05-cloudtrail.sh                 # Fase 4: bucket + trail
./07-wazuh-aws.sh                  # Fase 4: módulo AWS en Wazuh
./06-eventos-aws.sh                # Fase 4: eventos de administración
./apagar.sh                        # al terminar la sesión (ahorra créditos)
./estado.sh                        # ver qué sigue cobrando
./99-limpiar.sh                    # borrar la red y las instancias (pide confirmación)
```

Las herramientas para capturas y video están en [`tools/`](tools/) (Playwright con Firefox para el dashboard, ffmpeg para el video).

> Los archivos con datos sensibles (`state.env`, `secrets.env`, llaves `.pem`) están en `.gitignore`. Las bitácoras y capturas tienen enmascarados el ID de cuenta y la IP del administrador.

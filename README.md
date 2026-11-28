# Un centro de vigilancia de seguridad (SOC) en AWS con Wazuh

Proyecto final de **Seguridad en la nube y entornos virtualizados** (La Salle Bajío).

**Equipo:** hecho en conjunto con mi compañero **Alexis Gonzalez Romero**.

## ¿De qué trata?

Imagina una escuela que movió uno de sus servidores a la nube de Amazon (AWS). Ahora necesita enterarse **cuando pasa algo raro**: alguien intentando entrar sin permiso, archivos que cambian solos o cambios en la cuenta de AWS que no debieron hacerse.

Para eso armamos un **SIEM**: un lugar central donde llegan todos los avisos de seguridad y donde se pueden revisar. Usamos **Wazuh**, que es gratuito. Le conectamos dos fuentes de información:

1. **Un servidor vigilado.** Tiene instalado un "agente" de Wazuh que avisa si cambian archivos o si alguien intenta entrar.
2. **La bitácora de AWS (CloudTrail).** Anota quién hizo qué en la cuenta y Wazuh la lee.

> **Video de la demostración:** [`video/demo_soc_wazuh.mp4`](video/demo_soc_wazuh.mp4). Muestra la red y los servidores en la consola de AWS, la bitácora de CloudTrail y el panel de Wazuh con las alertas que se generaron.

### Un toque de anime

Si has visto anime, la idea es fácil de imaginar:

- **Wazuh** es como el **Byakugan**: ve todo lo que pasa alrededor, incluso lo que normalmente no se nota.
- Los **agentes** son como los **clones de sombra**: están en otros lugares y le cuentan al original lo que vieron.
- **CloudTrail** es la **bitácora del gremio**: anota quién tomó cada misión, cuándo y con qué herramienta.
- Un **atacante** es el villano que intenta entrar a la aldea; el SOC es la guardia que suena la alarma a tiempo.

## Cómo está armado

![Arquitectura](img/arquitectura_wazuh.png)

En palabras simples:

- Hay una **red privada** en AWS con dos servidores: **EC2-01** (el vigilante, con Wazuh) y **EC2-02** (el vigilado, con una página web y el agente).
- Solo **mi computadora** puede entrar a los servidores desde Internet.
- El agente le manda sus avisos a Wazuh por una puerta que solo existe entre los dos servidores.
- AWS guarda su bitácora en un "cajón" privado (un bucket S3) y Wazuh lo lee con un permiso que ya trae el servidor, sin contraseñas guardadas.

El trabajo se hizo en conjunto con claude, que fue ejecutando los comandos y ayudando a resolver los problemas mientras yo revisaba cada paso.

- **La parte de AWS** (red, servidores, bucket y trail) se hizo con scripts que usan la línea de comandos de AWS. Están en la carpeta [`scripts/`](scripts/) y cada ejecución dejó su registro en [`logs/`](logs/).
- **Otras partes se hicieron paso a paso y no están en un script:** la instalación de Wazuh dentro del servidor (por SSH), los ajustes de configuración, la revisión de alertas y el diagnóstico de errores.


## Costo

Todo se apagó al terminar cada sesión. El gasto total fue de unos pocos dólares de los créditos del laboratorio.

## Índice

1. [Fase 1. La red y los dos servidores](#fase-1-la-red-y-los-dos-servidores)
2. [Fase 2. Instalar Wazuh](#fase-2-instalar-wazuh)
3. [Fase 3. Vigilar un servidor](#fase-3-vigilar-un-servidor)
4. [Fase 4. Conectar la bitácora de AWS](#fase-4-conectar-la-bitácora-de-aws)
5. [Fase 5. Qué encontramos](#fase-5-qué-encontramos)
6. [Lo mismo en la consola de AWS](#lo-mismo-en-la-consola-de-aws)
7. [Problemas que salieron](#problemas-que-salieron)
8. [Cómo repetirlo](#cómo-repetirlo)

---

## Fase 1. La red y los dos servidores

Archivos: [`01-red.sh`](scripts/01-red.sh) y [`02-instancias.sh`](scripts/02-instancias.sh).

**Paso 1. Crear la red.** Una VPC (nuestra red privada en AWS) y una subred dentro de ella, donde vivirán los servidores.

![VPC y subred](img/fase1/01_vpc_subred.png)

**Paso 2. Dar salida a Internet.** Un "Internet Gateway" (la puerta de la red) y una ruta que dice que el tráfico hacia Internet sale por ahí.

![Rutas](img/fase1/02_rutas_igw.png)

**Paso 3. Primer filtro de seguridad (NACL).** Funciona como el guardia de la entrada de la subred: solo deja pasar mi computadora a los servicios que necesito (SSH, HTTPS y web).

![NACL](img/fase1/03_nacl.png)

**Paso 4. Segundo filtro (Security Groups).** Es una puerta propia para cada servidor. La puerta de Wazuh solo acepta los avisos que vienen del otro servidor. Así, si un filtro falla, el otro sigue protegiendo.

![Security Groups](img/fase1/04_security_groups.png)

**Paso 5. Crear los dos servidores.** Uno grande para Wazuh (necesita memoria) y uno chico para el vigilado. Con una opción extra de seguridad (IMDSv2) que dificulta robar credenciales del servidor.

![Servidores](img/fase1/05_instancias.png)

**Paso 6. Comprobar que funcionan.** Entro por SSH y el servidor puede descargar programas de Internet.

![Conexión](img/fase1/06_ssh_conectividad.png)

## Fase 2. Instalar Wazuh

Se usó el instalador oficial; tarda unos 9 minutos:

```bash
curl -sO https://packages.wazuh.com/4.14/wazuh-install.sh
sudo bash wazuh-install.sh -a
```

**Paso 1. Ver que todo esté encendido.** Wazuh tiene tres partes (el que recibe los avisos, el que los guarda y el panel) y las tres están activas.

![Servicios](img/fase2/02_servicios.png)

**Paso 2. Entrar al panel por la web.** La dirección es `https://<IP del servidor>`.

![Entrada](img/fase2/00_login.png)

**Paso 3. Panel funcionando.** La vista general muestra el agente activo y las alertas de las últimas 24 horas por nivel de gravedad.

![Panel](img/fase2/01_dashboard.png)

## Fase 3. Vigilar un servidor

Archivo: [`03-agente.sh`](scripts/03-agente.sh). En el segundo servidor se instaló una página web sencilla y el agente de Wazuh, y se le pidió vigilar la carpeta de la página en tiempo real.

**Paso 1. El agente quedó conectado.**

![Agente conectado](img/fase3/01_agente_conectado.png)
![Agente en el servidor](img/fase3/02_agente_ec2_02.png)
![Agente en el panel](img/fase3/01_agentes.png)

**Paso 2. Simular un ataque** ([`04-pruebas-agente.sh`](scripts/04-pruebas-agente.sh) y [`08-demo-eventos.sh`](scripts/08-demo-eventos.sh)):

- Cambiar la página web y crear, modificar y borrar un archivo sospechoso (`backdoor.php`), como haría un atacante.
- Intentar entrar por SSH con usuarios que no existen, como hace un programa que adivina nombres.

**Paso 3. Lo que vio Wazuh.**

![Alertas](img/fase3/03_alertas_manager.png)
![Archivos vigilados](img/fase3/02_fim.png)
![Eventos de seguridad](img/fase3/03_eventos_seguridad.png)

## Fase 4. Conectar la bitácora de AWS

**Paso 1. Crear el cajón privado y la bitácora** ([`05-cloudtrail.sh`](scripts/05-cloudtrail.sh)). Un bucket S3 sin acceso público y cifrado, y un "trail" de CloudTrail que anota los cambios administrativos de la cuenta.

![Trail](img/fase4/01_trail.png)
![Bucket privado](img/fase4/02_bucket_privado.png)

**Paso 2. Decirle a Wazuh que lea ese cajón** ([`07-wazuh-aws.sh`](scripts/07-wazuh-aws.sh)). Se agrega un bloque de configuración. No lleva contraseñas porque usa el permiso del propio servidor.

![Configuración](img/fase4/03_modulo_aws_wazuh.png)

**Paso 3. Hacer cambios en la cuenta** ([`06-eventos-aws.sh`](scripts/06-eventos-aws.sh)). Se crea un grupo de seguridad de prueba, se abre el puerto 22 a todo Internet (algo peligroso), y se revierte. Es justo el tipo de cambio que un centro de vigilancia debe notar.

**Paso 4. Wazuh recibió los avisos.**

![Alertas de AWS](img/fase4/04_alertas_cloudtrail.png)
![Panel de AWS](img/fase4/05_modulo_aws.png)
![Eventos de AWS](img/fase4/06_eventos_aws.png)

## Fase 5. Qué encontramos

| # | Qué pasó | Qué significa |
| --- | --- | --- |
| 1 | La página `index.html` cambió | Alguien alteró el sitio. Wazuh guarda la "huella" del archivo antes y después y la línea que cambió |
| 2 | `backdoor.php` apareció, cambió y se borró | Así actúa una puerta trasera: se instala, se usa y se borra para esconderse |
| 3 | Muchos intentos de entrar con usuarios inexistentes | Alguien adivinando usuarios. Wazuh junta los intentos y sube la alerta a nivel 10 |
| 4 | En AWS se abrió el puerto 22 a todo Internet y luego se cerró | Un cambio peligroso quedó registrado: quién, cuándo y con qué herramienta (`aws-cli`) |

![Detalle del archivo](img/fase5/03_detalle_fim.png)
![Intentos de SSH](img/fase5/01_ssh_fuerza_bruta.png)
![Detalle de AWS](img/fase5/04_detalle_cloudtrail.png)
![Mapa de técnicas de ataque](img/fase5/05_mitre.png)

### Cómo evitarlo y cómo responder

| Riesgo | Para evitarlo | Si ocurre |
| --- | --- | --- |
| Página alterada o puerta trasera | Sitio en solo lectura, publicar desde un repositorio, no ejecutar código en carpetas de carga | Aislar el servidor, restaurar una copia buena y cambiar contraseñas |
| Adivinar usuarios por SSH | Entrar solo con llave, solo desde una IP, o usar Session Manager | Bloquear esa IP (Wazuh puede hacerlo solo) |
| Cambios peligrosos en AWS | Permisos mínimos y una regla que avise si se abre SSH al mundo | Revertir el cambio y revisar en CloudTrail quién lo hizo |
| Aviso de AWS poco visible | Crear una regla propia que suba la alerta cuando se abra `0.0.0.0/0` | Avisar al equipo y abrir un incidente |

## Lo mismo en la consola de AWS

Los recursos creados con comandos, vistos en la consola web de AWS. Los servidores pueden aparecer apagados porque se detenían al terminar cada sesión para no gastar créditos.

| Recurso | Captura |
| --- | --- |
| VPC | ![VPC](img/consola/01_vpc.png) |
| Subred | ![Subred](img/consola/02_subred.png) |
| Tabla de rutas | ![Rutas](img/consola/03_rutas.png) |
| Internet Gateway | ![IGW](img/consola/04_igw.png) |
| NACL | ![NACL](img/consola/05_nacl.png) |
| Security Groups | ![SGs](img/consola/06_security_groups.png) |
| Servidores | ![EC2](img/consola/07_ec2.png) |
| CloudTrail | ![Trail](img/consola/08_cloudtrail.png) |
| Historial de eventos | ![Eventos](img/consola/09_cloudtrail_eventos.png) |
| Bucket S3 | ![S3](img/consola/10_s3_bucket.png) |

## Problemas que salieron

| Problema | Qué se hizo |
| --- | --- |
| AWS no deja nombrar un Security Group con `sg-` al inicio | Se renombraron a `soc-agente` y `soc-wazuh`, se limpió y se repitió la fase 1 |
| Los primeros eventos de CloudTrail (justo al crear el trail) nunca llegaron al bucket; no se supo por qué | Se repitió el script de eventos con el trail ya funcionando y sí llegaron |
| Wazuh solo avisa de los eventos que están en su lista, y las simples consultas no están | Se hicieron cambios reales (grupos de seguridad) que sí generan aviso |

## Cómo repetirlo

Desde la carpeta `scripts/` (con credenciales de AWS válidas):

```bash
./01-red.sh               # red, filtros de seguridad
./02-instancias.sh        # los dos servidores
# instalar Wazuh en el primero (ver Fase 2)
./03-agente.sh            # agente y vigilancia de archivos
./04-pruebas-agente.sh    # simular el ataque
./05-cloudtrail.sh        # cajón privado y bitácora
./07-wazuh-aws.sh         # conectar Wazuh con la bitácora
./06-eventos-aws.sh       # cambios de prueba en la cuenta
./apagar.sh               # apagar para no gastar créditos
./99-limpiar.sh           # borrar todo (pide confirmación)
```

Los programas auxiliares (capturas y video) están en [`tools/`](tools/).

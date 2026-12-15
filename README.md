# NovaLeague – Laboratorio de red (containerlab)

Este repositorio contiene la maqueta de red del caso NovaLeague. La usaréis para validar el diseño de los
entregables y, en el E5, para monitorizarla. No hace falta instalar nada: todo funciona en el navegador
con GitHub Codespaces.

## 1. Puesta en marcha (una sola vez)

1. Cread una cuenta en GitHub si no tenéis (podéis solicitar el pack de estudiante en GitHub Education).
2. Un miembro del grupo crea una copia del repositorio: botón **Use this template → Create a new repository**,
   con visibilidad **Private**. En *Settings → Collaborators*, añadid al resto del grupo y al profesor (usuario
   `mlerism`). Trabajad siempre en vuestra copia, nunca en el repositorio del profesor.
3. En vuestro repositorio: **Code → Codespaces → Create codespace on main**. Tarda unos minutos la primera vez.
4. Se abre VS Code en el navegador con un terminal Linux. Todo lo que sigue se escribe en ese terminal.

> **Horas gratuitas.** El Codespace usa una máquina de 4 cores, que consume vuestras horas gratuitas
> mensuales. **Paradlo cuando no lo uséis** (menú de Codespaces → *Stop codespace*). Se detiene solo tras
> 30 minutos sin actividad.

## 2. Desplegar la maqueta del E1

```bash
cd e1
sudo containerlab deploy -t e1.clab.yml --max-workers 1   # crea los equipos de uno en uno (4-5 minutos)
sudo containerlab inspect -t e1.clab.yml     # lista los equipos y sus IP de gestión
bash check.sh                                # comprueba qué funciona y qué falta
```

Para destruirla: `sudo containerlab destroy -t e1.clab.yml --cleanup`.

La topología está descrita en `e1/e1.clab.yml` y el esquema aparece al principio de ese fichero.
También la podéis ver gráficamente: `sudo containerlab graph -t e1.clab.yml`.

| Equipo | Qué es | Sistema |
|---|---|---|
| core1, core2 | Núcleo/distribución, gateway redundante (anycast) | Nokia SR Linux |
| acc-of | Acceso de una planta de oficinas | Nokia SR Linux |
| acc-lab | Acceso del Performance Lab | Nokia SR Linux |
| pc-staff, pc-tec, sala1-pc, sala2-pc | Ordenadores de usuario | Linux |

## 3. Qué viene configurado y qué tenéis que hacer vosotros

**Configurado como ejemplo (VLAN 10, staff):** el trunk de acc-of hacia los dos core, el puerto de
pc-staff y el gateway redundante en core1 y core2: los dos responden a la misma IP (10.100.10.1) y MAC
(**gateway anycast**, activo-activo). Cada core tiene además su propia IP (.2 y .3).

> **¿Y VRRP?** SR Linux en esta maqueta no incluye VRRP. En vuestro documento podéis proponer VRRP o HSRP; en la
> maqueta la redundancia del gateway se demuestra con anycast, la técnica de los CPD con EVPN (E2).
Leed `e1/configs/*.cfg`: son los comandos que se aplican al arrancar cada equipo.

**A completar por el grupo:**
- VLAN 20 (técnicos) en acc-of y en los core, con su gateway anycast.
- Una VLAN por sala en acc-lab y en los core, con su gateway.
- Routing entre core1 y core2 (por ejemplo, OSPF sobre el enlace `ethernet-1/1`).
- ACL: las salas no se ven entre sí ni ven la red corporativa; los técnicos sí acceden a las salas.
- Adaptar el direccionamiento (10.100.0.0/16 en el ejemplo) al rango de vuestra ficha de grupo.

`check.sh` os dice qué pruebas pasan. Las de aislamiento deben **fallar** (es lo que queremos).

> **Por qué el enlace core1–core2 no lleva VLANs.** SR Linux es un sistema pensado para centros de datos y
> la maqueta no usa Spanning Tree. Si pasáis VLANs por ese enlace crearéis un bucle de nivel 2. En vuestro
> diseño real (el documento) sí debéis explicar cómo evitaríais los bucles (STP, MLAG, etc.).

## 4. Trabajar con un equipo SR Linux

```bash
ssh admin@clab-e1-core1          # contraseña: NokiaSrl1!
```

Dentro del equipo:

```text
show interface brief                       # estado de los puertos
show network-instance vlan10 bridge-table mac-table all
info interface irb0                        # IRB: IP propia y gateway anycast
enter candidate                            # modo configuración
set / interface ethernet-1/4 admin-state enable
diff                                       # qué vais a cambiar
commit now                                 # aplicar
quit
```

Para que vuestros cambios se conserven al volver a desplegar, copiadlos también al fichero `.cfg` del equipo.

## 5. Prueba de redundancia del gateway

1. En un terminal: `docker exec -it clab-e1-pc-staff ping 10.100.10.1`
2. En otro terminal, entrad en core1 y apagad el puerto hacia acc-of:
   `enter candidate` → `set / interface ethernet-1/2 admin-state disable` → `commit now`
3. Observad cuántos pings se pierden. core2 ya era gateway activo: acc-of solo tiene que reaprender la MAC del
   gateway por el puerto de core2. Volved a activar el puerto. Comparadlo con lo que tardaría VRRP (≈ 3 s).

Capturad estas pruebas para el anexo del entregable.

## 6. Maqueta del E2: fabric leaf & spine del CPD

**Destruid antes la del E1** (`cd e1 && sudo containerlab destroy -t e1.clab.yml --cleanup`): las dos a la vez no caben.

```bash
cd e2
sudo containerlab deploy -t e2.clab.yml --max-workers 1
bash check.sh
```

| Equipo | Qué es |
|---|---|
| spine1, spine2 | Spines (Nokia SR Linux) |
| leaf1, leaf2, leaf3 | Leafs; cada uno conectado a los dos spines (Nokia SR Linux) |
| srv-juego1, srv-juego2 | Servidores de juego en leafs distintos, **en la misma subred** (10.100.110.0/24) |
| srv-comp | Plataforma de competición, en otra subred (10.100.130.0/24) |

**Configurado:** las direcciones de los enlaces leaf-spine (/31 en 10.100.255.0/24, MTU 9216) y los loopbacks
(`system0`, 10.100.254.x/32). El esquema y las direcciones están al principio de `e2/e2.clab.yml`.

**A completar por el grupo:**
1. **Underlay:** routing entre leafs y spines (eBGP con un AS por leaf, u OSPF) con **ECMP**: en cada leaf, el
   loopback de otro leaf debe tener dos siguientes saltos.
2. **Overlay:** VXLAN con EVPN para que srv-juego1 y srv-juego2 estén en la misma subred aunque cuelguen de leafs
   distintos.
3. **Caída de un spine**, con un ping en marcha entre los dos servidores
   (`docker exec -it clab-e2-srv-juego1 ping -i 0.2 10.100.110.12`), de dos formas:
   - **Fallo visible:** desactivad las interfaces de spine1 (`enter candidate` →
     `set / interface ethernet-1/{1..3} admin-state disable` → `commit now`). Contad los pings perdidos y volvedlas
     a activar.
   - **Fallo silencioso:** `docker pause clab-e2-spine1` (el spine se cuelga pero sus enlaces siguen arriba). Contad
     los pings perdidos y `docker unpause clab-e2-spine1`. Repetidlo después de activar **BFD** en las sesiones del
     underlay y comparad. ¿Por qué en el primer caso casi no se pierde nada?
4. **Avanzado:** gateway anycast distribuido en los leafs, para que srv-juego1 llegue a srv-comp (otra subred).
5. Adaptar el direccionamiento al rango de vuestra ficha.

Guía de referencia: el tutorial oficial de EVPN-VXLAN de SR Linux (https://learn.srlinux.dev/tutorials/l2evpn/intro/)
monta exactamente esto con 2 leafs y 1 spine.

**Tened paciencia:** el deploy tarda unos 2,5 minutos; tras configurar BGP, las sesiones tardan 30-60 s en
establecerse; si la prueba 3 de `check.sh` falla justo después del deploy, esperad un minuto y repetidlo.

## 7. Maqueta del E3: WAN

**Destruid antes la del E1 o la del E2** (`sudo containerlab destroy -t e2.clab.yml --cleanup` en su carpeta).

```bash
cd e3
sudo containerlab deploy -t e3.clab.yml --max-workers 1
bash wan.sh retardos      # retardo de cada ciudad: repetidlo después de cada deploy
bash check.sh
```

| Equipo | Qué es |
|---|---|
| bcn-edge | Router de borde de la sede de Barcelona (AS 65000) (Nokia SR Linux) |
| srv-juego | Servidor de juego de la sede (10.100.10.10) |
| op | Red del operador: L3VPN con ANS (AS 65100). **Ya configurado**; no lo toquéis |
| inet | "Internet": camino de respaldo (AS 65200). **Ya configurado**; no lo toquéis |
| ce-lis, ce-sto | Routers de las gaming houses de Lisboa (AS 65001) y Estocolmo (AS 65002) |
| pc-lis, pc-sto | Un PC de cada gaming house (10.100.129.10 y 10.100.130.10) |

**Configurado:** las direcciones de todos los enlaces (los /31 con el operador y con Internet los da cada proveedor),
las LAN y los loopbacks. El operador e Internet tienen BGP y BFD en su lado. El esquema está al principio de
`e3/e3.clab.yml`. Los retardos (`wan.sh retardos`) simulan la distancia: por el operador, Lisboa ~25 ms y Estocolmo
~50 ms de RTT; por Internet, un 20 % más.

**A completar por el grupo:**
1. **eBGP** de bcn-edge, ce-lis y ce-sto con el operador y con Internet. Anunciad solo vuestra LAN.
2. **Camino principal por el operador** en los dos sentidos (por ejemplo, `local-preference` a la entrada y
   `as-path prepend` hacia Internet) y respaldo por Internet. Comprobadlo con `traceroute` desde los PC.
3. **Conmutación**, con un ping en marcha (`docker exec -it clab-e3-pc-lis ping -i 0.2 10.100.10.10`):
   - **Fallo visible:** `bash wan.sh enlace lis` (el CE desactiva su interfaz con el operador). Contad los pings
     perdidos y `bash wan.sh restaurar lis`.
   - **Fallo silencioso:** `bash wan.sh silencioso lis` (el enlace sigue arriba pero lo pierde todo). Contad los pings
     perdidos sin BFD y después de activar **BFD** en vuestras sesiones BGP. `bash wan.sh restaurar lis` al acabar.
     En la maqueta (SR Linux virtual) BFD funciona como mínimo a 1 s aunque configuréis 100 ms: la caída se detecta
     en unos 3 s; en un equipo físico, con 100 ms, en 0,3 s. El intervalo real se ve en `active-transmit-interval`
     de `info from state bfd network-instance default peer *`.
4. **Fair play:** RTT de cada club hasta el servidor (prueba 3 de `check.sh`; poned en `FAIR` el límite de vuestra
   ficha) y qué proponéis si la diferencia lo supera.
5. Adaptar el direccionamiento de las LAN y de los loopbacks al rango de vuestra ficha (los enlaces con los
   proveedores no cambian).

En la realidad el camino por Internet sería un túnel (IPsec o SD-WAN): Internet no transporta direcciones privadas.
En la maqueta, "inet" es una segunda red de proveedor para que la conmutación se vea con BGP.

### Automatización de los CE (`e3/automatizacion/`)

Con 10 gaming houses no se configura cada router a mano: la configuración de ce-lis y ce-sto se genera a partir de
una **fuente de verdad** (`clubes.yml`) y una **plantilla** (`ce.j2`) que completáis vosotros.

```bash
pip install jinja2 pyyaml
gnmic version || bash -c "$(curl -sL https://get-gnmic.openconfig.net)"   # cliente gNMI
cd e3/automatizacion
python3 generar.py              # genera salida/ce-lis.set y salida/ce-sto.set: revisadlos
python3 generar.py --aplicar    # los aplica en los dos CE
python3 generar.py --verificar  # ¿la red coincide con la fuente de verdad? + estado de las sesiones BGP
cd .. && bash check.sh
```

1. **Plantilla:** completad las marcas COMPLETAR de `ce.j2` (políticas, grupos y vecinos BGP, BFD). Los CE se
   configuran **solo** con `generar.py`; bcn-edge, a mano.
2. **Deriva:** cambiad algo a mano en un CE (por ejemplo, la local-preference de ce-sto con
   `docker exec clab-e3-ce-sto sr_cli -ec "set / routing-policy policy import-op default-action bgp local-preference set 150"`),
   comprobad que `--verificar` lo detecta y corregidlo con `--aplicar`, sin entrar en el equipo.
3. **Telemetría:** en un terminal, suscribíos al estado de la sesión BGP de ce-lis con el operador; en otro, provocad
   el fallo silencioso. Anotad la hora de la caída y de la vuelta, sin BFD y con BFD:

```bash
gnmic -a clab-e3-ce-lis -u admin -p 'NokiaSrl1!' --skip-verify -e json_ietf subscribe \
  --path "/network-instance[name=default]/protocols/bgp/neighbor[peer-address=100.64.0.2]/session-state" \
  --stream-mode on-change
bash wan.sh silencioso lis      # (otro terminal) y después: bash wan.sh restaurar lis
```

## 8. Problemas habituales

| Síntoma | Qué hacer |
|---|---|
| `deploy` falla al descargar imágenes | Volved a lanzarlo; la primera descarga es grande. |
| Un switch tiene todos los puertos `down` (`show interface brief`) | Su plano de datos no arrancó por falta de CPU. Comprobad `nproc` (debe ser 4); destruid y desplegad de nuevo con `--max-workers 1`. **No uséis `docker restart`**: borra los cables del lab. |
| El Codespace tiene 2 cores | Codespaces → Change machine type → 4-core. Con 2 cores no arrancan los 4 SR Linux. |
| `deploy` dice que un contenedor está parado (tras reiniciar el Codespace) | `sudo containerlab destroy -t e1.clab.yml --cleanup` y desplegad de nuevo. |
| El Codespace va muy lento o se queda sin memoria | Comprobad que no tenéis dos labs desplegados (`sudo containerlab inspect --all`). |
| Se han acabado las horas gratuitas | Avisad al profesor: hay alternativa en VM local o en el aula. |
| Algún equipo no aplica la configuración | `docker logs clab-e1-<equipo>` y revisad el `.cfg`. |
| E2: las sesiones eBGP están *established* pero no se recibe ninguna ruta | SR Linux no anuncia ni acepta nada por eBGP sin política: definid una `export-policy` y una `import-policy` (por ejemplo, que acepten los loopbacks). |
| E2: EVPN está arriba pero srv-juego1 no llega a srv-juego2 | Revisad los *route targets*: si no los fijáis a mano, se derivan del AS de cada leaf y no coinciden. No da ningún error. |
| E2: `show bfd peer` no existe | En esta versión: `info from state bfd network-instance default peer *`. |
| E3: `check.sh` da un RTT de 1-2 ms | No se han aplicado los retardos: `bash wan.sh retardos` (se pierden en cada deploy). `bash wan.sh ver` los muestra. |
| E3: el tráfico de ida va por el operador y la vuelta por Internet | La preferencia solo se ha puesto en un sentido: la sede y los clubes deben preferir el operador en sus dos políticas (entrada y salida). |
| E3: `check.sh` falla justo después de desplegar o de aplicar la configuración | Las sesiones BGP tardan hasta ~80 s en estar *established*: esperad a verlo en `show network-instance default protocols bgp neighbor` y repetid. |
| E3: tras `wan.sh restaurar` el tráfico sigue por Internet | Esperad: la sesión BGP con el operador tarda unos segundos en volver a *established* (tras un fallo visible, unos 25 s). |
| E2: la prueba 2 de `check.sh` dice que no hay ruta | Es lo esperado hasta que configuréis el underlay. |

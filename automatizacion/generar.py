#!/usr/bin/env python3
"""Genera la configuración de descripciones del fabric e2 a partir de la fuente de verdad (fabric.yml) y una
plantilla (descripciones.j2). Una petición JSON-RPC por equipo, en salida/<equipo>.json.

Uso:
  python3 generar.py              # genera los ficheros (no toca la red): revisadlos antes de aplicar
  python3 generar.py --aplicar    # además, los envía a cada equipo por JSON-RPC
  python3 generar.py --verificar  # lee las descripciones de los equipos y las compara con la fuente de verdad

Necesita: pip install jinja2 pyyaml   (y la maqueta e2 desplegada para --aplicar y --verificar)."""
import base64, json, os, sys, urllib.request

import yaml
from jinja2 import Environment, FileSystemLoader

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "salida")
USUARIO, CLAVE = "admin", "NokiaSrl1!"  # credenciales por defecto de SR Linux en containerlab


def interfaces_de(equipo, fabric):
    """Descripción de cada interfaz del equipo según los enlaces y los servidores de la fuente de verdad."""
    out = []
    for a, ia, b, ib in fabric["enlaces"]:
        if a == equipo:
            out.append({"nombre": ia, "descripcion": f"hacia {b} {ib}"})
        elif b == equipo:
            out.append({"nombre": ib, "descripcion": f"hacia {a} {ia}"})
    for leaf, iface, srv in fabric.get("servidores", []):
        if leaf == equipo:
            out.append({"nombre": iface, "descripcion": f"servidor {srv}"})
    return sorted(out, key=lambda i: i["nombre"])


def jsonrpc(equipo, cuerpo):
    req = urllib.request.Request(f"http://clab-e2-{equipo}/jsonrpc", data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json"})
    token = base64.b64encode(f"{USUARIO}:{CLAVE}".encode()).decode()
    req.add_header("Authorization", "Basic " + token)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def main():
    with open(os.path.join(AQUI, "fabric.yml"), encoding="utf-8") as f:
        fabric = yaml.safe_load(f)
    plantilla = Environment(loader=FileSystemLoader(AQUI)).get_template("descripciones.j2")
    os.makedirs(SALIDA, exist_ok=True)
    peticiones = {}
    for equipo, datos in fabric["equipos"].items():
        texto = plantilla.render(equipo=equipo, datos=datos, interfaces=interfaces_de(equipo, fabric))
        peticiones[equipo] = json.loads(texto)  # si la plantilla genera JSON incorrecto, falla aquí
        with open(os.path.join(SALIDA, f"{equipo}.json"), "w", encoding="utf-8") as f:
            f.write(texto)
        print(f"generado salida/{equipo}.json ({len(peticiones[equipo]['params']['commands'])} cambios)")

    if "--aplicar" in sys.argv:
        for equipo, cuerpo in peticiones.items():
            r = jsonrpc(equipo, cuerpo)
            print(f"{equipo}: {'ERROR ' + json.dumps(r['error']) if 'error' in r else 'aplicado'}")

    if "--verificar" in sys.argv:
        errores = 0
        for equipo in fabric["equipos"]:
            for i in interfaces_de(equipo, fabric):
                ruta = f"/interface[name={i['nombre']}]/description"
                r = jsonrpc(equipo, {"jsonrpc": "2.0", "id": 1, "method": "get",
                                     "params": {"commands": [{"path": ruta, "datastore": "running"}]}})
                real = (r.get("result") or [None])[0]
                ok = real == i["descripcion"]
                errores += not ok
                print(f"{'OK ' if ok else 'MAL'} {equipo} {i['nombre']}: esperado '{i['descripcion']}', real '{real}'")
        print("Todo coincide con la fuente de verdad." if not errores else f"{errores} diferencias.")
        sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()

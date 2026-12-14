#!/usr/bin/env python3
"""Configuración de los CE de las gaming houses a partir de la fuente de verdad (clubes.yml) y una plantilla (ce.j2).

Uso:
  python3 generar.py              # genera salida/<ce>.set (no toca la red): revisadlos antes de aplicar
  python3 generar.py --aplicar    # además, los aplica en cada CE (JSON-RPC; si el equipo lo rechaza, con sr_cli)
  python3 generar.py --verificar  # comprueba que cada línea generada está en la configuración activa del CE
                                  # y muestra el estado de las sesiones BGP

Necesita: pip install jinja2 pyyaml   (y la maqueta e3 desplegada para --aplicar y --verificar)."""
import base64, json, os, subprocess, sys, urllib.request

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "salida")
LAB = "clab-e3-"
USUARIO, CLAVE = "admin", "NokiaSrl1!"  # credenciales por defecto de SR Linux en containerlab


def jsonrpc(ce, method, params):
    cuerpo = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    req = urllib.request.Request(f"http://{LAB}{ce}/jsonrpc", data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json"})
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{USUARIO}:{CLAVE}".encode()).decode())
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def sr_cli(ce, entrada):
    """Plan B: la CLI del equipo, como si se escribiera a mano."""
    r = subprocess.run(["docker", "exec", "-i", LAB + ce, "sr_cli"], input=entrada, capture_output=True, text=True)
    return r.stdout + r.stderr


def aplicar(ce, lineas):
    r = jsonrpc(ce, "cli", {"commands": ["enter candidate private"] + lineas + ["commit now"]})
    if "error" not in r:
        return "aplicado (JSON-RPC)"
    print(f"  {ce}: JSON-RPC lo rechaza ({r['error'].get('message', r['error'])}); se aplica con sr_cli")
    salida = sr_cli(ce, "\n".join(["enter candidate"] + lineas + ["commit now"]) + "\n")
    return "aplicado (sr_cli)" if "Error" not in salida else "ERROR:\n" + salida


def configuracion_activa(ce):
    r = jsonrpc(ce, "cli", {"commands": ["info flat"], "output-format": "text"})
    if "error" not in r:
        texto = "\n".join(str(x) for x in r["result"])
    else:
        texto = sr_cli(ce, "info flat\n")
    return {normal(l) for l in texto.splitlines() if l.strip().startswith("set")}


def normal(linea):
    return " ".join(linea.replace('"', "").split())


def presente(linea, activa):
    """info flat da una hoja por línea: "... neighbor X peer-as A peer-group G" aparece partida en dos."""
    t = normal(linea).split()
    if " ".join(t) in activa:
        return True
    for n in range(2, (len(t) - 2) // 2 + 1):  # n hojas al final de la línea
        base, hojas = t[:-2 * n], t[-2 * n:]
        if all(" ".join(base + hojas[i:i + 2]) in activa for i in range(0, 2 * n, 2)):
            return True
    return False


def main():
    with open(os.path.join(AQUI, "clubes.yml"), encoding="utf-8") as f:
        fuente = yaml.safe_load(f)
    env = Environment(loader=FileSystemLoader(AQUI), undefined=StrictUndefined, trim_blocks=True,
                      lstrip_blocks=True)
    plantilla = env.get_template("ce.j2")
    os.makedirs(SALIDA, exist_ok=True)
    generado = {}
    for ce, c in fuente["clubes"].items():
        texto = plantilla.render(ce=ce, c=c, p=fuente["proveedores"], bfd_ms=fuente["bfd_ms"],
                                 prepend=fuente["prepend"])
        lineas = [l.strip() for l in texto.splitlines() if l.strip().startswith("set")]
        generado[ce] = lineas
        with open(os.path.join(SALIDA, f"{ce}.set"), "w", encoding="utf-8") as f:
            f.write("\n".join(lineas) + "\n")
        print(f"generado salida/{ce}.set ({len(lineas)} líneas)")

    if "--aplicar" in sys.argv:
        for ce, lineas in generado.items():
            print(f"{ce}: {aplicar(ce, lineas)}")

    if "--verificar" in sys.argv:
        diferencias = 0
        for ce, lineas in generado.items():
            activa = configuracion_activa(ce)
            faltan = [l for l in lineas if not presente(l, activa)]
            diferencias += len(faltan)
            print(f"{ce}: {len(lineas) - len(faltan)}/{len(lineas)} líneas coinciden")
            for l in faltan:
                print(f"  FALTA O HA CAMBIADO: {l}")
            c = fuente["clubes"][ce]
            for k in ("operador", "internet"):
                ruta = (f"/network-instance[name=default]/protocols/bgp/neighbor[peer-address={c[k]['vecino']}]"
                        "/session-state")
                r = jsonrpc(ce, "get", {"commands": [{"path": ruta, "datastore": "state"}]})
                estado = (r.get("result") or ["sin sesión"])[0]
                print(f"  BGP con {k} ({c[k]['vecino']}): {estado}")
        print("Todo coincide con la fuente de verdad." if not diferencias else f"{diferencias} diferencias.")
        sys.exit(1 if diferencias else 0)


if __name__ == "__main__":
    main()

# Automatización de la maqueta e2 (práctica de la S8)

La red, descrita en un fichero; la configuración, generada; el resultado, comprobado.

| Fichero | Qué es |
|---|---|
| `fabric.yml` | **Fuente de verdad:** equipos, ubicación y enlaces del fabric (lo que la red debería ser). |
| `descripciones.j2` | **Plantilla** Jinja2: una petición JSON-RPC por equipo con la ubicación y la descripción de cada interfaz. |
| `generar.py` | Genera `salida/<equipo>.json`; con `--aplicar` los envía a los equipos; con `--verificar` comprueba que la red coincide con la fuente de verdad. |

```bash
pip install jinja2 pyyaml
cd automatizacion
python3 generar.py              # 1. generar y revisar salida/*.json
python3 generar.py --aplicar    # 2. aplicar en los 5 equipos (maqueta e2 desplegada)
python3 generar.py --verificar  # 3. comprobar
```

Solo cambia descripciones y la ubicación de los equipos: no afecta a lo que configuráis para el E2.
Los pasos completos están en el enunciado de la práctica (Moodle).

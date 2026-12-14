# Automatización de los CE de las gaming houses (E3)

La red, descrita en un fichero; la configuración, generada; el resultado, comprobado.

| Fichero | Qué es |
|---|---|
| `clubes.yml` | **Fuente de verdad:** AS, loopback, LAN y vecinos de cada club (lo que la red debería ser). |
| `ce.j2` | **Plantilla** Jinja2 de la configuración de un CE (líneas `set /`). La parte de BGP básica viene hecha; completad las marcas COMPLETAR. |
| `generar.py` | Genera `salida/<ce>.set`; con `--aplicar` los aplica en los CE; con `--verificar` comprueba que la red coincide con la fuente de verdad. |

```bash
pip install jinja2 pyyaml
cd e3/automatizacion
python3 generar.py              # 1. generar y revisar salida/*.set
python3 generar.py --aplicar    # 2. aplicar en ce-lis y ce-sto (maqueta e3 desplegada)
python3 generar.py --verificar  # 3. comprobar
cd .. && bash check.sh          # 4. la red funciona
```

bcn-edge se configura a mano (o con una plantilla propia, si queréis). Los pasos completos, la deriva y la telemetría
están en el README del repositorio (sección 7) y en el enunciado del E3.

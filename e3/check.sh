#!/usr/bin/env bash
# Comprobaciones de la maqueta del E3 (WAN).
# Uso: bash check.sh   (con el lab desplegado y los retardos aplicados: bash wan.sh retardos).
# Si habéis cambiado el rango, editad las variables. FAIR = diferencia máxima de RTT de vuestra ficha (ms).

LAB=e3
P=10.100            # primeros dos bytes de vuestro rango
SRV=$P.10.10        # servidor de juego de la sede
FAIR=15
ok=0; ko=0

res() { if [ "$1" -eq 0 ]; then echo "  OK    $2"; ok=$((ok+1)); else echo "  FALLO $2"; ko=$((ko+1)); fi; }

echo "1. Conectividad: los PC de los clubes llegan al servidor de juego"
for c in lis sto; do
  docker exec "clab-$LAB-pc-$c" ping -c 3 -W 2 $SRV >/dev/null 2>&1
  res $? "pc-$c -> srv-juego ($SRV)"
done

echo "2. Camino principal: el tráfico de los clubes va por el operador (100.64.x.x) y no por Internet"
for c in lis sto; do
  tr=$(docker exec "clab-$LAB-pc-$c" traceroute -n -w 2 -m 6 $SRV 2>/dev/null | tail -n +2)
  echo "$tr" | grep -q " 100\.64\." && ! echo "$tr" | grep -q " 198\.51\.100\."
  res $? "pc-$c -> srv-juego por el operador"
done

echo "3. Fair play: RTT de cada club hasta el servidor (10 pings)"
declare -A R
for c in lis sto; do
  R[$c]=$(docker exec "clab-$LAB-pc-$c" ping -c 10 -i 0.2 -W 2 $SRV 2>/dev/null | awk -F'/' '/^rtt|^round-trip/ {printf "%.0f", $5}')
  [ -n "${R[$c]}" ]; res $? "RTT pc-$c: ${R[$c]:-sin respuesta} ms"
done
if [ -n "${R[lis]}" ] && [ -n "${R[sto]}" ]; then
  d=$(( ${R[sto]} - ${R[lis]} )); d=${d#-}
  if [ "$d" -le "$FAIR" ]; then echo "        Diferencia $d ms: dentro del límite de $FAIR ms"
  else echo "        Diferencia $d ms: supera el límite de $FAIR ms (explicad qué proponéis en la memoria)"; fi
fi

echo
echo "Pruebas a mano (contad los pings perdidos y adjuntad las capturas):"
echo "  ping en marcha:   docker exec -it clab-$LAB-pc-lis ping -i 0.2 $SRV"
echo "  fallo visible:    bash wan.sh enlace lis       ...  bash wan.sh restaurar lis"
echo "  fallo silencioso: bash wan.sh silencioso lis   ...  bash wan.sh restaurar lis   (sin BFD y con BFD)"
echo "  durante el fallo, el traceroute debe pasar por Internet (198.51.100.x); al restaurar, volver al operador."
echo
echo "Resultado: $ok correctas, $ko pendientes o incorrectas"

#!/usr/bin/env bash
# Comprobaciones de la maqueta del E2 (fabric leaf & spine).
# Uso: bash check.sh   (con el lab desplegado). Si habéis cambiado el rango, editad las variables.

LAB=e2
P=10.100            # primeros dos bytes de vuestro rango
ok=0; ko=0

res() { if [ "$1" -eq 0 ]; then echo "  OK    $2"; ok=$((ok+1)); else echo "  FALLO $2"; ko=$((ko+1)); fi; }

lo_ping() {  # leaf origen, loopback origen, loopback destino
  docker exec "clab-$LAB-$1" ip netns exec srbase-default ping -c 2 -W 1 -I "$2" "$3" >/dev/null 2>&1
  res $? "$1 ($2) -> loopback $3"
}

srv_ping() {  # servidor origen, IP destino, descripción
  docker exec "clab-$LAB-$1" ping -c 3 -W 1 "$2" >/dev/null 2>&1
  res $? "$3"
}

echo "1. Underlay: los loopbacks de los leafs se alcanzan entre sí (routing entre leafs y spines)"
lo_ping leaf1 $P.254.11 $P.254.12
lo_ping leaf1 $P.254.11 $P.254.13
lo_ping leaf2 $P.254.12 $P.254.13

echo "2. ECMP: en la tabla de leaf1, el loopback de leaf2 debe tener DOS siguientes saltos (uno por spine)"
out=$(docker exec "clab-$LAB-leaf1" sr_cli "show network-instance default route-table ipv4-unicast prefix $P.254.12/32" 2>/dev/null \
  | grep -A1 "^| $P.254.12/32" | cut -c1-150)
[ -n "$out" ] && echo "$out" | sed 's/^/        /' || echo "        (leaf1 no tiene ruta a $P.254.12/32)"
echo "   (revisadlo a mano y adjuntad la captura)"

echo "3. Overlay: la misma subred en dos leafs (VXLAN/EVPN)"
srv_ping srv-juego1 $P.110.12 "srv-juego1 -> srv-juego2 (misma subred, leafs distintos)"

echo "4. Avanzado: gateway anycast distribuido (routing entre subredes en el leaf)"
srv_ping srv-juego1 $P.110.1  "srv-juego1 -> gateway $P.110.1"
srv_ping srv-juego1 $P.130.13 "srv-juego1 -> srv-comp (otra subred)"

echo
echo "Prueba de caída de un spine (a mano): deja un ping en marcha desde srv-juego1 a srv-juego2"
echo "  docker exec -it clab-$LAB-srv-juego1 ping -i 0.2 $P.110.12"
echo "y en otro terminal provocad la caída de spine1 de las dos formas del README (interfaces y docker pause)."
echo
echo "Resultado: $ok correctas, $ko pendientes o incorrectas"

#!/usr/bin/env bash
# Retardos y fallos de la maqueta del E3.
#   bash wan.sh retardos              aplica el retardo de cada ciudad (hacedlo después de cada deploy)
#   bash wan.sh enlace lis|sto        fallo visible: el CE desactiva su interfaz hacia el operador
#   bash wan.sh silencioso lis|sto    fallo silencioso: el enlace con el operador sigue arriba pero pierde todo
#   bash wan.sh restaurar lis|sto     deshace los dos fallos
#   bash wan.sh ver                   muestra los retardos aplicados
# Retardo de ida en cada extremo del enlace (RTT = 2 x valor): por el operador, Lisboa 12 ms y Estocolmo 25 ms;
# por Internet, un 20 % más.
LAB=e3
declare -A OP=([lis]=12 [sto]=25) INET=([lis]=15 [sto]=30) OPIF=([lis]=e1-2 [sto]=e1-3) INIF=([lis]=e1-2 [sto]=e1-3)

netem() { sudo containerlab tools netem set -n "clab-$LAB-$1" -i "$2" "${@:3}" >/dev/null && echo "  $1 $2 ${*:3}"; }

retardos_club() {  # club [pérdida en el enlace del operador]
  local c=$1 loss=${2:-0}
  netem "ce-$c" e1-1 --delay "${OP[$c]}ms" --loss "$loss"
  netem op "${OPIF[$c]}" --delay "${OP[$c]}ms" --loss "$loss"
  netem "ce-$c" e1-2 --delay "${INET[$c]}ms"
  netem inet "${INIF[$c]}" --delay "${INET[$c]}ms"
}

srcli() { { echo "enter candidate"; echo "$2"; echo "commit now"; } | docker exec -i "clab-$LAB-$1" sr_cli >/dev/null; }

case "$1" in
  retardos)   retardos_club lis; retardos_club sto ;;
  enlace)     srcli "ce-$2" "set / interface ethernet-1/1 admin-state disable"; echo "  ce-$2 ethernet-1/1 desactivada" ;;
  silencioso) retardos_club "$2" 100 ;;
  restaurar)  srcli "ce-$2" "set / interface ethernet-1/1 admin-state enable"; retardos_club "$2" ;;
  ver)        for n in ce-lis ce-sto op inet; do sudo containerlab tools netem show -n "clab-$LAB-$n"; done ;;
  *)          sed -n '2,9p' "$0"; exit 1 ;;
esac

# OVMS y la red: conexiones observadas (9 dic 2026)

Pregunta: ¿abre OVMS conexiones fuera de la propia máquina? El bloqueo de salida solo cubre a los procesos de Python, así que se observó a OVMS desde fuera.

**Método.** Con `ss -tunap` (TCP y UDP, escuchando y conectados) se anotó cada segundo, durante 5 minutos, toda línea del proceso `ovms`; mientras tanto se arrancó `bash servir.sh` y se corrió `python comprobar_local.py` (buscar a una paciente y su historial, ~75 s). Se guardó con `sort -u` en `/tmp/ovms_conexiones.txt` y se filtró lo que no fuera `127.0.0.1`.

**Resultado.**
| Estado | Local | Remoto | Observación |
|---|---|---|---|
| LISTEN | 127.0.0.1:8000 | cualquiera | 16 sockets de escucha del mismo puerto (descriptores 64 a 94) |
| ESTAB | 127.0.0.1:8000 | 127.0.0.1:43794 y 127.0.0.1:44262 | clientes en la propia máquina (agente y MCP) |
| CLOSE-WAIT | 127.0.0.1:8000 | 127.0.0.1:44262 | cierre normal de un cliente local |

- Todas las líneas son de `127.0.0.1`; el filtro de lo que no es local salió **vacío**.
- No apareció ningún socket UDP (ningún intento de resolver nombres) ni otros puertos de escucha (no hay gRPC abierto).
- El archivo trae líneas repetidas porque los espacios de `ss` cambian y `sort -u` no las junta; el contenido es el de la tabla.

**Límites.** Es un muestreo de 1 segundo: una conexión más corta se podría perder. No se capturaron paquetes. Solo cubre esa ventana de 5 minutos y esa tarea. No demuestra que OVMS no envíe telemetría en otra circunstancia. Se refuerza con la prueba sin Wi-Fi del 7 dic, donde OVMS respondió sin red.

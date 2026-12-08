# ADR-026 — Bloqueo de conexiones salientes

- **Estado:** Aceptada · implementada el 7 dic
- **Fecha:** 2026-12-03

## Contexto
Que el diseño no use servicios externos no impide que una biblioteca o un cambio futuro intente conectarse.

## Decisión
El agente y el servidor MCP bloquean toda conexión y consulta de nombres que no vaya a la propia máquina y registran el intento (`agente/bloqueo.py`, con `sys.addaudithook`). Se apaga solo con `BLOQUEO_SALIDA=0`, para comparar antes y después. El cliente del modelo ignora los proxies del sistema.

## Alternativa descartada
Solo apagar el Wi-Fi: demuestra una corrida, no un control. Reglas de firewall del sistema: requieren administrador y son difíciles de reproducir.

## Consecuencias y límites
- Un bloqueo dentro de Python no cubre a OVMS, a otros programas ni a código nativo que abra su propia conexión.
- Un programa en la propia máquina que reenvíe tráfico (por ejemplo, un proxy local) sí pasaría.
- Quien pueda cambiar las variables de entorno puede apagarlo.
- La prueba con Wi-Fi apagado se hace de todos modos.

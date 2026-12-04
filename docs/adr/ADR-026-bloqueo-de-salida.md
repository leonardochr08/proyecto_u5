# ADR-026 — Bloqueo de conexiones salientes

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
Que el diseño no use servicios externos no impide que una biblioteca o un cambio futuro intente conectarse.

## Decisión
El agente y el servidor MCP bloquean toda conexión que no vaya a la propia máquina y registran el intento. El cliente del modelo ignora los proxies del sistema.

## Alternativa descartada
Solo apagar el Wi-Fi: demuestra una corrida, no un control. Reglas de firewall del sistema: requieren administrador y son difíciles de reproducir.

## Consecuencias y límites
- Un bloqueo dentro de Python no cubre a OVMS, a otros programas ni a código nativo que abra su propia conexión.
- La prueba con Wi-Fi apagado se hace de todos modos.

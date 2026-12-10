# ADR-021 — La afirmación es "offline-capable"

- **Estado:** Aceptada · prueba sin red hecha el 7 dic 2026; falta repetirla en una sola toma para el video
- **Fecha:** 2026-12-03

## Contexto
Hay que declarar una afirmación precisa de localidad.

## Decisión
**Offline-capable:** después de la preparación, la tarea principal se completa sin red. Se demostrará repitiéndola con el Wi-Fi apagado.

## Alternativa descartada
"100 % privado": no se puede demostrar. "Local-only": la preparación descarga de internet y el equipo sigue teniendo red.

## Consecuencias y límites
- No afirma que nada pueda salir del equipo.
- Correr local no basta para la soberanía: el modelo, el servidor y las bibliotecas los hacen terceros, y los datos quedan sin cifrar en disco.

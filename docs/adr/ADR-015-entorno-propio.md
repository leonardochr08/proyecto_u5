# ADR-015 — Entorno virtual propio del agente local

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
No se debe tocar el entorno del 4.4.

## Decisión
`~/environments/.proyectoU5Env`, con las versiones fijadas en `requirements.txt`.

## Alternativa descartada
Reutilizar `.proyecto4Env`: solo se usó para comprobar que las pruebas pasaban en la copia.

## Consecuencias y límites
- La instalación desde una carpeta limpia todavía no se ha probado.

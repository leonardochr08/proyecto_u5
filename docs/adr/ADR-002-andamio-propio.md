# ADR-002 — Andamio propio en lugar del cuaderno del Laboratorio 11

- **Estado:** Aceptada
- **Fecha:** 2026-12-01

## Contexto
El Laboratorio 11 es un cuaderno-andamio que trae `construir_agente()`, `correr_casos()` y `decidir()` con bitácora. No lo tenemos.

## Decisión
Se arma un andamio equivalente a partir de las láminas 4.1 a 4.4, en módulos de Python dentro del repo, con un cuaderno de demostración encima.

## Alternativas
- Esperar el cuaderno oficial: no hay tiempo (entrega el 11 de diciembre).

## Consecuencias
- Las piezas siguen los nombres de las láminas (`construir_agente`, `correr_casos`, `decidir`, `AUDITORIA`) para que el reporte las pueda señalar.
- La política y los datos se prueban **sin modelo** y sin llave.
- Se dibuja el diagrama de arquitectura a mano; el código solo imprime el grafo como texto.

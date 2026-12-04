# ADR-003 — Caso: agente administrativo de consultorio con datos sintéticos

- **Estado:** Aceptada · heredada del 4.4, ya en el código
- **Fecha:** 2026-12-03

## Contexto
Los expedientes clínicos son datos sensibles: es una razón concreta para querer que no salgan de la máquina.

## Decisión
El agente busca pacientes, consulta y amplía su historial y gestiona citas. Todo dato es sintético.

## Alternativa descartada
Cambiar de caso: habría que rehacer herramientas, política y pruebas.

## Consecuencias y límites
- No se usan datos reales, tampoco en el video ni en capturas.
- El agente no diagnostica ni da consejo médico.

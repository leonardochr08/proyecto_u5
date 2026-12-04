# ADR-014 — Python y versiones

- **Estado:** Aceptada · implementada en la conversión; pendiente en el agente
- **Fecha:** 2026-12-03

## Contexto
El Python 3.11.0rc1 del sistema no carga torch.

## Decisión
- Conversión de modelos: Python 3.10 (openvino 2026.4.1, optimum-intel 2.2.0, nncf 3.4.0).
- Agente: Python 3.11, sin torch.
- Servidor: OVMS 2026.4.1.

## Alternativa descartada
Un solo entorno para todo: mezcla dependencias pesadas de conversión con las del agente.

## Consecuencias y límites
- Requisitos del sistema para el README: `python3.10-venv`, `libxml2` y `curl`.
- `descargar.sh` no fija las versiones de `optimum` ni `nncf`: repetirlo otro día puede instalar otras.
- Dos entornos que documentar en el README.
- 3.11.0rc1 es una versión preliminar.

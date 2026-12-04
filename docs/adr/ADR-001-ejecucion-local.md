# ADR-001 — Ejecución local en JupyterLab, no en Colab

- **Estado:** Aceptada (supuesto sin confirmar con el profesor)
- **Fecha:** 2026-12-01

## Contexto
Las láminas del 4.1 dicen "abre Colab y pega tu llave", pero ninguna exige Colab para el proyecto. Se calificará el agente, el repositorio, las trazas y el reporte. El profesor no respondió la pregunta.

## Decisión
Se trabaja en local, en el entorno `.jupyterLabEnv` (Python 3.11), con el repositorio en `Módulo 4/4.4/Proyecto`. El README explica cómo correrlo.

## Alternativas
- Colab: disco efímero, más difícil manejar secretos y servidores MCP.

## Consecuencias
- Llaves como variables de entorno cargadas con direnv (ADR-013), nunca en el código.
- El código no debe depender de `google.colab`.
- Si el profesor exigiera Colab, el mismo repo se clona allí.
- Documentar en el reporte que no se dispuso del Formato de reporte oficial ni de respuesta del profesor.

# ADR-013 — El agente local funciona sin llaves

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
El 4.4 cargaba llaves de Gemini, LangSmith y Google con direnv.

## Decisión
El agente no necesita ni lee esas llaves. El servidor MCP deja de recibir `GOOGLE_API_KEY`. El cliente usa un valor de relleno porque hoy OVMS no valida llave; usar `--api_key_file` está por decidir.

## Alternativa descartada
Conservar las llaves por compatibilidad: abre un camino de salida innecesario.

## Consecuencias y límites
- Sin llave, cualquier programa del equipo puede usar la API local (ver matriz, R4).

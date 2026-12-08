"""Utilidades compartidas por las pruebas: embeddings falsos sin llave ni red."""
import math
import re

import pytest
from langchain_core.embeddings import Embeddings

from agente.almacen import _normalizar


class EmbeddingsPalabras(Embeddings):
    """Bolsa de palabras normalizada: textos con palabras en común quedan cerca.

    No es semántica de verdad, pero permite probar el orden de resultados, el
    filtro por paciente y la sincronización del índice sin llamar a Gemini.
    """

    def __init__(self):
        self.llamadas = 0

    def _vector(self, texto: str) -> list[float]:
        dim = 256
        v = [0.0] * dim
        for palabra in re.findall(r"\w+", _normalizar(texto)):
            if len(palabra) > 3:
                v[sum(map(ord, palabra)) % dim] += 1.0
        norma = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norma for x in v]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.llamadas += 1
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        self.llamadas += 1
        return self._vector(text)


@pytest.fixture
def embeddings_falsos():
    return EmbeddingsPalabras()


@pytest.fixture(autouse=True)
def sin_trazas(monkeypatch):
    """Las pruebas no mandan trazas a LangSmith aunque el shell lo tenga activo."""
    monkeypatch.setenv("LANGSMITH_TRACING", "false")


@pytest.fixture(autouse=True)
def datos_temporales(monkeypatch, tmp_path):
    """Las pruebas no escriben en la agenda, los borradores ni la bitácora del proyecto."""
    monkeypatch.setattr("agente.sesion.CARPETA_DATOS", tmp_path)
    monkeypatch.delenv("BLOQUEO_SALIDA", raising=False)
    monkeypatch.delenv("PROBAR_SALIDA", raising=False)


@pytest.fixture
def anyio_backend():
    return "asyncio"

"""Búsqueda semántica en el historial (RAG) sobre el almacén en memoria (ADR-005, ADR-016).

Las notas se indexan en un `InMemoryVectorStore` de LangChain. El índice se
construye la primera vez que se busca (así el servidor arranca sin red) y
después se mantiene al día con cada nota agregada o borrada.

Los embeddings se inyectan con una fábrica: en producción son los de Gemini;
en las pruebas, unos falsos que no necesitan llave.
"""
from __future__ import annotations

import os
from collections.abc import Callable

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore

from agente.almacen import Almacen, ErrorAlmacen

MODELO_EMBEDDINGS_POR_DEFECTO = "gemini-embedding-001"
MAX_RESULTADOS = 5


def embeddings_gemini() -> Embeddings:
    """Embeddings de Gemini. Falla con un mensaje claro si falta la llave (ADR-013)."""
    if not os.environ.get("GOOGLE_API_KEY"):
        raise ErrorAlmacen(
            "Falta GOOGLE_API_KEY en el entorno del servidor MCP: "
            "no se puede buscar en el historial (ver ADR-016)."
        )
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    modelo = os.environ.get("GEMINI_EMBEDDING_MODEL", MODELO_EMBEDDINGS_POR_DEFECTO)
    return GoogleGenerativeAIEmbeddings(model=modelo)


def _documento(nota: dict) -> Document:
    return Document(
        id=nota["id"],
        page_content=nota["texto"],
        metadata={"nota_id": nota["id"], "paciente_id": nota["paciente_id"], "fecha": nota["fecha"]},
    )


class IndiceHistorial:
    def __init__(self, almacen: Almacen, fabrica_embeddings: Callable[[], Embeddings] = embeddings_gemini):
        self._almacen = almacen
        self._fabrica = fabrica_embeddings
        self._indice: InMemoryVectorStore | None = None

    @property
    def construido(self) -> bool:
        return self._indice is not None

    def _asegurar(self) -> InMemoryVectorStore:
        if self._indice is None:
            indice = InMemoryVectorStore(self._fabrica())
            notas = list(self._almacen.notas.values())
            if notas:
                indice.add_documents([_documento(n) for n in notas], ids=[n["id"] for n in notas])
            self._indice = indice
        return self._indice

    def buscar(self, paciente_id: str, consulta: str, k: int = 3) -> list[dict]:
        """Notas del paciente más parecidas a la consulta, con su ID para citarlas."""
        self._almacen.obtener_paciente(paciente_id)  # error claro si no existe
        if not consulta.strip():
            raise ErrorAlmacen("La consulta no puede estar vacía.")
        k = max(1, min(int(k), MAX_RESULTADOS))
        resultados = self._asegurar().similarity_search_with_score(
            consulta, k=k, filter=lambda d: d.metadata["paciente_id"] == paciente_id
        )
        return [
            {
                "nota_id": doc.metadata["nota_id"],
                "fecha": doc.metadata["fecha"],
                "texto": doc.page_content,
                "similitud": round(float(puntaje), 3),
            }
            for doc, puntaje in resultados
        ]

    # ---- sincronización con el almacén ---------------------------------
    # Si el índice aún no existe no hay nada que hacer: al construirse leerá
    # el almacén tal como esté en ese momento.
    def nota_agregada(self, nota: dict) -> None:
        if self._indice is not None:
            self._indice.add_documents([_documento(nota)], ids=[nota["id"]])

    def notas_borradas(self, nota_ids: list[str]) -> None:
        if self._indice is not None and nota_ids:
            self._indice.delete(ids=nota_ids)

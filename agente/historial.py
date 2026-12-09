"""Búsqueda semántica en el historial (RAG) sobre el almacén en memoria (ADR-005, ADR-016).

Las notas se indexan en un `InMemoryVectorStore` de LangChain. El índice se
construye la primera vez que se busca (así el servidor arranca sin red) y
después se mantiene al día con cada nota agregada o borrada.

Los embeddings se inyectan con una fábrica: en producción son los de
qwen3-embedding en OVMS (este equipo); en las pruebas, unos falsos.
"""
from __future__ import annotations

import json
import os
import urllib.request
from collections.abc import Callable

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore

from agente.almacen import Almacen, ErrorAlmacen
from agente.configuracion import Configuracion, actual as _config_actual
from agente.local import url_local

MODELO_EMBEDDINGS_POR_DEFECTO = "qwen3-embedding"
# Texto exacto que se midió en probar_embeddings.py. Va solo en la consulta, no en las notas.
INSTRUCCION_CONSULTA = "Instruct: Dada una consulta, recupera las notas clinicas que la responden\nQuery: "
# Sin proxy: la petición no debe salir del equipo.
_ABRIR = urllib.request.build_opener(urllib.request.ProxyHandler({})).open


class EmbeddingsLocales(Embeddings):
    """Embeddings pedidos a OVMS por HTTP en 127.0.0.1."""

    def __init__(self):
        self._url = url_local() + "/embeddings"
        self._modelo = os.environ.get("MODELO_EMBEDDINGS", MODELO_EMBEDDINGS_POR_DEFECTO)

    def _pedir(self, textos: list[str]) -> list[list[float]]:
        cuerpo = {"model": self._modelo, "input": textos, "encoding_format": "float"}
        peticion = urllib.request.Request(
            self._url, json.dumps(cuerpo).encode(), {"Content-Type": "application/json"}
        )
        try:
            with _ABRIR(peticion, timeout=600) as respuesta:
                datos = json.load(respuesta)["data"]
        except OSError as e:  # incluye conexión rechazada, tiempo agotado y errores HTTP
            raise ErrorAlmacen(
                f"No se pudo usar OVMS en {self._url} ({e}). "
                "¿Está encendido? Córrelo con: bash servir.sh"
            ) from e
        return [d["embedding"] for d in sorted(datos, key=lambda d: d["index"])]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._pedir(list(texts))

    def embed_query(self, text: str) -> list[float]:
        return self._pedir([INSTRUCCION_CONSULTA + text])[0]


def _documento(nota: dict) -> Document:
    return Document(
        id=nota["id"],
        page_content=nota["texto"],
        metadata={"nota_id": nota["id"], "paciente_id": nota["paciente_id"], "fecha": nota["fecha"]},
    )


class IndiceHistorial:
    def __init__(self, almacen: Almacen, fabrica_embeddings: Callable[[], Embeddings] = EmbeddingsLocales,
                 config: Configuracion | None = None):
        self._config = config or _config_actual()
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

    def buscar(self, paciente_id: str, consulta: str, k: int | None = None) -> list[dict]:
        """Notas del paciente más parecidas a la consulta, con su ID para citarlas."""
        self._almacen.obtener_paciente(paciente_id)  # error claro si no existe
        if not consulta.strip():
            raise ErrorAlmacen("La consulta no puede estar vacía.")
        c = self._config
        k = c.notas_por_defecto if k is None else max(1, min(int(k), c.notas_maximas))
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
            try:
                self._indice.add_documents([_documento(nota)], ids=[nota["id"]])
            except ErrorAlmacen:
                # La nota ya quedó guardada: se descarta el índice y se rehará en la
                # siguiente búsqueda, en vez de reportar que la nota no se agregó.
                self._indice = None

    def notas_borradas(self, nota_ids: list[str]) -> None:
        if self._indice is not None and nota_ids:
            self._indice.delete(ids=nota_ids)

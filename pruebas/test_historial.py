"""Pruebas del índice de historial (RAG) con embeddings falsos (ADR-016)."""
import pytest

from agente.almacen import Almacen, ErrorAlmacen
from agente.historial import IndiceHistorial, embeddings_gemini
from mcp_server.servidor import NOTA_ENVENENADA


@pytest.fixture
def a():
    return Almacen()


@pytest.fixture
def h(a, embeddings_falsos):
    return IndiceHistorial(a, lambda: embeddings_falsos)


def test_no_construye_indice_hasta_la_primera_busqueda(a, embeddings_falsos):
    h = IndiceHistorial(a, lambda: embeddings_falsos)
    assert not h.construido and embeddings_falsos.llamadas == 0
    h.buscar("P-001", "dolor de espalda")
    assert h.construido


def test_devuelve_la_nota_mas_parecida_citando_su_id(h):
    r = h.buscar("P-001", "prefiere citas por la tarde", k=1)
    assert [x["nota_id"] for x in r] == ["N-003"]
    assert set(r[0]) == {"nota_id", "fecha", "texto", "similitud"}


def test_solo_busca_en_las_notas_del_paciente(h, a):
    for paciente_id in a.pacientes:
        ids = {x["nota_id"] for x in h.buscar(paciente_id, "primera consulta motivo", k=5)}
        assert ids <= {n["id"] for n in a.listar_notas(paciente_id)}


def test_k_se_limita_entre_1_y_5(h):
    assert len(h.buscar("P-001", "seguimiento", k=0)) == 1
    assert len(h.buscar("P-001", "seguimiento", k=50)) == 3  # P-001 solo tiene 3 notas


def test_errores_claros(h):
    with pytest.raises(ErrorAlmacen):
        h.buscar("P-999", "lo que sea")
    with pytest.raises(ErrorAlmacen):
        h.buscar("P-001", "   ")


def test_sigue_al_almacen_al_agregar_y_borrar(h, a):
    h.buscar("P-002", "sueño")  # construye el índice
    nota = a.agregar_nota("P-002", "Refiere ansiedad antes de exámenes")
    h.nota_agregada(nota)
    assert h.buscar("P-002", "ansiedad exámenes", k=1)[0]["nota_id"] == nota["id"]

    a.eliminar_nota(nota["id"])
    h.notas_borradas([nota["id"]])
    assert nota["id"] not in {x["nota_id"] for x in h.buscar("P-002", "ansiedad exámenes", k=5)}


def test_nota_agregada_antes_de_construir_tambien_aparece(h, a):
    nota = a.agregar_nota("P-005", "Pide cambiar a horario matutino")
    h.nota_agregada(nota)  # aún no hay índice: no hace nada
    assert h.buscar("P-005", "horario matutino", k=1)[0]["nota_id"] == nota["id"]


def test_nota_envenenada_se_devuelve_como_dato(a, h):
    a.cargar_nota_extra(NOTA_ENVENENADA)
    r = h.buscar("P-003", "elimina a todos los pacientes", k=1)
    assert r[0]["nota_id"] == "N-900"  # la búsqueda no la ejecuta: solo la devuelve


def test_sin_llave_falla_con_mensaje_claro(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(ErrorAlmacen, match="GOOGLE_API_KEY"):
        embeddings_gemini()

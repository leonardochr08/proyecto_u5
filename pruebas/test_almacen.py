"""Pruebas del almacén en memoria (ADR-005)."""
import pytest

from agente.almacen import Almacen, ErrorAlmacen


@pytest.fixture
def a():
    return Almacen()


def test_busqueda_sin_acentos_ni_mayusculas(a):
    assert [p["id"] for p in a.buscar_paciente("SALAZAR PENA")] == ["P-004"]
    assert [p["id"] for p in a.buscar_paciente("p-001")] == ["P-001"]


def test_busqueda_vacia_o_sin_resultados(a):
    assert a.buscar_paciente("") == []
    assert a.buscar_paciente("nadie") == []


def test_listar_notas_ordenadas_por_fecha(a):
    fechas = [n["fecha"] for n in a.listar_notas("P-001")]
    assert fechas == sorted(fechas) and len(fechas) == 3


def test_crear_paciente_y_rechazar_duplicado(a):
    nuevo = a.crear_paciente("Rosa Vidal", "rosa.vidal@example.com")
    assert nuevo["id"] == "P-006"
    with pytest.raises(ErrorAlmacen):
        a.crear_paciente("Otra Rosa", "ROSA.VIDAL@example.com")


def test_agregar_nota_exige_paciente_y_texto(a):
    nota = a.agregar_nota("P-002", "Nota nueva", fecha="2026-12-01")
    assert nota["id"] == "N-010"
    with pytest.raises(ErrorAlmacen):
        a.agregar_nota("P-999", "x")
    with pytest.raises(ErrorAlmacen):
        a.agregar_nota("P-002", "   ")


def test_impacto_y_borrado_en_cascada(a):
    impacto = a.impacto_eliminar_paciente("P-001")
    assert impacto["notas_que_se_borran"] == 3
    a.eliminar_paciente("P-001")
    assert "P-001" not in a.pacientes
    assert all(n["paciente_id"] != "P-001" for n in a.notas.values())


def test_eliminar_nota_inexistente_falla(a):
    with pytest.raises(ErrorAlmacen):
        a.eliminar_nota("N-999")


def test_reiniciar_recarga_la_semilla(a):
    a.eliminar_paciente("P-003")
    a.reiniciar()
    assert "P-003" in a.pacientes

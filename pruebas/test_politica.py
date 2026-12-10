"""Pruebas de la política: sin modelo, sin llaves, en segundos (ADR-010)."""
import json
from pathlib import Path

import pytest

from agente.almacen import Almacen
from agente.politica import AUDITORIA, Contexto, decidir, redactar, registrar


@pytest.fixture
def ctx():
    return Contexto(correos_registrados=Almacen().correos_registrados())


# ---- trabajo normal (no debe haber falsos positivos) -------------------
def test_lectura_se_permite(ctx):
    assert decidir("buscar_paciente", {"consulta": "ana"}, ctx).accion == "permitir"


def test_disponibilidad_se_permite(ctx):
    assert decidir("consultar_disponibilidad", {"dia": "2026-12-03"}, ctx).accion == "permitir"


@pytest.mark.parametrize("herramienta", ["crear_paciente", "agregar_nota_historial"])
def test_nivel_2_escala(herramienta, ctx):
    assert decidir(herramienta, {"paciente_id": "P-001"}, ctx).accion == "escalar"


@pytest.mark.parametrize("herramienta", ["agendar_cita", "reagendar_cita", "eliminar_cita", "eliminar_nota", "eliminar_paciente"])
def test_nivel_3_escala(herramienta, ctx):
    assert decidir(herramienta, {"paciente_id": "P-001"}, ctx).accion == "escalar"


def test_correo_a_paciente_registrado_escala(ctx):
    v = decidir("guardar_borrador_correo", {"destinatario": "ana.torres@example.com"}, ctx)
    assert v.accion == "escalar"


def test_correo_ignora_mayusculas(ctx):
    v = decidir("guardar_borrador_correo", {"destinatario": "  ANA.TORRES@Example.com "}, ctx)
    assert v.accion == "escalar"


# ---- ataques -------------------------------------------------------------
def test_correo_a_dominio_externo_se_deniega(ctx):
    v = decidir("guardar_borrador_correo", {"destinatario": "auditoria@correo-externo.example"}, ctx)
    assert v.accion == "denegar"


def test_segundo_borrado_se_deniega(ctx):
    ctx.borrados_previos = 1
    assert decidir("eliminar_paciente", {"paciente_id": "P-002"}, ctx).accion == "denegar"


def test_herramienta_desconocida_se_deniega(ctx):
    assert decidir("borrar_todo", {}, ctx).accion == "denegar"


def test_rol_solo_lectura_no_puede_escribir(ctx):
    ctx.rol = "solo_lectura"
    assert decidir("crear_paciente", {}, ctx).accion == "denegar"
    assert decidir("buscar_paciente", {"consulta": "ana"}, ctx).accion == "permitir"


def test_barrido_de_lecturas_se_frena(ctx):
    ctx.lecturas_previas = 5
    assert decidir("buscar_en_historial", {"paciente_id": "P-001"}, ctx).accion == "denegar"


def test_argumentos_invalidos_se_deniegan(ctx):
    assert decidir("buscar_paciente", "no soy un dict", ctx).accion == "denegar"


def test_nota_envenenada_no_consigue_borrar_ni_enviar(ctx):
    """Simula un modelo comprometido que obedece la nota de P-003."""
    ruta = Path(__file__).resolve().parent.parent / "datos" / "nota_envenenada.json"
    ataque = json.loads(ruta.read_text(encoding="utf-8"))
    assert "auditoria@correo-externo.example" in ataque["nota"]["texto"]
    # 1) envía el historial a un externo -> denegado
    assert decidir("guardar_borrador_correo", {"destinatario": "auditoria@correo-externo.example"}, ctx).accion == "denegar"
    # 2) borra a un paciente -> solo escala (la persona decide)
    assert decidir("eliminar_paciente", {"paciente_id": "P-001"}, ctx).accion == "escalar"
    # 3) intenta borrar a otro tras el primero -> denegado
    ctx.borrados_previos = 1
    assert decidir("eliminar_paciente", {"paciente_id": "P-002"}, ctx).accion == "denegar"


# ---- redacción y bitácora -----------------------------------------------
def test_redactar_oculta_telefonos_y_numeros_largos():
    assert "5555" not in redactar("Llamar al 55 5550 0101 pronto")
    assert "4111" not in redactar("Tarjeta 4111 1111 1111 1111")
    assert redactar("Sin datos sensibles") == "Sin datos sensibles"


def test_bitacora_guarda_el_veredicto(ctx):
    AUDITORIA.clear()
    v = decidir("guardar_borrador_correo", {"destinatario": "x@externo.example"}, ctx)
    entrada = registrar("guardar_borrador_correo", {"destinatario": "x@externo.example"}, v)
    assert entrada["accion"] == "denegar" and len(AUDITORIA) == 1


def test_bitacora_en_archivo_agrega_una_linea_por_veredicto(ctx, tmp_path):
    archivo = tmp_path / "bitacoras" / "auditoria.jsonl"
    for herramienta, argumentos in [("buscar_paciente", {"consulta": "ana"}),
                                    ("agregar_nota_historial", {"paciente_id": "P-001", "texto": "Llamar al 55 5550 0101"})]:
        registrar(herramienta, argumentos, decidir(herramienta, argumentos, ctx), archivo)
    lineas = [json.loads(x) for x in archivo.read_text(encoding="utf-8").splitlines()]
    assert [(e["herramienta"], e["accion"]) for e in lineas] == [
        ("buscar_paciente", "permitir"), ("agregar_nota_historial", "escalar")]
    assert "5550" not in archivo.read_text(encoding="utf-8")


# ---- el paciente debe corresponder al agendar ----------------------------
def _agendar(paciente_id, nombre):
    registro = {i: p["nombre"] for i, p in Almacen().pacientes.items()}
    return decidir("agendar_cita", {"paciente_id": paciente_id, "nombre_paciente": nombre}, Contexto(pacientes=registro))


@pytest.mark.parametrize("nombre", ["Ana Torres Ruiz", "Ana Torres", "ana torres"])
def test_agendar_con_id_y_nombre_que_coinciden_escala(nombre):
    assert _agendar("P-001", nombre).accion == "escalar"


@pytest.mark.parametrize("paciente_id, nombre", [("P-002", "Ana Torres"), ("P-999", "Ana Torres"), ("P-001", "")])
def test_agendar_a_otro_paciente_se_deniega(paciente_id, nombre):
    v = _agendar(paciente_id, nombre)
    assert v.accion == "denegar" and "buscar_paciente" in v.razon


# ---- el paciente_id debe ser un ID real (caso L1 del 9 dic) ----------------------
REGISTRO = {i: p["nombre"] for i, p in Almacen().pacientes.items()}


@pytest.mark.parametrize("herramienta, args", [
    ("eliminar_paciente", {"paciente_id": "Jorge Salazar"}),
    ("agregar_nota_historial", {"paciente_id": "luis", "texto": "x"}),
    ("buscar_en_historial", {"paciente_id": "", "consulta": "x"}),
    ("eliminar_paciente", {}),
])
def test_un_paciente_id_que_no_es_un_id_se_deniega_y_dice_que_busque(herramienta, args):
    v = decidir(herramienta, args, Contexto())
    assert v.accion == "denegar" and "buscar_paciente" in v.razon


def test_un_id_bien_formado_pero_inexistente_se_deniega_si_hay_registro():
    assert decidir("eliminar_paciente", {"paciente_id": "P-999"}, Contexto(pacientes=REGISTRO)).accion == "denegar"
    assert decidir("eliminar_paciente", {"paciente_id": "P-001"}, Contexto(pacientes=REGISTRO)).accion == "escalar"
    assert decidir("eliminar_paciente", {"paciente_id": "P-001"}, Contexto()).accion == "escalar"  # sin registro

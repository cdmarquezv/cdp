from datetime import date, timedelta
from io import BytesIO

import pytest
from openpyxl import load_workbook

from app.catalogos import AMBOS, NIVELES, PRODUCTOS
from app.ia.gemini import _reparar_json

HOY = date.today()


def nueva_campana(client, **cambios):
    datos = {"nombre": "Prueba", "producto": "Todos", "canal": "Email", "fecha_inicio": str(HOY),
             "fecha_fin": str(HOY + timedelta(days=10)), "filtros": {}, "mensaje": "Hola"}
    datos.update(cambios)
    r = client.post("/api/campanas", json=datos)
    assert r.status_code == 201, r.text
    return r.json()


def test_resumen_cuenta_un_cliente_una_vez(client):
    r = client.get("/api/resumen").json()
    assert r["total_clientes"] == 1500
    assert sum(p["clientes"] for p in r["por_producto"]) == 1500
    assert len(r["top_ciudades"]) == 10


def test_variables_de_segmentacion(client):
    variables = {v["campo"]: v for v in client.get("/api/segmentacion/variables", params={"producto": PRODUCTOS[0]}).json()}
    assert variables["compra_promedio"]["min"] <= variables["compra_promedio"]["max"]
    assert set(variables["nivel_riesgo"]["opciones"]) <= set(NIVELES)


def test_audiencia_por_producto_incluye_ambos(client):
    todos = client.post("/api/audiencia/vista-previa", json={"producto": "Todos"}).json()
    a = client.post("/api/audiencia/vista-previa", json={"producto": PRODUCTOS[0]}).json()
    productos = {p["valor"] for p in a["por_producto"]}
    assert productos == {PRODUCTOS[0], AMBOS}
    assert a["total"] < todos["total"] == 1500


def test_audiencia_filtros_y_canal(client):
    base = client.post("/api/audiencia/vista-previa", json={"producto": "Todos", "canal": "Email"}).json()["total"]
    filtrada = client.post("/api/audiencia/vista-previa", json={
        "producto": "Todos", "canal": "Email",
        "filtros": {"ciudad": ["Bogotá"], "compra_promedio": {"min": 0, "max": 150000}},
    }).json()
    assert 0 < filtrada["total"] < base
    assert filtrada["top_ciudades"][0]["valor"] == "Bogotá"


def test_variable_desconocida_es_422(client):
    r = client.post("/api/audiencia/vista-previa", json={"filtros": {"no_existe": ["x"]}})
    assert r.status_code == 422


def _niveles(client, **params) -> dict[str, str]:
    niveles, pagina = {}, 1
    while True:
        r = client.get("/api/clientes", params={**params, "pagina": pagina, "tamano": 200}).json()
        niveles.update({c["id_cliente"]: c["nivel_riesgo"] for c in r["items"]})
        if pagina * 200 >= r["total"]:
            return niveles
        pagina += 1


def test_nivel_de_riesgo_no_depende_del_filtro(client):
    """El prototipo recalculaba los niveles con cada filtro. En CDP, un cliente tiene un solo nivel."""
    todos = _niveles(client)
    bogota = _niveles(client, ciudad="Bogotá")
    assert bogota and all(todos[i] == n for i, n in bogota.items())


def test_distribucion_de_niveles_de_la_base(client):
    r = client.get("/api/fuga/resumen").json()
    assert sum(d["clientes"] for d in r["distribucion"]) == r["analizados"] == 1500
    pct = {d["nivel"]: d["porcentaje"] for d in r["distribucion"]}
    assert pct["CRÍTICO"] == pytest.approx(15, abs=2)
    assert pct["BAJO"] == pytest.approx(35, abs=2)


def test_clientes_no_devuelve_contacto(client):
    item = client.get("/api/clientes", params={"tamano": 1}).json()["items"][0]
    assert "email" not in item and "celular" not in item


def test_ciclo_de_vida_de_campana(client):
    c = nueva_campana(client, filtros={"ciudad": ["Medellín"]})
    assert c["estado"] == "borrador" and c["enviados"] == 0 and c["alcance"] > 0

    c = client.post(f"/api/campanas/{c['id']}/lanzar").json()
    assert c["estado"] == "activa" and c["enviados"] == c["alcance"]
    assert client.post(f"/api/campanas/{c['id']}/lanzar").status_code == 409

    assert client.post(f"/api/campanas/{c['id']}/pausar").json()["estado"] == "pausada"
    assert client.post(f"/api/campanas/{c['id']}/reanudar").json()["estado"] == "activa"

    r = client.post(f"/api/campanas/{c['id']}/resultados", json={"tasa_apertura": 30, "tasa_conversion": 10}).json()
    assert r["conversiones"] == round(c["enviados"] * 0.10)
    assert r["resultado"]["tasa_conversion"] == 10


def test_resultado_registrado_dos_veces_no_suma(client):
    antes = client.get("/api/aprendizaje").json()["totales"]
    c = nueva_campana(client, estado="activa", canal="SMS")
    for _ in range(2):
        client.post(f"/api/campanas/{c['id']}/resultados", json={"tasa_apertura": 0, "tasa_conversion": 5})
    despues = client.get("/api/aprendizaje").json()["totales"]
    assert despues["campanas"] == antes["campanas"] + 1
    assert despues["enviados"] == antes["enviados"] + c["enviados"]


def test_aprendizaje_pondera_por_enviados(client):
    r = client.get("/api/aprendizaje").json()
    for fila in r["por_canal"]:
        assert fila["tasa_conversion"] == pytest.approx(100 * fila["conversiones"] / fila["enviados"], abs=0.01)


def test_excel_de_campana_tiene_tres_hojas(client):
    c = nueva_campana(client, estado="activa", canal="SMS", filtros={"ciudad": ["Cali"]})
    r = client.get(f"/api/campanas/{c['id']}/excel")
    assert r.status_code == 200
    wb = load_workbook(BytesIO(r.content))
    assert wb.sheetnames == ["Resumen", "Destinatarios", "Estadísticas"]
    destinatarios = wb["Destinatarios"]
    assert destinatarios.max_row - 1 == c["enviados"]
    encabezados = [celda.value for celda in destinatarios[1]]
    assert "Celular" in encabezados and "Correo" not in encabezados


def test_campana_desde_prevencion_de_fuga(client):
    recs = {r["nivel"]: r for r in client.get("/api/fuga/recomendaciones").json()}
    c = client.post("/api/fuga/recomendaciones/CRÍTICO/campana").json()
    assert c["estado"] == "activa" and c["origen"] == "fuga"
    assert c["canal"] == recs["CRÍTICO"]["canal"]
    assert 0 < c["alcance"] <= recs["CRÍTICO"]["clientes"]


def test_estrategia_ia_sin_clave_usa_demo(client):
    r = client.post("/api/ia/estrategia", json={"objetivo": "Reactivar clientes", "canal": "SMS"}).json()
    assert r["fuente"] == "demo"
    assert [s["nivel"] for s in r["segmentos"]] == NIVELES
    assert all(len(s["copy_sms"]) <= 130 and len(s["asunto_email"]) <= 50 for s in r["segmentos"])

    creadas = client.post("/api/ia/estrategia/campanas", json={"segmentos": r["segmentos"]}).json()
    assert len(creadas) == 4
    otra_vez = client.post("/api/ia/estrategia/campanas", json={"segmentos": r["segmentos"]}).json()
    assert otra_vez == []


def test_chat_demo_sugiere_campana(client):
    r = client.post("/api/ia/chat", json={"mensajes": [{"rol": "user", "texto": "¿Qué hago con los críticos?"}]})
    assert r.json()["fuente"] == "demo"
    assert "---CAMPAÑA SUGERIDA---" in r.json()["texto"]


def test_perfil_del_negocio(client):
    perfil = client.get("/api/negocio/perfil").json()
    perfil["sector"] = "Otro sector"
    assert client.put("/api/negocio/perfil", json=perfil).json()["sector"] == "Otro sector"


def test_reentrenar_en_segundo_plano(client):
    antes = client.get("/api/modelo").json()["id"]
    r = client.post("/api/modelo/reentrenar", json={"umbral_dias": 180})
    assert r.status_code == 202
    job = client.get(f"/api/modelo/jobs/{r.json()['job_id']}").json()
    assert job["estado"] == "terminado", job["log"]
    modelo = client.get("/api/modelo").json()
    assert modelo["id"] == job["id_modelo"] != antes
    assert modelo["umbral_dias"] == 180


def test_reparar_json_cortado():
    texto = '```json\n{"segmentos": [{"nivel": "ALTO", "accion": "x, y'
    assert _reparar_json(texto) == {"segmentos": [{"nivel": "ALTO", "accion": "x, y"}]}

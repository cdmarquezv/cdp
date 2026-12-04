"""Excel de campaña: Resumen, Destinatarios y Estadísticas."""

from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.campanas.servicio import filtro_de
from app.clientes.audiencia import VARIABLES
from app.clientes.excel import AZUL, AZUL_CLARO, FUENTE, estilo_encabezado, filas_clientes, hoja_tabla, respuesta_excel
from app.tablas import Campana, CampanaDestinatario

DIMENSIONES = ["Producto", "Ciudad", "Departamento", "Marca favorita", "Sexo", "Segmento de monto", "Nivel de riesgo"]


def _texto_filtros(filtros: dict) -> list[tuple[str, str]]:
    filas = []
    for campo, valor in filtros.items():
        etiqueta = VARIABLES.get(campo, (campo,))[0]
        texto = ", ".join(map(str, valor)) if isinstance(valor, list) else f"{valor['min']:,.0f} a {valor['max']:,.0f}"
        filas.append((etiqueta, texto))
    return filas


def excel_campana(db: Session, c: Campana) -> StreamingResponse:
    wb = Workbook()

    # 1. Resumen
    ws = wb.active
    ws.title = "Resumen"
    ws.append([f"Campaña: {c.nombre}"])
    ws["A1"].font = Font(name=FUENTE, bold=True, size=14, color=AZUL)
    datos = [
        ("Estado", c.estado), ("Producto", c.producto), ("Canal", c.canal), ("Prioridad", c.prioridad),
        ("Inicio", c.fecha_inicio.isoformat()), ("Fin", c.fecha_fin.isoformat()), ("Alcance", c.alcance),
        ("Enviados", c.enviados), ("Incentivo", c.incentivo), ("Asunto", c.asunto), ("Descripción", c.descripcion),
        ("Mensaje", c.mensaje),
    ]
    ws.append([])
    for fila in datos:
        ws.append(list(fila))
    ws.append([])
    ws.append(["Variables de segmentación"])
    ws.cell(ws.max_row, 1).font = Font(name=FUENTE, bold=True, color=AZUL)
    for fila in _texto_filtros(c.filtros or {}) or [("Sin filtros", "")]:
        ws.append(list(fila))
    for celda in ws["A"][2:]:
        if celda.value:
            celda.font = Font(name=FUENTE, bold=True)
            celda.fill = PatternFill("solid", fgColor=AZUL_CLARO)
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 80

    # 2. Destinatarios: la foto guardada al lanzar; si sigue en borrador, la audiencia de hoy.
    f = filtro_de(c)
    ids = None
    if c.enviados:
        ids = list(db.scalars(select(CampanaDestinatario.id_cliente).where(CampanaDestinatario.id_campana == c.id)))
    encabezados, filas = filas_clientes(db, f, ids=ids)
    hoja_tabla(wb.create_sheet("Destinatarios"), encabezados, filas)

    # 3. Estadísticas: top 15 de cada dimensión, con el % del segmento como fórmula.
    ws = wb.create_sheet("Estadísticas")
    total = len(filas)
    ws.append(["Total destinatarios", total])
    ws["A1"].font = Font(name=FUENTE, bold=True)
    for dimension in DIMENSIONES:
        i = encabezados.index(dimension)
        conteo: dict = {}
        for fila in filas:
            conteo[fila[i]] = conteo.get(fila[i], 0) + 1
        ws.append([])
        ws.append([dimension, "Clientes", "% del segmento"])
        estilo_encabezado(ws, ws.max_row)
        for valor, n in sorted(conteo.items(), key=lambda kv: -kv[1])[:15]:
            ws.append([valor if valor is not None else "Sin dato", n])
            r = ws.max_row
            ws.cell(r, 3, f"=B{r}/$B$1").number_format = "0.0%"
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["C"].width = 16

    return respuesta_excel(wb, f"campana_{c.id}.xlsx")

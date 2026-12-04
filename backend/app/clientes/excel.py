"""Exportes a Excel. Se generan en el servidor: los datos de contacto nunca viajan al frontend como tabla."""

from io import BytesIO

from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from app.clientes.audiencia import FiltroAudiencia, aplicar, consulta_base
from app.tablas import Cliente, Prediccion, ResumenCliente

AZUL_OSCURO, AZUL, AZUL_CLARO = "1E3A5F", "2563EB", "EFF6FF"
FUENTE = "Arial"

COLUMNAS_CLIENTE = [
    ("ID cliente", Cliente.id_cliente),
    ("Producto", Cliente.producto),
    ("Ciudad", Cliente.ciudad),
    ("Departamento", Cliente.departamento),
    ("Marca favorita", Cliente.marca_favorita),
    ("Sexo", Cliente.sexo),
    ("Edad", ResumenCliente.edad),
    ("Número de compras", ResumenCliente.nro_compras),
    ("Compra promedio", ResumenCliente.compra_promedio),
    ("Días desde la última compra", ResumenCliente.dias_ultima_compra),
    ("Segmento de monto", ResumenCliente.segmento_monto),
    ("Índice de riesgo", Prediccion.riesgo),
    ("Nivel de riesgo", Prediccion.nivel_riesgo),
]


def columnas_contacto(canal: str | None) -> list[tuple[str, object]]:
    if canal == "Email":
        return [("Correo", Cliente.email)]
    if canal in ("SMS", "WhatsApp"):
        return [("Celular", Cliente.celular)]
    return [("Correo", Cliente.email), ("Celular", Cliente.celular)]


def filas_clientes(db: Session, f: FiltroAudiencia, ids: list[str] | None = None, orden=None):
    columnas = COLUMNAS_CLIENTE + columnas_contacto(f.canal)
    stmt = consulta_base(db, *[c for _, c in columnas])
    stmt = stmt.where(Cliente.id_cliente.in_(ids)) if ids is not None else aplicar(stmt, f)
    if orden is not None:
        stmt = stmt.order_by(orden)
    return [t for t, _ in columnas], [list(fila) for fila in db.execute(stmt)]


def estilo_encabezado(ws, fila: int = 1) -> None:
    for celda in ws[fila]:
        celda.font = Font(name=FUENTE, bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor=AZUL_OSCURO)
        celda.alignment = Alignment(vertical="center")


def hoja_tabla(ws, encabezados: list[str], filas: list[list]) -> None:
    ws.append(encabezados)
    for fila in filas:
        ws.append(fila)
    estilo_encabezado(ws)
    ws.freeze_panes = "A2"
    for i, titulo in enumerate(encabezados, start=1):
        ws.column_dimensions[get_column_letter(i)].width = max(12, len(titulo) + 2)


def respuesta_excel(wb: Workbook, nombre: str) -> StreamingResponse:
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


def excel_clientes(db: Session, f: FiltroAudiencia, nombre: str, orden=None) -> StreamingResponse:
    encabezados, filas = filas_clientes(db, f, orden=orden)
    wb = Workbook()
    ws = wb.active
    ws.title = "Clientes"
    hoja_tabla(ws, encabezados, filas)
    return respuesta_excel(wb, nombre)

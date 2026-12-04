# CDP · Inteligencia comercial para prevenir la fuga de clientes

Prototipo funcional de CDP. Muestra de punta a punta cómo trabaja la plataforma, con **datos sintéticos**: ningún cliente, compra ni campaña es real.

CDP responde tres preguntas de un equipo comercial:

- **¿Qué clientes están por irse?** Un modelo de supervivencia (CoxPH) calcula el riesgo de fuga de cada cliente a partir de su historial de compras. Fuga = pasar más de N días sin comprar.
- **¿Qué hacer con cada grupo?** Se segmenta la base, se arman campañas por nivel de riesgo o con filtros propios, y la IA generativa (Gemini) propone canal, incentivo y textos para cada nivel.
- **¿Qué funcionó la última vez?** Se registran los resultados de cada campaña. CDP calcula qué canales e incentivos convierten mejor y se lo pasa a la IA como contexto.

| Capa | Tecnología |
|---|---|
| Backend | Python 3.12+ · FastAPI · SQLAlchemy 2 · lifelines (CoxPH) · pandas |
| Base de datos | SQLite en el prototipo; el esquema está pensado para PostgreSQL |
| IA generativa | Gemini (`google-genai`). Sin clave, responde con contenido de ejemplo |
| Frontend | Angular 22 (componentes standalone, signals) |

## Cómo correrlo

Requisitos: Python 3.12 o superior (probado con 3.14) y Node.js 20 o superior (probado con 24).

**1. Backend** (terminal 1)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

En el primer arranque se crea la base de demostración, en unos 15 segundos:
- 6.000 clientes y unas 70.000 compras sintéticas;
- el modelo de fuga entrenado y la calificación de toda la base;
- el perfil de una empresa ficticia y 7 campañas pasadas con sus resultados.

Para volver a empezar desde cero: `python -m app.seed`.

La documentación interactiva de la API queda en <http://localhost:8000/docs>.

**2. Frontend** (terminal 2)

```bash
cd frontend
npm install
npm start
```

Abre <http://localhost:4200>. El servidor de desarrollo reenvía `/api` al backend en el puerto 8000.

**3. Gemini (opcional)**

Copia `backend/.env.example` como `backend/.env` y pon tu clave en `GEMINI_API_KEY`. Sin clave, "Generar con IA" y el Asistente devuelven respuestas de ejemplo, marcadas como tales en pantalla.

**Pruebas del backend**

```bash
cd backend
pytest
```

## Recorrido sugerido para la demo

1. **Dashboard:** tamaño de la base, clientes por producto, top de ciudades y distribución del riesgo de fuga.
2. **Prevención de fuga:** cuántos clientes hay en cada nivel y la recomendación para cada uno. "Crear campaña" arma una campaña activa para todo un nivel.
3. **Clientes:** cada cliente con su índice y nivel de riesgo. Se filtra, se ordena y se descarga en Excel. El nivel de un cliente es el mismo con cualquier filtro.
4. **Generar con IA:** en tres pasos (segmentación, contexto y estrategia), la IA propone canal, momento, incentivo, asunto y textos de SMS y correo por nivel. Cada propuesta se convierte en campaña con un clic.
5. **Nueva campaña:** se arma una audiencia con cualquier combinación de variables (ciudad, compra promedio, días sin comprar, segmentos, nivel de riesgo…) y la vista previa se actualiza al instante. Se puede guardar como borrador, lanzar y descargar el Excel de 3 hojas.
6. **Campañas:** se lanza, pausa y finaliza cada campaña, y se registran las tasas reales de apertura y conversión.
7. **Aprendizaje:** conversión por canal, incentivo y mes, y la ficha del modelo de fuga. Desde aquí se reentrena el modelo con otra definición de fuga.
8. **Asistente:** chat con contexto del negocio y de lo aprendido. Cuando sugiere una campaña, un botón la abre ya llena en Nueva campaña.

## Cómo funciona por dentro

```
Compras ──► resumen por cliente (recencia, frecuencia, monto, segmentos)
   │
   └──► variables del modelo ──► CoxPH ──► índice de riesgo 0-100 + nivel ──► tabla de predicciones
                                                                                   │
  Pantallas (filtros, audiencias, campañas, IA) ◄─────────────── leen siempre de ──┘
```

- **Modelo de fuga.**
  - Cinco variables, calculadas siempre desde las compras: días con compra, ticket promedio, gasto total (log), meses activo y compras por mes.
  - La recencia no es una variable: define la fuga.
  - El modelo se entrena con un job y califica a toda la base de una vez. El resultado se guarda con la versión del modelo.
- **Índice de riesgo.** Es el percentil del cliente frente a toda la base, no una probabilidad. Los niveles salen de cortes fijos que se guardan con cada versión del modelo: hoy CRÍTICO es el 15 % más alto, ALTO el 20 %, MEDIO el 30 % y BAJO el 35 %.
- **Reentrenar.** Corre en segundo plano. La nueva versión reemplaza a la anterior en un solo paso, así que las pantallas nunca ven una calificación a medias.
- **Audiencias.** Una sola consulta (cliente + resumen + predicción vigente) atiende a todas las pantallas, así que los conteos coinciden entre ellas.
  - Con un producto entran sus clientes y los que tienen ambos.
  - Por canal solo entran los contactables: Email exige correo, SMS y WhatsApp exigen celular, "Ambos" exige cualquiera de los dos.
- **Aprendizaje.** Se calcula siempre desde campañas y resultados. Las tasas se ponderan por enviados: una campaña de 50 personas no pesa lo mismo que una de 50.000. Cada campaña tiene un solo resultado, y registrarlo otra vez lo reemplaza.
- **Lanzar no envía mensajes.** Marca la campaña como activa y guarda la lista de destinatarios para medir después. El envío se hace desde la plataforma de SMS o correo, con el Excel.

### Reglas de datos

- **A Gemini solo van agregados por segmento** (conteos, promedios, ciudades top) y el texto que escribe el usuario. Nunca identificaciones, correos, celulares ni filas de clientes.
- **Los datos de contacto no salen del backend.** Las tablas de la interfaz no los muestran; solo van en los Excel, que se generan en el servidor.
- **La clave de Gemini vive en el backend** y nunca llega al navegador.
- **Lo propio del negocio es configuración:** productos, incentivos, recomendaciones por nivel y umbral de fuga ([backend/app/catalogos.py](backend/app/catalogos.py) y variables de entorno).

### Estructura

```
backend/app/
  main.py, config.py, db.py, tablas.py, catalogos.py
  datos/        generador de datos sintéticos y resumen por cliente
  modelo/       entrenamiento, predicción, versiones y reentrenamiento en segundo plano
  clientes/     resumen, variables de segmentación, audiencias, clientes paginados, Excel
  campanas/     CRUD, estados, resultados, Excel de 3 hojas
  fuga/         resumen de riesgo y recomendaciones por nivel
  ia/           prompts, cliente de Gemini, respuestas de ejemplo
  aprendizaje/  métricas por canal, incentivo, mes y origen; contexto para la IA
  negocio/      perfil del negocio
backend/tests/  pruebas de la API (pytest)
frontend/src/app/
  api/          tipos y un servicio HTTP por módulo
  compartido/   gráficas, avisos, selección múltiple
  paginas/      las 8 pantallas
```

## De prototipo a producción

Esto es una demostración. Antes de usarlo con datos reales falta, como mínimo:

| Tema | Estado en el prototipo | Para producción |
|---|---|---|
| Datos | Sintéticos, generados al arrancar | Carga programada de clientes, contacto y compras desde los sistemas del negocio |
| Base | SQLite | PostgreSQL (`DATABASE_URL`); migraciones con Alembic |
| Autenticación | No hay | Login y roles, por lo menos para exportar datos de contacto y reentrenar |
| Modelo de fuga | Mismo diseño de duración del prototipo original | Revisión con analítica: el diseño mezcla dos relojes (vida activa y recencia), y por eso el C-index sale alto. Validar fuera de tiempo |
| % por nivel | 15 / 20 / 30 / 35 | Decisión de negocio |
| Umbral de fuga | 270 días | Decisión de negocio; se guarda con cada versión del modelo |
| WhatsApp | Exige celular contactable | Confirmar con mercadeo |
| Medición | Tasas registradas a mano | Cruzar los destinatarios guardados con las compras posteriores a la campaña |
| Envío | Exportar a Excel | Integración con la plataforma de SMS, correo o WhatsApp |
| Frontend | Estilos propios y gráficas en CSS | Identidad visual definitiva; tipos generados desde el OpenAPI (`openapi-typescript`) |
| Despliegue | Local | Contenedores, secretos en el gestor del entorno, logs centralizados |

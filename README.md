# Pre-entrega 5 — Agente de razonamiento cíclico con memoria persistente

**Python 3.12 · LangGraph · herramientas `@tool` · SQLite · `asyncio`**

Este proyecto implementa un agente de consulta de pedidos ficticios que **elige por sí mismo qué herramientas invocar**, vuelve al modelo después de cada ejecución y conserva el historial mediante checkpoints SQLite identificados por `thread_id`. Se entrega el código, un dataset simulado, pruebas automatizadas y una utilidad para exportar las llamadas y los resultados de herramientas como JSON.

> **Evidencia obtenida el 8 de diciembre de 2026:** el agente completó una consulta con **dos llamadas consecutivas a herramientas** (`buscar_cliente` y `buscar_pedidos`), retomó el contexto de Ana García en otro proceso con el mismo `thread_id`, solicitó una aclaración ante un error controlado, generó las trazas `examples/traza_real.json` y `examples/traza_error_real.json` en el equipo de ejecución y aprobó **9 tests en 0,30 s**. Para publicar el repositorio, conservá los dos JSON auténticos generados en tu computadora; sus contenidos no forman parte de este archivo README.

## 1. Criterios de aceptación

| Criterio | Implementación / evidencia |
|---|---|
| Autonomía | `ChatOpenAI(...).bind_tools(TOOLS)` decide las herramientas; no hay rutas `if/else` por tipo de pregunta. |
| Ciclo de retorno | `StateGraph` con `agent → tools → agent`, `ToolNode` y `tools_condition`. |
| Herramientas propias | `buscar_cliente`, `buscar_pedidos` y `buscar_pedido_por_id`, definidas con `@tool`. |
| Memoria | `AsyncSqliteSaver` y `thread_id`; contexto recuperado entre dos ejecuciones independientes. |
| Asincronía y tipado | `asyncio`, `ainvoke()`, `async def` y type hints en Python 3.12. |
| Seguridad del ciclo | `RECURSION_LIMIT=10` y `MAX_MESSAGES=24`. |
| Evidencia multi-paso | Dos invocaciones en la primera pregunta, confirmadas por salida de terminal. |
| Traza observable | `demo.py` exporta un JSON con mensajes, llamadas y resultados de herramientas. |
| Pruebas locales | **9 passed in 0.30s**. |
| Manejo de errores | **Verificado en ejecución real:** `buscar_pedidos(cliente_id=999)` devolvió `ok=false`; el agente solicitó el nombre o apellido correcto. |

### Por qué `AsyncSqliteSaver`

La consigna menciona `SqliteSaver`, pero también exige ejecución asíncrona. Este proyecto utiliza **`AsyncSqliteSaver`**, la variante SQLite del mismo paquete preparada para `graph.ainvoke()`; `SqliteSaver` es síncrona. Ambas implementaciones cumplen la finalidad de almacenar checkpoints en SQLite. El almacenamiento local no implica escalabilidad distribuida.

## 2. Arquitectura

**Ciclo de decisión y ejecución**

```text
Pregunta + thread_id
         │
         ▼
     AgentState
    (MessagesState)
         │
         ▼
      Nodo LLM ◄──────────────┐
   bind_tools(TOOLS)          │
         │                    │
         ▼                    │
   tools_condition            │
         │                    │
    ┌────┴────┐               │
    │         │               │
  Llama     Termina           │
 herramienta   │              │
    │          ▼              │
    ▼     Respuesta final     │
  ToolNode                    │
    │                         │
    └─────────────────────────┘

SQLite: checkpoints por thread_id
```

Las aristas condicionales deciden si ejecutar herramientas o finalizar. El **LLM** elige cuáles usar y sus argumentos; ninguna condición del código detecta palabras del usuario para forzar una herramienta.

**Memoria:** cuando se utiliza el mismo `thread_id`, el checkpointer carga el estado anterior desde `state/checkpoints.sqlite` y permite continuar el diálogo. Los hilos distintos mantienen estados separados.

## 3. Estructura del proyecto

| Ruta | Función |
|---|---|
| `agent.py` | `AgentState`, instrucciones, `StateGraph`, `ToolNode` y `tools_condition`. |
| `tools.py` | Herramientas de consulta y manejo estructurado de errores. |
| `data/clientes.json` | Clientes ficticios. |
| `data/pedidos.json` | Pedidos ficticios. |
| `settings.py` | Variables de entorno y límites de ejecución. |
| `main.py` | Ejecuta consultas con `thread_id` y permite guardar trazas. |
| `demo.py` | Demostración de dos turnos y exportación de traza JSON. |
| `trace_utils.py` | Serializa mensajes, llamadas y resultados observables. |
| `tests/` | Nueve pruebas locales sin llamadas al proveedor. |
| `examples/traza_ilustrativa.json` | Ejemplo de formato; **no es una ejecución real**. |
| `examples/traza_real.json` | Traza real de la demostración multi-paso, generada localmente; incluirla en Git. |
| `examples/traza_error_real.json` | Traza real de la consulta con cliente inexistente, generada localmente; incluirla en Git. |
| `docs/capturas/` | Evidencias de ejecución para este README. |

## 4. Instalación y configuración (Windows / PowerShell)

En la raíz del proyecto:

```powershell
py -3.12 -m venv .venv
```
<img width="886" height="76" alt="image" src="https://github.com/user-attachments/assets/258328a0-08ae-458a-9704-bdfc44eda093" />


```powershell
.\.venv\Scripts\Activate.ps1
```
<img width="886" height="73" alt="image" src="https://github.com/user-attachments/assets/672bb207-cf99-4da3-bc24-44fde49fdf4a" />


```powershell
python -m pip install -r requirements.txt
```
<img width="886" height="268" alt="image" src="https://github.com/user-attachments/assets/6eb9f0ff-0d60-4014-b9ec-1893b4821334" />


```powershell
python --version
```
<img width="886" height="75" alt="image" src="https://github.com/user-attachments/assets/c7e89374-4c61-4990-ace0-087c022376f3" />

Crear el archivo local de configuración:

```powershell
Copy-Item .env.example .env
```
<img width="886" height="82" alt="image" src="https://github.com/user-attachments/assets/416e4375-dd01-41aa-bb71-669b9cd12f61" />

Editar `.env`:

```dotenv
OPENAI_API_KEY=TU_API_KEY_REAL
OPENAI_MODEL=gpt-4o-mini
SQLITE_PATH=state/checkpoints.sqlite
RECURSION_LIMIT=10
MAX_MESSAGES=24
```

El archivo `.env`, el entorno `.venv/` y el estado SQLite se excluyen de Git. La API de OpenAI se factura de forma independiente de ChatGPT.

## 5. Prueba real: selección autónoma y múltiples herramientas

```powershell
python main.py --thread-id prueba-ana --question "¿Cuántos pedidos hizo Ana García y cuál fue el importe total? No supongas su ID."
```

**Resultado observado:** el agente realizó dos llamadas de herramienta en la misma consulta:

1. `buscar_cliente(nombre="Ana García")` → identificó `cliente_id=102`.
2. `buscar_pedidos(cliente_id=102)` → recuperó **3 pedidos** por un total de **ARS 14.500**.

Respuesta final: Ana García realizó tres pedidos por un total de ARS 14.500.

<img width="886" height="172" alt="image" src="https://github.com/user-attachments/assets/005d2635-31d7-445c-88f7-620422f9a6a7" />


Esto evidencia el requisito de **razonamiento multi-paso**. El agente debió obtener el identificador antes de consultar los pedidos.

## 6. Prueba real: memoria persistente entre procesos

Después de completar la consulta anterior, ejecutar un comando distinto, conservando el mismo hilo:

```powershell
python main.py --thread-id prueba-ana --question "¿Y cuál fue su último pedido y en qué estado está?"
```
<img width="886" height="103" alt="image" src="https://github.com/user-attachments/assets/98617a9f-b735-4c9c-b489-ed2bcc9b5b53" />


**Resultado observado:** el agente retomó el contexto de Ana García y respondió que su último pedido era `PED-102-003`, del **29 de noviembre de 2026**, en estado **«en preparación»**. No fue necesario repetir el nombre.

Para ensayar aislamiento, repetí una pregunta de seguimiento con un `thread_id` nuevo y comprobá que no reutilice el contexto del hilo anterior.

## 7. Generación de la traza de ejecución

```powershell
python demo.py --thread-id demo-e5-final --output examples/traza_real.json
```

La ejecución mostró dos turnos con el mismo hilo y creó el archivo `examples/traza_real.json`. En el primero se llamaron `buscar_cliente` y `buscar_pedidos`; en el segundo se consultó `buscar_pedido_por_id`.

![Traza generada mediante demo.py](docs/capturas/05_traza_real.png)

**Para entregar:** verificá que `examples/traza_real.json` y `examples/traza_error_real.json` existan en tu carpeta local, revisalos y agregalos al commit. El primero debe incluir al menos dos llamadas a herramientas; el segundo, el error controlado y la aclaración. Ambos se generaron en tu computadora y no se reconstruyen a partir de capturas.

La traza registra **eventos observables** (mensajes, llamadas, argumentos y resultados); no contiene supuestos pensamientos internos del modelo.

## 8. Manejo de errores y solicitud de aclaraciones (ejecución real)

Las herramientas devuelven un resultado estructurado con `ok: false` cuando una consulta no puede completarse. El agente puede interpretar ese error y, si carece de información para continuar, solicitar los datos faltantes en lugar de inventarlos.

**Comando ejecutado:**

```powershell
python main.py --thread-id error-cliente-999 --question "Buscá los pedidos del cliente 999. Si no existe, explicá el problema y pedime el dato correcto." --trace examples/traza_error_real.json
```

**Secuencia observada el 8 de diciembre de 2026:**

1. El agente seleccionó autónomamente `buscar_pedidos(cliente_id=999)`.
2. La herramienta devolvió `{"ok": false, "error": "No existe cliente_id=999. Consultá buscar_cliente."}`.
3. Como no tenía el nombre correcto para realizar otra búsqueda, el agente pidió una aclaración: **«El cliente con ID 999 no existe. Por favor, proporcioname el nombre o apellido del cliente para poder buscarlo correctamente.»**
4. La ejecución guardó la traza observable en `examples/traza_error_real.json`.

![Manejo de error y solicitud de aclaración](docs/capturas/07_manejo_errores.png)

**Interpretación:** se verificó el manejo de un error devuelto por una herramienta y la solicitud de aclaración, una de las alternativas aceptadas por la consigna para el ciclo de retorno. Esta prueba **no demuestra un segundo intento automático**, porque el agente no disponía de datos suficientes para realizarlo.

El límite `RECURSION_LIMIT=10` reduce el riesgo de ciclos interminables; no garantiza recuperación de cualquier fallo de red o API.

## 9. Pruebas automatizadas

```powershell
python -m pytest -v
```

**Resultado real: `9 passed in 0.30s`**. Las pruebas cubren las herramientas, errores de datos, normalización de nombres y serialización de trazas. Los tests no invocan el LLM ni demuestran por sí solos el ciclo del grafo; esa evidencia está en las ejecuciones anteriores.

![Nueve pruebas aprobadas](docs/capturas/06_tests.png)

Se configuró `asyncio_default_fixture_loop_scope = "function"` en `pyproject.toml` para evitar una advertencia de `pytest-asyncio`. Esta pequeña modificación requiere una nueva ejecución de pytest para confirmar que la advertencia desapareció; el resultado de **9 aprobadas** corresponde a la ejecución anterior.

## 10. Seguridad y limitaciones

- **No** subir `.env`, claves de API, `.venv/`, `state/` ni archivos SQLite.
- Todos los clientes y pedidos son **datos simulados**.
- `thread_id` selecciona historial, pero **no es un sistema de autenticación**.
- `MAX_MESSAGES=24` limita el tamaño del historial admitido; **no** resume mensajes automáticamente.
- `RECURSION_LIMIT=10` limita pasos del grafo, no necesariamente diez llamadas al modelo.
- Se verificó la solicitud de aclaración ante un cliente inexistente; no se garantizan reintentos exitosos ante todos los errores.
- SQLite está diseñado aquí para persistencia de desarrollo local, no para escalar horizontalmente.
- Revisar el JSON de traza antes de publicarlo: podría contener información ingresada por el usuario.

## 11. Referencias técnicas

- [LangGraph — descripción general](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph — persistencia](https://docs.langchain.com/oss/python/langgraph/persistence)
- [SQLite Checkpoint — referencia](https://reference.langchain.com/python/langgraph.checkpoint.sqlite)
- [AsyncSqliteSaver — referencia](https://reference.langchain.com/python/langgraph.checkpoint.sqlite/aio/AsyncSqliteSaver)

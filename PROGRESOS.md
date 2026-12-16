# Registro de progresos — Amazon Basin Monitor

Cada mejora funcional del monitor se registra aquí como un "Progreso" numerado,
con su commit marcado `Progreso N:` y una etiqueta git `progreso-N`.

## Tareas pendientes

- [ ] **Integrar el Monitoreo climático de forma nativa en el visor** (hoy es
  un tablero de Power BI embebido por iframe, ver Progreso 2): reconstruir sus
  indicadores con los datos/capas del propio visor (mismos filtros de país,
  idioma ES/PT/EN y límite de la cuenca), y retirar la dependencia de Power BI.
- [ ] Población expuesta estimada (WorldPop / zonas de afectación por amenaza)
  y control de solapamiento entre eventos del mismo territorio (seguimiento
  del Progreso 1).

## Progreso 1 — 2026-10-13 · KPI de población afectada reportada

**Qué hace**
- Nuevo panel "Población afectada reportada" en el Monitor con KPIs que suman,
  para los eventos visibles: personas afectadas, familias afectadas, fallecidos,
  heridos, desplazados, evacuados y cobertura ("eventos con cifras: n / N").
- Los KPIs se recalculan en vivo con todos los filtros: país, tipo de evento,
  prioridad (banner de alertas rojas), rango de fechas y el nuevo selector de
  **evento** puntual. El selector se ajusta a los demás filtros (si el evento
  elegido deja de cumplirlos, vuelve a "Todos").
- Tabla "Detalle por evento" con la cifra, fecha de la cifra y fuente enlazada.
- Las cifras aparecen también en la tarjeta de la lista, en el popup del mapa
  y en el CSV exportado.

**Fuente de datos**
- Nueva carpeta `Impacts/<EVENT_ID>.json` (opcional, una por evento). No
  modifica el esquema de 50 columnas de `Events/`.
- Campos: `EVENT_ID, AS_OF_DATE, DEATHS, INJURIES, AFFECTED_PERSONS,
  AFFECTED_FAMILIES, DISPLACED_PERSONS, EVACUATED_PERSONS, SCOPE
  (PARTIAL|CONSOLIDATED), SOURCE, SOURCE_URL, NOTES`.
- Números: entero ≥ 0, o `null` = no reportado (0 = reportado como cero).
- `scripts/rebuild_aggregates.py` valida estos archivos y añade el objeto
  `impact` a cada evento en `events.json`. El workflow se dispara también con
  cambios en `Impacts/**`.

**Reglas de cálculo**
- Solo cifras reportadas por fuentes; nunca proyecciones ni estimaciones.
- Una cifra por evento = la última reportada (se reemplaza, no se suman
  actualizaciones sucesivas).
- Familias y personas se suman por separado (sin conversión).
- `*` en un KPI = incluye cifras parciales (`SCOPE = PARTIAL`).
- Limitación conocida: eventos distintos en el mismo territorio pueden
  solaparse (se resolverá en un progreso posterior).

**Carga inicial**: AMZ-20260902-001 (7.323 personas, parcial — Eirunepé) y
AMZ-20261006-001 (7.442 familias + 517 personas — Porto Velho).

### Corrección 1.1 — 2026-10-13
- El workflow "Reconstruir agregados" también se disparaba al empujar la
  etiqueta `progreso-1` y fallaba ("You are not currently on a branch").
  Ahora solo corre en pushes a `main`, usa un grupo de concurrencia y hace
  `git pull --rebase` antes del push. La reconstrucción del Progreso 1 sí se
  completó en la corrida de la rama (commit 221b797).

## Progreso 2 — 2026-10-13 · Pestaña "Monitoreo climático" (provisional)

- Nueva pestaña **Monitoreo climático** (PT: Monitoramento climático, EN:
  Climate monitoring) junto a Monitor y Pronóstico, con el tablero de Power BI
  publicado en la web embebido en un iframe y un enlace para abrirlo en
  pantalla completa.
- El tablero solo se carga al abrir la pestaña (no ralentiza el Monitor).
  Enlace directo: `index.html#clima`.
- Pestañas más compactas en pantallas angostas para que quepan las tres.
- **Provisional**: queda como tarea pendiente su integración nativa en el visor
  (ver "Tareas pendientes").

### Documentación — 2026-10-13
- Panel de metodología del visor (botón "i", ES/PT/EN): nuevas secciones
  "Población afectada reportada (Progreso 1)", "Monitoreo climático
  (Progreso 2)" e "Historial de versiones".
- Bitácora agregada a las guías técnica y no técnica (carpeta local
  `Amazon_Monitor/Claude outputs/`).
- Regla: cada nuevo Progreso se registra en este archivo, en el panel "i" del
  visor y en ambas guías.

## Progreso 3 — 2026-10-14 · Capa ENSO/SST: de Google Earth Engine a NASA GIBS

**Qué cambia**
- La capa "Anomalía SST (ENSO)" del Monitor ya no se calcula a diario con
  Google Earth Engine: ahora dibuja directamente la tesela pública y oficial
  de **NASA GIBS** (producto `GHRSST_L4_MUR_Sea_Surface_Temperature_Anomalies`,
  la misma imagen que muestra NASA Worldview), vía una URL REST fija en
  `GoogleMapsCompatible_Level7` (EPSG:3857). Usando `default` en el slot de
  tiempo, la tesela resuelve siempre a la última fecha disponible — sin
  necesidad de ningún cálculo ni publicación propia a diario.
- La capa queda **activada por defecto** (antes estaba apagada por defecto) y
  tiene su propia leyenda de colores (esquina inferior derecha del mapa, con
  la escala oficial SVG de NASA GIBS), visible solo mientras la capa esté
  encendida.
- Verificado en vivo antes de implementar: la URL responde con PNG real
  (256×256), confirmado también el rezago típico de 1-2 días entre la fecha
  de hoy y la última imagen disponible — suficiente para un indicador de
  evolución lenta como ENSO.

**Qué se retira (archivado, no borrado)**
- `scripts/setup_enso_sst_climatology.py` y la función `update_sst_layer()`
  de `scripts/fetch_and_publish.py` (cálculo de la anomalía contra una
  climatología 1991-2020 vía Earth Engine) se movieron, sin cambios, a
  `legacy/enso_gee_pipeline/` (ver su `README.md`), a pedido explícito de
  Jerson, como registro de lo hecho — no porque sigan en uso.
- El workflow `publish.yml` ya no instala `earthengine-api` ni usa los
  secrets `GEE_SERVICE_ACCOUNT_EMAIL`/`GEE_SERVICE_ACCOUNT_KEY` (se dejaron
  configurados en el repositorio, sin usarse). Solo sigue actualizando
  `firms_hotspots.json`.
- `sst_layer.json` (la última salida del pipeline anterior) se archivó como
  `legacy/enso_gee_pipeline/sst_layer_last_generated.json`; ya no se lee
  desde `index.html`.

**Documentación actualizada**: panel de metodología del visor (ES/PT/EN) —
nueva sección "Anomalía SST / ENSO (Progreso 3)" e historial de versiones.


## Progreso 4 — 2026-10-21 · Informe Situacional Regional trimestral (botón + pipeline de datos)

**Qué cambia**
- Nuevo botón **"Informe trimestral"** en la barra de herramientas del visor
  (junto a "Exportar CSV"), que enlaza a una ruta fija
  `Reports/Informe_trimestral_vigente.pdf` — nunca cambia de nombre, así que
  no hay que tocar el visor cada trimestre. Si existe `Reports/latest.json`,
  el botón muestra junto al texto el trimestre del informe vigente (p. ej.
  "Informe trimestral (último: 2026-Q3)"); si no existe todavía (antes de la
  primera publicación aprobada), el botón se ve igual pero no tiene PDF que
  descargar — comportamiento esperado, no es un error.
- Nuevo script **100% determinista** `scripts/build_quarterly_report_data.py`:
  lee `Events/` e `Impacts/` y genera `Reports/<AAAA-QN>/data.json` con los
  conteos de prioridad, la tabla de eventos del periodo, las cifras de
  impacto reportadas y una clasificación preliminar de nivel de fuente (1-4)
  por palabra clave (deja sin clasificar — nunca adivina — lo que no
  reconoce). Alcance: los 6 países del proyecto (Bolivia, Brasil, Colombia,
  Ecuador, Perú, Venezuela), informe regional único, no por país.
- El resumen ejecutivo, la relevancia AA por sector y las recomendaciones
  sectoriales (secciones 1, 5 y 6 de la plantilla de informe) NO se generan
  con este script — no son datos existentes, son contenido analítico. Se
  redactarán en un Project de Cowork separado, dedicado a esto, con
  **revisión y aprobación humana obligatoria antes de publicarse** (ver
  `claude/propuesta-proyecto-narrativa-informe-trimestral.md` en el Project
  de Claude). Pendiente: crear ese Project y la tarea programada trimestral.

**Documentación actualizada**: panel de metodología del visor (ES/PT/EN) —
nueva sección "Informe situacional regional (Progreso 4)" e historial de
versiones.

## Progreso 5 — 2026-10-22 · Menú de descargas + corrección del selector de idioma

**Qué cambia**
- Los botones separados **"Exportar CSV"** e **"Informe trimestral"** se
  unificaron en un único menú desplegable **"Descargar"** (icono de
  descarga), con tres opciones: "Datos de eventos (CSV)" (el CSV de eventos
  filtrados, ya existente, solo renombrado para describir mejor su
  contenido), "Informe trimestral" (igual que antes) y nuevo
  **"Informe mensual por país"**, que despliega un submenú para elegir uno
  de los 6 países del proyecto.
- Los enlaces de informe mensual apuntan a una ruta fija por país
  (`Reports/Informe_mensual_<pais>_vigente.pdf`, p. ej.
  `Reports/Informe_mensual_bolivia_vigente.pdf`), siguiendo la misma
  convención de nombre fijo ("vigente") usada para el informe trimestral
  (Progreso 4). Esa ruta **todavía no existe** — los enlaces descargan error
  404 hasta que exista un pipeline que genere y publique el informe mensual
  por país; comportamiento esperado, igual que pasó con el informe
  trimestral antes de su primera publicación. Pendiente: definir y construir
  ese pipeline (plantilla ya generada en sesiones previas, ver bitácora del
  Project de Claude).
- **Corrección de bug visual**: en anchos intermedios (banner angosto, pero
  por encima del punto de quiebre móvil de 760px), el selector de idioma
  (`<select>`) quedaba posicionado en absoluto de forma independiente del
  bloque de título/subtítulo, y en ciertos anchos se superponía
  visualmente al subtítulo del banner. Se reemplazó el `<select>` por un
  **botón/ícono de idioma** (globo + código de 2 letras: ES/PT/EN) con su
  propio menú desplegable, y el título/subtítulo dejó de posicionarse en
  absoluto — ahora título y botón de idioma fluyen en una columna dentro
  del layout flex del banner, lo que elimina la superposición en cualquier
  ancho de pantalla (verificado en ~1100px, ~1400px y 375px/móvil).

**Documentación actualizada**: panel de metodología del visor (ES/PT/EN) —
nueva sección "Menú de descargas e informe mensual por país (Progreso 5)" e
historial de versiones.

## Publicación — 2026-10-26 · Primer Informe Situacional Regional (2026-Q3)

**Qué cambia**
- Primera publicación real a través del pipeline del Progreso 4: se subió
  `Reports/Informe_trimestral_vigente.pdf` (Informe Situacional Regional
  2026-Q3, 1 agosto – 30 septiembre de 2026, 8 páginas, con revisión humana
  antes de publicarse) y se creó `Reports/latest.json`
  (`{"label": "2026-Q3", "period": {...}, "publishedAt": "2026-10-26"}`),
  que el visor lee para mostrar el trimestre vigente junto al botón
  "Informe trimestral" (p. ej. "Informe trimestral (último: 2026-Q3)").
- Se subió también `Reports/2026-Q3/data.json`, el insumo de datos
  determinista generado por `scripts/build_quarterly_report_data.py` para
  ese trimestre (24 eventos, 2 rojos / 11 naranja / 11 verde en los 6
  países del proyecto).
- Se corrigió `scripts/build_quarterly_report_data.py` (necesario para
  generar este informe correctamente): reconoce variantes de nombre de país
  en inglés (`Brazil`/`Peru`, como vienen en `Events/`) además de las
  variantes en español ya soportadas, y excluye explícitamente los eventos
  con `AMAZON_BASIN_STATUS: OUTSIDE` del alcance regional del informe.

**Documentación actualizada**: panel de metodología del visor (ES/PT/EN) —
se actualizó la sección "Informe situacional regional (Progreso 4)" para
reflejar que ya hay un informe publicado (antes decía que el botón no
tendría informe disponible hasta la primera publicación aprobada) — y este
archivo.


## Progreso 6 — 2026-10-27 · Alertas IDEAM (hidrología, deslizamientos, incendios)

**Qué cambia**
- Nueva pestaña **"Alertas IDEAM"** en el visor, con su propio mapa
  (independiente del mapa del Monitor), que muestra 3 capas publicas y
  gratuitas de IDEAM (`bart.ideam.gov.co`), filtradas a la porcion
  colombiana de la cuenca (Amazonas, Caqueta, Putumayo):
  1. **Hidrología** — subzonas hidrográficas con alerta vigente hoy
     (amarilla/naranja/roja), filtradas al área hidrográfica oficial
     "Amazonas" de IDEAM. El archivo de origen solo lista subzonas con
     alerta activa, así que en muchos días esta capa estará vacía — eso
     es el comportamiento esperado, no un error.
  2. **Deslizamientos** — índice diario de amenaza por lluvia acumulada
     (alta/moderada/baja), por municipio.
  3. **Incendios** — índice diario de amenaza de incendio de la
     cobertura vegetal (alta/moderada/baja), por municipio.
- Estas 3 capas son **índices de amenaza/alerta**, no eventos confirmados:
  nunca escriben en `Events/` ni en `Impacts/`, nunca crean ni actualizan
  un `Event_ID`, y se reescriben completas cada corrida (sin acumular
  historial). Viven deliberadamente separadas de la base de eventos.
- Nuevo script determinista `scripts/fetch_ideam_alerts.py` (sin IA, sin
  costo de tokens) y workflow `.github/workflows/fetch-ideam.yml` (cron
  diario, 06:00 hora Bogotá) que descargan las 3 capas, cruzan
  deslizamientos/incendios por código DANE contra
  `IDEAM_Alerts/municipios_cuenca_amazonica.geojson` (límites oficiales de
  los 40 municipios de Amazonas/Caquetá/Putumayo — IGAC / Ministerio de
  Ambiente, generado una sola vez, no se vuelve a descargar a diario), y
  escriben `IDEAM_Alerts/{hidrologia,deslizamientos,incendios,meta}.json`.
- La leyenda de la nueva pestaña usa la escala propia de IDEAM
  (amarilla/naranja/roja para hidrología; alta/moderada/baja para
  deslizamientos e incendios), deliberadamente distinta de los colores
  🔴🟠🟢 de `ALERT_PRIORITY` del monitor, para no confundir ambas escalas.

**Correcciones (27-10-2026, mismo día)**
- **Visibilidad por país**: la pestaña "Alertas IDEAM" solo cubre Colombia,
  así que ahora solo aparece (botón y contenido) cuando el filtro de país
  del Monitor está en **Colombia** — no se muestra con "Todos" ni con
  ningún otro país. Si la pestaña estaba abierta y el filtro cambia, se
  regresa automáticamente a Monitor.
- **Bug de idioma corregido**: la etiqueta "Actualizado:"/"Updated:" no se
  traducía al cambiar de idioma después de cargar la pestaña (se quedaba
  en el idioma con el que se inicializó el mapa). Ya se recompone en cada
  cambio de idioma, igual que el resto del texto de la pestaña.
- **Verificación de datos contra el servidor de IDEAM**: se confirmaron
  en vivo las 3 fuentes usadas por `fetch_ideam_alerts.py` contra todo el
  contenedor `bart.ideam.gov.co/ospa/` (no solo `Alertas/modelos/`):
  - `deslizamientos/ultimo/amenaza_idd.csv` (la que usa el script) y
    `deslizamientos/ultimo/2026_amenaza_idd_vidhag.csv` contienen **los
    mismos 471 registros**, solo con nombres de columna distintos
    (`DEPARTAMENTO`/`MUNICIPIO` vs `DEPTO`/`GEOGRAPHIC`) y una columna
    numérica adicional (`nivel_numero`) en la versión "vidhag" — ambas
    son válidas, no hay discrepancia de datos.
  - `incendios/ultimo/amenaza_icv.csv` (la que usa el script) se actualiza
    a diario (confirmado hoy, 27-10-2026); en cambio
    `incendios/ultimo/2026_amenaza_icv_vidhag.csv` **no se actualiza desde
    el 16-06-2026** (archivo abandonado/obsoleto, esquema distinto con
    columna `PROBABILIDAD` 1-5 en vez de `TEXTO_AMENAZA`) — confirma que
    el script ya usa la fuente correcta y vigente, no la obsoleta.
  - `hidrologia/` (shapefile `Alertas_vigentes.*`) coincide exactamente
    con lo que usa el script, actualizado hoy.
  - No se encontró ninguna nota metodológica oficial dentro de
    `bart.ideam.gov.co/ospa/` (se revisó todo el contenedor, incluyendo
    `DatosAbiertos/` y `varios/`, que tienen series históricas completas
    por subzona/municipio — útiles para un futuro análisis de tendencias,
    pero no para el mapa de "alerta vigente" actual). La semántica de los
    niveles (Roja = "para tomar acción", Naranja = "para prepararse",
    Amarilla = informativa) y la paleta oficial de colores
    (Alta/Roja=#FF0000, Moderada/Naranja=#FFAA00, Baja/Amarilla=#FFFF00,
    según el renderizador del propio visualizador de IDEAM) se confirmaron
    por fuera del servidor de datos. Los colores usados en nuestra pestaña
    (`#d62828`/`#f08c00`/`#f1c40f`) son una versión más suave de esa misma
    escala roja/naranja/amarilla — coherentes con el estándar de IDEAM.

**Correcciones (27-10-2026, misma tarde — segunda ronda, feedback de UX)**
- **Popups sin identificar la capa**: al hacer clic en un municipio/subzona
  resaltado, el popup no decía si era hidrología, deslizamientos o
  incendios (deslizamientos e incendios comparten la misma función de
  popup). Se agregó una etiqueta de capa en la parte superior de cada
  popup ("Hidrología" / "Deslizamientos" / "Incendios").
- **Nomenclatura distinta para el mismo color**: hidrología usa su propia
  escala (Alerta Roja/Naranja/Amarilla) y deslizamientos/incendios usan la
  suya (Amenaza Alta/Moderada/Baja) — ambas con los mismos 3 colores, pero
  nombres distintos, lo que generaba confusión. Se armonizó así: cada
  popup y la leyenda ahora muestran primero un nivel común (Alto/Medio/
  Bajo, mismo color en las 3 capas) y, debajo, el término nativo de IDEAM
  entre paréntesis (p. ej. "Alto (IDEAM: Roja)" en hidrología y "Alto
  (IDEAM: Alta)" en deslizamientos/incendios). La leyenda del mapa se
  unificó en una sola lista de 3 niveles, con ambas nomenclaturas visibles
  lado a lado bajo cada color, en vez de dos listas separadas sin
  relación explícita entre sí.
- **Nota de fuente simplificada**: se quitó la mención a "sin
  autenticación" (dato técnico irrelevante para el usuario) del pie de la
  pestaña IDEAM en los 3 idiomas; ahora dice simplemente "datos públicos".

**Documentación actualizada**: panel de metodología del visor (ES/PT/EN) —
nueva sección "Alertas IDEAM (Progreso 6)" e historial de versiones — y
este archivo.

## Actualización — 2026-10-28 · Informe Situacional Regional 2026-Q3

**Qué cambia**
- Se reemplazó `Reports/Informe_trimestral_vigente.pdf` por la versión
  revisada del informe 2026-Q3 (mismo periodo y mismos datos: 24 eventos,
  2 rojos / 11 naranja / 11 verde):
  - el mapa coroplético por admin 1 muestra los nombres de los
    departamentos/estados con eventos (en lugar del número de eventos) y
    tiene título propio; el color sigue indicando el número de eventos;
  - las fuentes dejan de ir como notas al pie y se citan al final del
    documento, en la sección "7. Fuentes" (30 fuentes numeradas, con
    referencias en superíndice enlazadas desde el texto).
- `Reports/latest.json`: `publishedAt` pasa a `2026-10-28`.

**Documentación actualizada**: panel de metodología del visor (ES/PT/EN) —
la sección "Informe situacional regional (Progreso 4)" indica la fecha de
última actualización — y este archivo.

## 2026-10-29 — Se quitan referencias a "Progreso N" de la UI; se corrige "Última actualización" congelada

**Feedback del usuario**: (1) pidió quitar cualquier referencia a la
numeración interna "Progreso N" de los textos visibles del visor (footnote
bajo el panel de población afectada, encabezados e historial de versiones
del botón "Acerca de"); (2) reportó que, aunque el día anterior se había
hecho una actualización, el panel seguía mostrando una fecha congelada en
"Última actualización" (20 de octubre).

**Causa raíz de la fecha congelada**: `meta.json` solo lo regenera
`rebuild-aggregates.yml`, disparado por `push` sobre `Events/**`/`Impacts/**`
— no corre a diario. Entre el 20-10-2026 y el 28-10-2026 no se tocó ningún
evento, así que `meta.json.lastUpdated` quedó fijo en `2026-10-20 18:02 UTC`
durante más de una semana, aunque `firms_hotspots.json` (vía `publish.yml`,
cron diario) y `IDEAM_Alerts/meta.json` (vía `fetch-ideam.yml`, cron diario)
sí se refrescaron cada día mientras tanto. El panel solo leía `meta.json`,
así que mostraba una fecha que no reflejaba la frescura real del sitio.

**Correcciones aplicadas**:
- Se quitó "Progreso N" del footnote `progressTag` y de los 6 encabezados
  y el historial de versiones del panel "i" (ES/PT/EN) — queda solo la
  descripción y la fecha. Los comentarios de código internos
  (`<!-- Progreso N: ... -->`, `// Progreso N: ...`) no se tocaron: no son
  visibles para el usuario y siguen la convención de seguimiento interna ya
  documentada en este mismo archivo.
- "Última actualización" ahora se calcula como la más reciente entre 3
  fuentes: `meta.json.lastUpdated` (eventos), la cabecera HTTP
  `Last-Modified` de `firms_hotspots.json` (leída del lado del cliente, sin
  tocar el pipeline de Python) y `IDEAM_Alerts/meta.json.last_run_utc`
  (`computeLastUpdated()` en `index.html`). No requirió cambios en ningún
  script de Python ni en los workflows — es puramente una ampliación de la
  carga de datos del lado del cliente (`Promise.all` en `index.html`).
- Verificado en vivo contra `https://3is-global.github.io/echo_dp_amazon_monitor/`
  (confirmada como la URL pública de referencia del proyecto): "Última
  actualización: 2026-10-29 21:10 UTC" (coincide con la hora de la última
  corrida de FIRMS); footnote sin "Progreso 1"; panel "i" sin ningún
  "(Progreso N)" en encabezados ni en el historial de versiones.

**Documentación actualizada**: panel de metodología del visor (ES/PT/EN) —
footnote y panel "i" sin "Progreso N" — y este archivo.

## 2026-11-01 — publish.yml y fetch-ideam.yml ahora corren también con cada push a main

**Contexto**: el fix del 29-10-2026 (ver sección anterior) solo corrigió lo
que el visor *muestra* como "Última actualización" — combinando del lado
del cliente la fecha más reciente entre las 3 fuentes de datos. Pero los
datos subyacentes de FIRMS e IDEAM seguían dependiendo exclusivamente de
sus cron diarios (`publish.yml` a las 15:00 UTC, `fetch-ideam.yml` a las
11:00 UTC): un push desde Cowork/Claude no los refrescaba, así que podían
seguir desactualizados hasta 24h frente al momento real del push.

**Corrección**: `publish.yml` y `fetch-ideam.yml` ahora también escuchan
`on: push: branches: [main]`, además de su `schedule` de siempre. Como los
tres workflows que hacen commit/push a `main` (los dos anteriores más
`rebuild-aggregates.yml`) podían terminar corriendo a la vez por el mismo
push, se les puso un único grupo de concurrencia compartido
(`amazon-monitor-main-writes`, antes cada uno tenía el suyo) para que
GitHub los encole en vez de dejarlos competir por el push a `main`.
`publish.yml` también gana el `git pull --rebase origin main` antes de su
push que ya tenían los otros dos (antes hacía un `git push` directo, que sí
podía fallar por "fetch first" si otro workflow empujaba un commit
primero).

**Verificado en vivo**: el push de este mismo cambio (commit `4cdcc5e` en
`origin`) disparó ambos workflows en segundos (confirmado vía la API de
GitHub Actions: `event: push`, `conclusion: success` para los dos), y cada
uno encontró datos nuevos y los publicó sin colisión — `79995c8`
("Actualizacion automatica de datos") y `51f597e` ("Actualizacion
automatica de alertas IDEAM"), ambos corridos y empujados en el mismo
minuto (17:53 UTC) sin fallo de push.

**Documentación actualizada**: `.github/workflows/publish.yml`,
`.github/workflows/fetch-ideam.yml`, `.github/workflows/rebuild-aggregates.yml`
(comentarios inline) y este archivo.

## 2026-11-01 (tarde) — Hallazgo: origin y 3iS-Global desincronizados en Events/Impacts

Al revisar la pregunta del usuario sobre el solapamiento de workflows, se
comparó `origin/main` contra `3is/main` directamente (`git diff --stat`,
conteo de eventos en `index.json`, `git log -- Events/` en cada remoto).
Resultado: `3is/main` le faltaban 3 commits de `Events/`/`Impacts/` que sí
estaban en `origin/main` (incl. la actualización del 28-10 de
AMZ-20260902-001). FIRMS e IDEAM sí estaban al día en ambos, porque corren
con cron propio en cada repo — pero los eventos, que son lo que de verdad
importa para el mapa, solo llegaban a `3iS-Global` cuando alguien los
replicaba a mano.

**Causa**: la tarea diaria programada (cuenta `jachicanoy@3is.org`) solo
hacía `git push` a `origin`; nunca tocaba el remoto `3is`.

**Decisión (Jerson, 01-11-2026)**: actualizar el prompt de la tarea diaria
para que haga push a los dos remotos cada corrida, igual que ya se hacía
manualmente en sesiones puntuales. El texto corregido del prompt (paso 6,
con el mismo patrón de rama temporal desde `FETCH_HEAD` + PAT que se usa en
este repositorio) queda documentado en el Project de Cowork
(`claude/contexto-migracion-github-2026-10.md`, sección 7). **Pendiente**:
esta cuenta personal no tiene acceso a esa tarea
programada — debe aplicarse desde la cuenta `jachicanoy@3is.org`.

## 2026-11-01 (noche) — Decisión: dos tareas diarias activas en paralelo

A raíz del hallazgo anterior (origin y 3iS-Global desincronizados), Jerson
creó la misma tarea diaria también en su otra cuenta personal
(08:43 Bogotá, trigger `trig_0136rVLAjj2UwZoUYX4RqDHL`), con el paso 6 ya
corregido para hacer push a los dos remotos. Al preguntársele si debía
desactivarse la tarea original de `jachicanoy@3is.org` (09:00 Bogotá, sigue
sin el fix, solo push a `origin`) para evitar duplicados, decidió **dejar
las dos activas por ahora**.

Riesgo aceptado conscientemente: gasto duplicado de búsquedas/tokens cada
día, y una probabilidad baja pero real de choque de `git` si ambas tareas
tocan el mismo `Events/<ID>.json` el mismo día. Importante: no hay
sincronización cruzada entre lo que una tarea escribe y lo que la otra ve
— cada una hace su propia búsqueda web y su propia deduplicación contra
`index.json` en el momento en que corre, cada una con su propio `git pull`
al inicio.

Pendiente: aplicar en `jachicanoy@3is.org` el mismo paso 6 corregido (texto
listo en el Project de Cowork, `claude/contexto-migracion-github-2026-10.md`
sección 7) — ninguna de las dos cuentas puede desactivar o editar la tarea
de la otra.

## 2026-11-06 — ALERT_PRIORITY a 4 niveles (WMO-1150/CAP), cierre de eventos vencidos por cronología, heartbeat real

A raíz de que el usuario notó que (a) "Última actualización" podía congelarse días sin que nadie lo notara, y (b) varias alertas activas llevaban semanas/meses sin re-verificarse (ej. un incendio `ONGOING` desde agosto, última confirmación 21 días atrás), y tras corregir una confusión sobre el marco de referencia (no es el Marco de Sendai — es el estándar técnico WMO-1150, que UNDRR promueve vía *Early Warnings for All*/CAP), se implementaron cuatro cambios:

**1. Heartbeat real de "Última actualización".** `rebuild-aggregates.yml` ahora corre también con `schedule` propio (20:17 UTC diario), no solo por push a `Events/**`/`Impacts/**`. `meta.json["lastUpdated"]` ya escribía la hora real de cada corrida; el bug era que el workflow simplemente no corría en días sin eventos nuevos.

**2. `ALERT_PRIORITY` migrado de 3 a 4 niveles** (WMO Guidelines on Multi-hazard Impact-based Forecast and Warning Services, WMO-No. 1150, 2015 — matriz Likelihood × Impact). RED="Take action", ORANGE="Be prepared", **YELLOW (nuevo)="Be aware"**, GREEN="No severe hazard expected". Regla aplicada a los 30 eventos existentes sin inventar datos nuevos (solo con EVENT_STATUS + si el registro ya tenía impacto real reportado en algún campo de impacto):

| EVENT_ID | Peligro | País | Status antes→después | Prioridad antes→después | Motivo |
|---|---|---|---|---|---|
| AMZ-20260801-001 | Wildfire | Bolivia | ONGOING | RED→RED | impacto real, sin cambio |
| AMZ-20260902-001 | Drought | Brasil | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260907-001 | Flood | Perú | OBSERVED | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260908-001 | Drought | Perú | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260909-001 | Wildfire | Brasil | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260910-001 | Earthquake | Perú | OBSERVED→**ENDED** | GREEN→GREEN | sismo puntual sin riesgo secundario, cerrado |
| AMZ-20260910-002 | Wildfire | Brasil | ONGOING | RED→RED | impacto real, sin cambio |
| AMZ-20260911-001 | Drought | Colombia | ONGOING | GREEN→**YELLOW** | activo, sin impacto real reportado |
| AMZ-20260911-002 | Extreme Rain | Ecuador | ONGOING | GREEN→**YELLOW** | activo, sin impacto real reportado |
| AMZ-20260911-003 | Drought | Brasil | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260911-004 | Landslide | Perú | FORECAST→**ENDED** | ORANGE→**GREEN** | ventana de pronóstico vencida, sin impacto confirmado |
| AMZ-20260912-001 | Drought | Venezuela | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260912-002 | Flood | Bolivia | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260914-001 | Landslide | Ecuador | OBSERVED | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260914-002 | Extreme Rain | Venezuela | OBSERVED | GREEN→**YELLOW** | activo, sin impacto real reportado |
| AMZ-20260914-003 | Deforestation | Brasil | OBSERVED | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260914-004 | Earthquake | Ecuador | OBSERVED→**ENDED** | GREEN→GREEN | sismo puntual sin riesgo secundario, cerrado |
| AMZ-20260916-001 | Earthquake | Perú | OBSERVED→**ENDED** | GREEN→GREEN | sismo puntual sin riesgo secundario, cerrado |
| AMZ-20260916-002 | Earthquake | Ecuador | OBSERVED→**ENDED** | GREEN→GREEN | sismo puntual sin riesgo secundario, cerrado |
| AMZ-20260916-003 | Extreme Rain | Colombia | FORECAST→**ENDED** | GREEN→GREEN | ventana de pronóstico vencida, sin impacto confirmado |
| AMZ-20260917-001 | Earthquake | Perú | OBSERVED→**ENDED** | GREEN→GREEN | sismo puntual sin riesgo secundario, cerrado |
| AMZ-20260923-001 | Extreme Rain | Ecuador | FORECAST→**ENDED** | GREEN→GREEN | ventana de pronóstico vencida, sin impacto confirmado |
| AMZ-20260923-002 | Drought | Brasil | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260925-001 | Wildfire | Brasil | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20260929-001 | Earthquake | Perú | OBSERVED→**ENDED** | GREEN→GREEN | sismo puntual sin riesgo secundario, cerrado |
| AMZ-20261001-001 | Wildfire | Brasil | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20261002-001 | Extreme Rain | Ecuador | ONGOING | GREEN→**YELLOW** | activo, sin impacto real reportado |
| AMZ-20261006-001 | Drought | Brasil | ONGOING | ORANGE→ORANGE | impacto real, sin cambio |
| AMZ-20261008-001 | Extreme Heat | Perú | FORECAST→**ENDED** | GREEN→GREEN | ventana de pronóstico vencida, sin impacto confirmado |
| AMZ-20261016-001 | Flood | Ecuador | OBSERVED | GREEN→**YELLOW** | activo, sin impacto real reportado |

Resumen: 10 eventos cerrados a `ENDED` (6 sismos OBSERVED sin riesgo secundario mencionado en su propio registro; 4 FORECAST cuya ventana de días específicos ya pasó hace 40-90+ días sin confirmación posterior), 6 eventos GREEN→YELLOW (activos, sin impacto real reportado), 14 sin cambio de prioridad (RED/ORANGE con impacto real ya confirmado). Los 10 cierres actualizaron LAST_UPDATED_DATE/UPDATE_COUNT (cambio real de estado); los 20 restantes NO se tocaron sin verificación real — quedan en una cola de re-verificación explícita (ver abajo), nunca se cerró nada por adivinar.

**3. Regla de re-verificación por tipo de peligro** (ver prompt completo en `claude/contexto-migracion-github-2026-10.md` sección 7 del Project): sismo → cierre casi inmediato sin necesidad de fuente nueva (salvo riesgo secundario mencionado); pronóstico → 3-7 días de vigencia; lluvia extrema/tormenta severa → 7 días (flag a 14); inundación/deslizamiento → 14 días (flag a 30); incendio forestal → 7-10 días, cruzando con FIRMS; sequía → 30 días; deforestación → 30-60 días (condición estructural, no evento que "termine"). Nunca se cierra sin evidencia — si no se encuentra nada tras buscar, el evento simplemente no se toca esa corrida.

Cola de re-verificación real pendiente tras esta migración (20 eventos activos, ninguno cerrado sin evidencia):

```
 59d  AMZ-20260907-001   Flood         Peru       OBSERVED  ORANGE
 51d  AMZ-20260911-001   Drought       Colombia   ONGOING   YELLOW
 51d  AMZ-20260912-001   Drought       Venezuela  ONGOING   ORANGE
 51d  AMZ-20260914-001   Landslide     Ecuador    OBSERVED  ORANGE
 51d  AMZ-20260914-002   Extreme Rain  Venezuela  OBSERVED  YELLOW
 51d  AMZ-20260914-003   Deforestation Brazil     OBSERVED  ORANGE
 50d  AMZ-20260909-001   Wildfire      Brazil     ONGOING   ORANGE
 49d  AMZ-20260911-002   Extreme Rain  Ecuador    ONGOING   YELLOW
 38d  AMZ-20260912-002   Flood         Bolivia    ONGOING   ORANGE
 35d  AMZ-20260923-002   Drought       Brazil     ONGOING   ORANGE
 34d  AMZ-20261002-001   Extreme Rain  Ecuador    ONGOING   YELLOW
 24d  AMZ-20260911-003   Drought       Brazil     ONGOING   ORANGE
 22d  AMZ-20260908-001   Drought       Peru       ONGOING   ORANGE
 21d  AMZ-20260801-001   Wildfire      Bolivia    ONGOING   RED
 21d  AMZ-20260925-001   Wildfire      Brazil     ONGOING   ORANGE
 21d  AMZ-20261016-001   Flood         Ecuador    OBSERVED  YELLOW
 17d  AMZ-20261006-001   Drought       Brazil     ONGOING   ORANGE
  9d  AMZ-20260910-002   Wildfire      Brazil     ONGOING   RED
  9d  AMZ-20261001-001   Wildfire      Brazil     ONGOING   ORANGE
  8d  AMZ-20260902-001   Drought       Brazil     ONGOING   ORANGE
```
(días desde LAST_UPDATED_DATE al 06-11-2026). La tarea diaria actualizada ya prioriza esta cola antes de buscar eventos nuevos.

**4. Ventana de visualización del visor — confirmado, sin cambio de lógica.** Se mantiene "GitHub = historial completo para siempre, visor = solo lo vigente", filtrando por `EVENT_STATUS` (no-`ENDED` sin límite de días; `ENDED` retenido 90 días, regla ya existente en `rebuild_aggregates.py`). Se descartó un corte fijo de antigüedad (7/30 días): no distingue un peligro que sigue genuinamente activo de uno que simplemente nadie ha vuelto a verificar — ese es justamente el problema que ataca el punto 3.

**Cambios de código:**
- `.github/workflows/rebuild-aggregates.yml`: + `schedule: cron "17 20 * * *"` (heartbeat diario).
- `index.html`: `PRIORITY_COLOR`, traducciones ES/PT/EN y leyenda de colores ahora incluyen YELLOW (antes el fallback los habría pintado como GREEN sin aviso).
- `scripts/build_quarterly_report_data.py`: conteo de prioridades del reporte trimestral incluye YELLOW (antes se perdía silenciosamente del total).
- `Events/*.json` (20 de 30 archivos), `index.json`, `events.json`, `meta.json`, ambos CSV trimestrales: reconstruidos con `scripts/rebuild_aggregates.py` tras la migración.

**Documentación actualizada:** este archivo y `claude/contexto-migracion-github-2026-10.md` (Project de Cowork) — secciones 2 (esquema de prioridad), 3 (tarea diaria), 4 (changelog del visor), 5 (decisiones), 6 (pendientes 0b/0c, cola de re-verificación), 7 (prompt completo actualizado) y 8 (commits).

**Pendiente:** aplicar en `jachicanoy@3is.org` el mismo esquema de 4 colores y la regla de re-verificación (texto ya listo) — esa cuenta sigue con el esquema viejo de 3 colores hasta que alguien lo actualice ahí. Sección 19 de las instrucciones del Project de Cowork (fuera del alcance de las herramientas de esta sesión — solo se puede editar desde la configuración del Project en claude.ai) también necesita el texto de reemplazo con el esquema de 4 colores; texto entregado directamente a Jerson en el chat.

Commits: `4762ca3` (origin) / `743d7b5` (3is).

## 2026-11-06 (tarde) — Rediseño del visor (Observatorio de Riesgos) y regla de "silencio prolongado"

**Contexto:** Jerson notó que el visor seguía mostrando dos incendios en RED (AMZ-20260801-001, Bolivia, sin actualizar desde 16-oct; AMZ-20260910-002, Brasil, sin actualizar desde 28-oct) pese a la migración de la tarde anterior. Investigación: ambos son eventos ONGOING con impacto real reportado (RED es correcto según WMO-1150), pero llevaban 21 y 9 días sin re-verificar porque la corrida diaria de hoy (15:18-18:07 UTC) ocurrió ANTES de que se actualizara el prompt de la tarea (19:46 UTC) con la regla de re-verificación del día anterior.

**Cambios en el visor (`index.html`), ya en vivo en ambos sitios:**
- Panel "Acerca de": niveles de alerta actualizados a 4 (Rojo/Naranja/Amarillo/Verde, WMO-1150) + nota de la cadencia de re-verificación y el principio de ventana de visualización. Commits `0af3f12` (origin) / `29ad325` (3is).
- Logos 3iS/ECHO subidos 10px (`position:relative;top:-10px`). Mismo commit.
- Título del visor cambiado de "Mapa de riesgos" a **"Observatorio de Riesgos — Cuenca Amazónica"** (ES/PT/EN), porque el visor va más allá de un mapa (eventos + pronóstico + análisis climático + alertas IDEAM). Decisión de Jerson tras proponer 4 opciones.
- Pestañas renombradas: Monitor → **Monitor de eventos**; Monitoreo climático → **Análisis climático**. Pronóstico y Alertas IDEAM sin cambio.
- Subtítulo del banner ahora es **dinámico por pestaña** (antes era fijo: "Eventos activos por amenaza y prioridad" siempre). Nueva función `updateSubtitle()` + diccionario `SUBTITLE_KEY`, llamada desde `showTab()` y `applyI18nText()`. Textos por pestaña (ES/PT/EN) en las 3 entradas del diccionario `DICT`. El subtítulo de Pronóstico se ajustó para reflejar las capas reales de Windy (Precipitación, Temperatura, Radar, Tormentas eléctricas) en vez de un texto genérico.
- Commits: `4203a36`→`b3a964b` (origin, tras rebase), `1ea444c` (3is).

**Intento de re-verificación inmediata (sin éxito):** se disparó la tarea diaria manualmente dos veces vía `fire_trigger` para forzar la re-verificación de los dos incendios ya mismo. Ambos intentos devolvieron `no_signed_approval`: un disparo manual de una tarea que `requires_local_device` corre en la nube sin acceso al computador, aunque el computador esté conectado en esa misma sesión de Cowork — la aprobación firmada del dispositivo solo se obtiene en la corrida programada normal o si Jerson la dispara él mismo desde la app de Claude en su equipo. No se reintentó una tercera vez. Quedó para la corrida programada de mañana (09:00 Bogotá).

**Regla nueva — SILENCIO PROLONGADO (paso 5 de la tarea diaria):** Jerson señaló un vacío real en la regla de re-verificación: un evento ONGOING sin fuente oficial que lo confirme NUNCA se cierra (correcto, evita adivinar), pero tampoco queda registro de que se intentó verificarlo — así, un incendio puede quedar indefinidamente en RED, sin actualizar, sin que nada en el dato refleje que su falta de cobertura mediática durante semanas es en sí misma información relevante. Solución (sin verificación manual, sin cerrar a ENDED):
- Si un evento activo lleva más del DOBLE del umbral normal de re-verificación de su peligro sin actualización real, Y la búsqueda del día no encontró nada nuevo, Y `NOTES_ES` todavía NO contiene la frase "SIN RESPALDO TRAS MÚLTIPLES INTENTOS": se agrega esa nota (en ES/PT/EN) documentando la ausencia de fuente pese a búsquedas repetidas, sin cambiar `EVENT_STATUS` ni `ALERT_PRIORITY`. Esta nota SÍ cuenta como actualización legítima (bump de `LAST_UPDATED_DATE`/`UPDATE_COUNT`) porque documenta el estado real de la verificación, no un hecho inventado.
- Si la frase YA está en las notas, no se repite ni se vuelve a tocar el evento esa corrida (evita bucles de auto-actualización que reiniciarían el conteo de "vencido" cada día). El evento sigue envejeciendo según el umbral normal hasta que aparezca una fuente real (confirmando que sigue activo o que terminó).
- Aplicado al prompt de `trig_0136rVLAjj2UwZoUYX4RqDHL` vía `update_trigger` (re-firmado por Jerson). **Pendiente:** aplicar el mismo texto a la tarea de `jachicanoy@3is.org`.

**Documentación actualizada:** este archivo. Pendiente aplicar el mismo resumen a `claude/contexto-migracion-github-2026-10.md` (Project de Cowork) y `claude/bitacora-reuniones-equipo.md`.

## 2026-11-13 — Rediseño del banner: logo de CUENCA, fondo blanco y nuevo nombre "PRISMA Amazonía"

**Pedido de Jerson:** organizar los 3 logos del banner (CUENCA primero a la izquierda, 3iS segundo, ECHO tercero en su versión de letras azules), cambiar el fondo del banner principal de degradado navy/teal/cyan a blanco, mantener el tamaño del banner (sin ensancharlo) y la altura visual de los logos, mover la barra de pestañas para que quede debajo de los logos (no al lado), y renombrar el visor de "Observatorio de Riesgos" a **"PRISMA Amazonía"** ("Plataforma Regional de Inteligencia y Seguimiento Multiamenaza Amazónica").

**Logos nuevos añadidos al repositorio:** `logo_cuenca.png` (logo del proyecto CUENCA, circular + texto), `3is_logo.png` (logo principal de 3iS con eslogan "information · innovation · impact", reemplaza el SVG en blanco embebido que solo se veía sobre fondo oscuro), `echo_logo.png` (reemplazado por la versión horizontal "Financiado por la Unión Europea — Ayuda Humanitaria" con texto en azul, antes era un recorte pequeño en blanco). Los tres se muestran a `height:38px;width:auto` (se preserva la proporción real de cada archivo en vez de forzar un ancho fijo), con una clase `.banner-logo` que se reduce a 26px en pantallas angostas (antes `≤760px`) para que los 3 quepan sin desbordarse.

**Banner (`#banner`):**
- Fondo: de `linear-gradient(135deg, navy, teal-deep, cyan)` a `#ffffff` sólido. Se quitó la textura decorativa de puntos blancos (`.dot-field`), invisible sobre fondo blanco.
- Título y subtítulo: colores invertidos de blanco/aqua-tint a `var(--3is-navy)`/`var(--3is-teal-deep)` para mantener contraste sobre el nuevo fondo claro.
- Botón de idioma (`.toolbar-btn-ghost`) e ícono de globo: mismo cambio, de blancos translúcidos (pensados para fondo oscuro) a borde/relleno/texto en la paleta cian/teal-deep habitual del resto del visor.
- Pestañas inactivas (`.tab-btn`): de `rgba(255,255,255,.14)`/texto blanco a `var(--3is-gray)`/texto navy — la pestaña activa sigue en blanco con texto navy, igual que antes.

**Barra de pestañas — ahora en su propia fila:** antes `.tabs-bar` se posicionaba con un offset calculado (`left:calc(1.5rem + 207px + 1cm)`) para quedar a la derecha de los logos, a la altura del borde inferior del banner. Con 3 logos el ancho de esa fila ya no era constante ni predecible, así que se simplificó: `.tabs-bar` pasa a `left:1.5rem;right:1.5rem` (ocupa todo el ancho, como ya hacía solo en móvil) y el padding inferior extra que antes solo se aplicaba en pantallas `≤760px` (`padding-bottom:3.4rem`) ahora es permanente en `#banner`, dejando sitio para que la fila de pestañas quede siempre debajo de logos+título, nunca a un lado.

**Nombre del visor → "PRISMA Amazonía":** se preguntó a Jerson dónde debía ir el nombre completo del acrónimo ("Plataforma Regional de Inteligencia y Seguimiento Multiamenaza Amazónica"), dado que el subtítulo del banner ya tenía un uso (texto dinámico distinto por pestaña, añadido el 06-11-2026). Decisión: el nombre completo **reemplaza** el subtítulo dinámico — el banner ahora siempre muestra "PRISMA Amazonía" + el nombre completo debajo, igual en las 3 pestañas. El texto que antes variaba por pestaña (qué muestra cada una) se trasladó al panel "Acerca de"/"Sobre"/"About", como primer párrafo nuevo bajo el título "PRISMA Amazonía", en ES/PT/EN. La función `updateSubtitle()` y el diccionario `SUBTITLE_KEY` (que eran por pestaña) se reemplazaron por una sola clave fija `subtitleFull` por idioma; las claves antiguas `subtitleMonitor/Forecast/Climate/Ideam` se conservan en el diccionario (ya no se usan en el banner, mantenidas por si se necesitan más adelante). `<title>` de la pestaña del navegador actualizado a "PRISMA Amazonía". Historial de versiones del panel "Acerca de" actualizado con una entrada para el 06-11-2026 (que no se había registrado ahí) y una para hoy.

**Verificación antes de publicar:** se montó una vista previa local (servidor HTTP + Playwright, sin tocar el repositorio en producción) con los 3 logos reales, en 3 anchos (1400px, 900px, 375px) y en los 3 idiomas, confirmando: los 3 logos se ven completos y sin recortes en escritorio y en móvil, el título/subtítulo cambian de idioma correctamente, el panel "Acerca de" muestra la nueva sección "PRISMA Amazonía" con el contenido por pestaña, y no hay errores de JavaScript nuevos en consola (los únicos 404 son los de datos — `events.json`, etc. — esperados en una vista previa sin servidor real).

**Commits:** pendientes de registrar aquí tras el push (ver `git log` — `index.html`, `logo_cuenca.png`, `3is_logo.png`, `echo_logo.png`).

**Documentación:** este archivo.

## 2026-11-13 (ajustes) — Logos arriba, subtítulo de una línea con iniciales PRISMA resaltadas, pestaña activa en teal

**Feedback de Jerson tras ver el rediseño anterior:** le gustó el resultado, con 4 ajustes puntuales:

1. **Logos más arriba:** antes quedaban a ~71px del borde superior del banner (centrados verticalmente junto al título, que es más alto). Se cambió `.banner-logos-row` para que ya no herede la alineación inferior de la fila (se le dio `align-self:flex-start`, independiente de la altura del bloque de título) y se ajustó el offset vertical para que queden a exactamente **5px** del borde superior del banner, medido con Playwright (`getBoundingClientRect()`), en vez de calcularlo a ojo.
2. **Subtítulo en una sola línea, resaltando las iniciales de PRISMA:** se quitó el `max-width:300px` que forzaba el salto a 2 líneas. El texto completo del acrónimo ya formaba PRISMA con sus iniciales (Plataforma-Regional-de-Inteligencia-y-Seguimiento-Multiamenaza-Amazónica → P-R-I-S-M-A); se resaltan esas 6 letras en negrita y en el color aqua de 3iS (`var(--3is-aqua)`) dentro del subtítulo, vía `innerHTML` en vez de `textContent` (`updateSubtitle()` actualizado).
3. **Traducción al inglés fijada por Jerson:** "Platform for Regional Intelligence and Surveillance of Multi-hazards in the Amazon" (también forma P-R-I-S-M-A). Reemplaza la traducción provisional de la sesión anterior.
4. **Portugués reordenado para que también deletree PRISMA:** la traducción provisional anterior no conservaba el orden de iniciales. Nueva versión: "Plataforma Regional de Inteligência e Supervisão de Multiameaças da Amazônia" (P-R-I-S-M-A). El panel "Acerca de"/"Sobre"/"About" se actualizó con la misma redacción en los 3 idiomas (sin negrita ahí, solo en el banner).
5. **Pestaña activa ahora en teal (`var(--3is-teal)`), no blanco:** con el banner ya blanco, la pestaña seleccionada en blanco se fundía con el fondo. Se cambió el color de fondo de `.tab-btn.active` y el de los dos pseudo-elementos que generan el efecto de "pestaña de carpeta" (`::before`/`::after`, antes `#fff`, ahora `var(--3is-teal)`) para que el recorte curvo siga coincidiendo con el nuevo color de la pestaña activa. Es el mismo verde-azulado que ya se usa para los chips de filtro activos ("Todos", etc.), para mantener consistencia visual.

**Verificación:** vista previa local (Playwright) en 3 idiomas, confirmando medición exacta de 5px para los logos, el subtítulo en una línea con las iniciales resaltadas, y la pestaña activa visible en teal en las 4 pestañas.

**Documentación:** este archivo.

## 2026-11-13 (ajustes 2) — Logos 10px más abajo, espacio banner-tabs reducido, fondo blanco con difuminado azul

**Feedback de Jerson tras ver el rediseño anterior (fondo blanco plano):** "no tiene buen diseño", con 3 pedidos puntuales, trabajados en vivo sobre el visor real (GitHub Pages) usando Claude en Chrome para que pudiera ver los cambios mientras se probaban, antes de tocar el código fuente.

1. **Logos 10px más abajo:** de 5px a 15px desde el borde superior del banner (`.banner-logos-row` pasa de `top:-15px` a `top:-5px`; sigue usando `align-self:flex-start` para no depender de la altura del bloque de título).
2. **Espacio banner↔tabs-bar reducido:** el `padding-bottom` del banner baja de `3.4rem` a `2.4rem`. El hueco entre el título/logos y la barra de pestañas se redujo de ~78px a ~52px.
3. **Fondo con difuminado azul (alternativa a blanco plano):** se probaron varias variantes en vivo directamente sobre jachicanoy.github.io/3is-global.github.io antes de decidir. La versión final: un pseudo-elemento `#banner::before` con dos capas de gradiente — (a) un degradado horizontal que mantiene **blanco puro** desde el borde izquierdo hasta justo después de terminar los 3 logos (0 a 500px), y a partir de ahí transiciona a los mismos 3 colores que ya usa `.brand-divider` (aqua→cian→navy, la franja de 6px que queda justo debajo del banner), dándole continuidad visual; (b) un degradado vertical que desvanece ese color a blanco puro hacia el 82% de la altura del banner, para que no se vea como un bloque de color sólido. En pantallas angostas (`≤760px`, donde logos y título se apilan en vez de quedar lado a lado) se usa un *fallback* más simple: un lavado uniforme de arriba a abajo, sin la división izquierda/derecha.

**Bug encontrado y corregido durante la iteración:** la primera versión probada en vivo usaba `#banner > * { position:relative; z-index:1 }` para que los logos/título quedaran por encima del nuevo fondo (necesario porque un pseudo-elemento con `z-index:0` pinta por encima de contenido estático dentro del mismo contexto de apilamiento). Ese selector universal también capturaba `.tabs-bar` (hijo directo de `#banner`) y le sobrescribía `position:absolute` a `position:relative`, sacándola de su posicionamiento absoluto — eso hizo que la barra de pestañas pasara a fluir en el documento y dejara un hueco de ~32px antes de la línea `.brand-divider` (exactamente el síntoma que reportó Jerson: "la línea de los tabs y el contenido quedó abajo"). Se corrigió apuntando el `z-index:1` únicamente al primer `div` hijo de `#banner` (el que envuelve logos+título+botón de idioma), sin tocar `.tabs-bar`, que ya tiene su propio `position:absolute;z-index:2` y no lo necesitaba.

**Verificación:** iteración completa en vivo sobre el sitio publicado (inyección de CSS vía `javascript_tool` de Claude en Chrome, con capturas en cada paso) antes de tocar `index.html`; luego réplica exacta en el archivo fuente, validación de JS (`node --check`) y vista previa local (Playwright, 1400px y 375px) confirmando el mismo resultado visual, incluyendo el *fallback* móvil.

**Documentación:** este archivo.

## 2026-11-19 — Banner: se quita el logo de 3iS, difuminado recalculado, nota al pie "Producto desarrollado por 3iS"

**Pedido de Jerson:** quitar el logo de 3iS del banner (quedan solo CUENCA y ECHO), y en su lugar dejar constancia, en texto, de que el producto fue desarrollado por 3iS -- como nota al pie de página, con el nombre "3iS" enlazado a www.3is.org.

1. **Logo de 3iS retirado del banner:** la fila de logos ahora muestra solo CUENCA y ECHO (financiado por la Unión Europea). El archivo `3is_logo.png` no se borró del repositorio (sigue disponible por si se reutiliza en otro lugar), solo se quitó su `<img>` del banner.
2. **Difuminado azul recalculado:** el degradado blanco→azul detrás de los logos (ver entrada del 13-11-2026) estaba calibrado para terminar justo después del tercer logo (~500px). Con solo 2 logos la fila es más angosta (~290px), así que el punto donde empieza el color se adelantó (de 500/650/820px a 340/490/660px) para que el difuminado siga arrancando justo después de los logos, sin dejar un vacío de blanco de más ni empezar el azul sobre espacio vacío del banner.
3. **Nota al pie "Producto desarrollado por 3iS":** nuevo `<p id="pageFooter">` centrado, en gris, justo debajo de la tarjeta blanca redondeada del visor (fuera de `#av-3is-root`), con el texto en los 3 idiomas vía el mismo sistema de traducción del visor (`DICT.<idioma>.footerHTML`, aplicado en `applyI18nText()`): "Producto desarrollado por **3iS**" (ES) / "Produto desenvolvido pela **3iS**" (PT) / "Product developed by **3iS**" (EN). "3iS" es un enlace (`target="_blank"`) a `https://www.3is.org`.

**Verificación:** vista previa local (Playwright), confirmando que solo quedan 2 logos, que el difuminado ya no deja un hueco raro de blanco antes del azul, que la nota al pie aparece centrada bajo la tarjeta con el enlace correcto a 3is.org, y que el texto cambia correctamente en los 3 idiomas (`currentLang` + `applyI18nText()`).

**Documentación:** este archivo.

**Pendiente (no resuelto en esta tarea):** Jerson pidió además usar este mismo banner (ya actualizado) para el Informe Situacional Regional trimestral y para el informe mensual por país. El informe trimestral ya existe como documento Word/PDF (`Claude outputs/Informe_Situacional_Regional_2026-Q3.docx`) con un banner anterior (fondo navy, logo de 3iS incluido) y hoy solo en español; el informe mensual por país todavía no se genera (el menú "Descargar" del visor ya tiene el enlace preparado, pero la ruta `Reports/Informe_mensual_<pais>_vigente.pdf` aún no existe). Queda pendiente de que Jerson confirme el alcance exacto antes de tocar esos documentos -- ver conversación.

## 2026-11-25 — GDACS como fuente adicional, capas GLOFAS/GWIS/CIIFEN, indicador de frescura, leyenda IDEAM enriquecida, limpieza de pendientes

**Contexto:** lista de 13 pedidos de Jerson en una sola instrucción. Resumen de lo resuelto en esta tarea (lo no resuelto queda anotado al final).

1. **Arquitectura de automatización confirmada sobre una sola cuenta/tarea:** se verificó que la tarea programada "Monitor diario Cuenca Amazónica" en la cuenta personal de Jerson es la única activa -- no existe ya una tarea paralela en otra cuenta/área. Se limpió la nota de memoria del Project que describía dos tareas en paralelo.
2. **Colores de alerta (WMO-1150) y silencio prolongado:** se confirmó que la tarea diaria ya implementaba correctamente el esquema de 4 colores (RED/ORANGE/YELLOW/GREEN) y la regla de SILENCIO PROLONGADO. Se reforzó explícitamente en el prompt de la tarea que esa regla es 100% automática, sin ningún paso de validación humana.
3. **GDACS como fuente adicional (nuevo):** `scripts/fetch_gdacs_candidates.py` + `.github/workflows/fetch-gdacs.yml` -- workflow diario (11:30 UTC, ~2h antes de la tarea diaria) que consulta la API pública y gratuita de GDACS (inundación, sequía, volcán; sismos e incendios excluidos a propósito -- sismos sin indicadores Sendai útiles vía esta API, incendios ya cubiertos por FIRMS), geo-verifica cada candidato contra `amazon_basin_project.geojson` con shapely, y escribe `GDACS_Candidates/candidates.json`. Es 100% determinista (sin costo de tokens) y de solo lectura para la tarea diaria: nunca crea ni actualiza un Event_ID por sí solo, solo aporta candidatos y cifras de afectación tipo Sendai que la tarea diaria debe seguir verificando con el mismo cruce de fuentes de siempre. El prompt de la tarea diaria se actualizó para leerlo como fuente Tier 1 adicional.
4. **Indicador visual de frescura (nuevo):** cada evento muestra ahora un punto de frescura junto a su fecha de actualización (tarjetas y popups), en escala de grises independiente del color de `ALERT_PRIORITY`: negro = confirmado hace ≤7 días, gris medio = 8-21 días, gris claro = más de 21 días. Calculado en días UTC completos desde `lastUpdated`.
5. **Capas GLOFAS, GWIS y CIIFEN (nuevo):** tres capas opcionales en el selector de capas del mapa principal, desactivadas por defecto (a diferencia de la capa SST/ENSO, que sí está activa por defecto): GLOFAS (Copernicus EMS/ECMWF, riesgo de inundación pronosticado a 15 días, capa `FloodSummary1_30`), GWIS (Copernicus EMS/ECMWF, índice de peligro de incendio pronosticado, capa `ecmwf.fwi`) y CIIFEN (anomalía climática compuesta de El Niño fuerte histórico, no un pronóstico de esta temporada, capa `oni_chirps_elnino_SON_clim_difference`). Las tres son el servicio WMS público del proveedor original (no una copia alojada por terceros). Se dejaron desactivadas por defecto a propósito, para no mezclar capas de pronóstico/contexto con los eventos confirmados coloreados por `ALERT_PRIORITY`.
6. **Leyenda de Alertas IDEAM enriquecida (nuevo):** cada nivel (Alto/Medio/Bajo) ahora muestra también su significado en lenguaje llano junto al término nativo de IDEAM, alineado con la terminología WMO-1150 ya usada en el resto del monitor: Alto = "Actuar -- impacto probable", Medio = "Prepararse -- vigile de cerca", Bajo = "Be aware" / "Informativo -- manténgase informado".
7. **Verificación de actualizaciones IDEAM:** se confirmó que el workflow `fetch-ideam.yml` sigue corriendo y actualizando correctamente a diario (sin cambios necesarios más allá de la leyenda).
8. **Referencias sueltas a la URL antigua del repo:** se encontraron y corrigieron las únicas 2 referencias sin etiquetar a la URL anterior (`jersoncatalyst.github.io`), en dos archivos locales del computador de Jerson (`Claude outputs/guia_tecnica_implementacion.md` y `Claude outputs/tarea_diaria_actualizada.md`); el código del repo y los documentos del Project ya estaban correctamente anotados.
9. **Informes por país:** explícitamente pospuesto a pedido de Jerson ("aún no").

**Verificación antes de publicar:** entorno de prueba local (servidor + Playwright) con datos reales descargados del sitio en vivo (límite de la cuenca, capas IDEAM, `GDACS_Candidates`), confirmando: las 3 capas nuevas aparecen desactivadas por defecto en el selector; la pestaña "Alertas IDEAM" solo aparece con el filtro de país en Colombia y su leyenda enriquecida renderiza correctamente; el indicador de frescura muestra los 3 colores correctos en tarjetas de evento; sin errores nuevos de consola (los 2 404 observados -- `echo_logo.png`/`logo_cuenca.png` -- son artefactos del entorno de prueba sintético, no del sitio real).

**Publicación:** commit en `origin` (hash `09d9691`) y commit equivalente en `3is` vía cherry-pick (hash `c039a28`, historias independientes) -- ambos remotos confirmados al día. Prompt de la tarea diaria actualizado para consumir `GDACS_Candidates/candidates.json`.

**Pendiente de esta misma instrucción (no resuelto hoy):**
- **Automatización del banner+traducción trimestral:** el proceso sigue siendo manual (scripts ad hoc de una sesión anterior); no se automatizó en esta tarea.
- **Traducción del Mapa 1 (coroplético) del informe trimestral:** bloqueado -- no existe ningún script generador de ese mapa en el repositorio (`build_quarterly_report_data.py` solo produce las cifras tabulares de `Reports/<Q>/data.json`, no la imagen del mapa). Requiere que Jerson confirme dónde está ese generador o si hay que reconstruirlo desde cero.
- **Borrado del asset de Earth Engine** (`projects/ee-jersoncatalyst/assets/enso_sst_climatology_1991_2020`): bloqueado -- no hay credenciales de Google/Earth Engine configuradas ni en el computador de Jerson ni en el entorno en la nube de esta tarea para completarlo sin intervención de Jerson.

**Documentación:** este archivo, y el panel "Acerca de"/"Sobre"/"About" del visor (secciones de capas externas/frescura y Alertas IDEAM, ya con historial de versión actualizado en los 3 idiomas).

## 2026-11-25 (continuación) — Leyendas reales, recorte a la cuenca, capa GDACS, semana móvil y eliminación del desplegable "Evento"

**Contexto:** 5 pedidos adicionales de Jerson el mismo día, sobre el lote recién publicado (GDACS/GLOFAS/GWIS/CIIFEN/frescura/leyenda IDEAM).

1. **Leyenda real de colores para GLOFAS/GWIS/CIIFEN (nuevo):** antes solo había una nota de texto; ahora cada capa activa muestra su imagen oficial de leyenda (`GetLegendGraphic` del propio servicio WMS del proveedor), verificada manualmente porque cada servidor exige parámetros distintos: GLOFAS solo responde con `version=1.1.1` (la 1.3.0 da error 500 del lado del servidor); GWIS exige el parámetro extra `SLD_VERSION=1.1.0`; CIIFEN funciona directo con `version=1.3.0`.
2. **Recorte visual a la cuenca amazónica (nuevo):** las 3 capas externas ya no cubren toda la región — se recortan a la forma real de la cuenca (`amazon_basin_project.geojson`, un `MultiPolygon` con huecos internos) mediante un `clip-path` CSS aplicado a un *pane* propio de Leaflet, recalculado en cada *pan*/*zoom* proyectando el polígono real a coordenadas de pantalla. El mapa base y los eventos no se ven afectados, solo esas 3 capas de pronóstico/contexto.
3. **Nueva capa opcional "GDACS — candidatos sin verificar":** grafica los candidatos de `GDACS_Candidates/candidates.json` (inundación, sequía, actividad volcánica) con un estilo propio (marcador violeta punteado con un "?"), explícitamente distinto tanto del color de `ALERT_PRIORITY` como del indicador de frescura, para que nunca se confunda con un evento ya confirmado. Apagada por defecto, como las demás capas de contexto. Los candidatos de inundación/sequía normalmente no traen coordenada puntual (GDACS agrega varias localidades bajo un mismo evento); en ese caso se usa el centroide del país como ubicación aproximada, dejándolo explícito en el popup ("Ubicación aproximada"). Los popups muestran tipo de amenaza, país, región, nivel de alerta GDACS, cifra de impacto tipo Sendai si existe, fechas, si es posible actualización o evento nuevo, y el enlace a la fuente — nunca reciben `Event_ID` ni se mezclan con la base de datos hasta ser verificados manualmente.
4. **Semana móvil de 7 días como vista principal (nuevo):** el Monitor de eventos muestra por defecto solo los eventos de los últimos 7 días (según `lastUpdated`/`eventDate`/`firstDetected`, lo más reciente disponible), con un botón para alternar a "Ver todos los eventos" (historial completo) y volver. El rango manual Desde/Hasta sigue teniendo prioridad total sobre la semana móvil cuando el usuario lo usa.
5. **Etiqueta del rango de fechas visible (nuevo):** debajo del selector de idioma, solo en la pestaña Monitor de eventos, aparece una frase traducida (ES/PT/EN) indicando qué rango se está viendo — p. ej. "Eventos del 18 al 25 de noviembre de 2026" en semana móvil, "Mostrando todos los eventos (historial completo)" en modo Todos, o "Eventos desde/hasta..." con un rango manual.
6. **Eliminación del desplegable "Evento" (a pedido explícito de Jerson, no solo sincronización):** el filtro de un evento puntual ya no depende de un `<select>` separado — ahora se activa haciendo clic en la tarjeta de ese evento en el panel derecho (la misma tarjeta vuelve a quedar resaltada), con un enlace "Ver todos ×" junto al título del panel de población afectada para volver a la vista completa. Un segundo clic sobre la misma tarjeta también la deselecciona.
7. **Corrección de un efecto secundario de diseño:** el nuevo renglón de la etiqueta de rango de fechas (punto 5) aumentó la altura de esa columna del encabezado lo suficiente como para que el menú desplegable de idioma quedara visualmente debajo de la barra de pestañas, haciendo que un clic sobre "Português"/"English" cayera en realidad sobre la pestaña de abajo. Se corrigió subiendo el nivel de apilamiento (*z-index*) de esa columna del encabezado por encima de la barra de pestañas.

**Verificación:** entorno de prueba local (servidor + Playwright) con datos sintéticos de control (3 eventos con fechas conocidas, 2 candidatos GDACS -- uno con coordenada puntual y otro sin ella, para probar el respaldo por centroide de país), confirmando: las 3 leyendas reales se ven (imágenes PNG, no solo texto); el recorte a la cuenca se aplica (`clip-path` confirmado vía estilo computado); la capa GDACS aparece apagada por defecto y sus 2 marcadores se grafican correctamente (incluida la condición de carrera corregida: el candidato que depende del centroide del país solo se dibujaba si los límites nacionales ya habían cargado, ahora se vuelve a renderizar cuando terminan de cargar); la semana móvil muestra solo 1 de 3 eventos por defecto y el botón "Ver todos" muestra los 3; la etiqueta de rango de fechas aparece solo en el Monitor de eventos y se traduce correctamente a los 3 idiomas; el desplegable "Evento" ya no existe, un clic en una tarjeta filtra correctamente el panel de población afectada/mapa/lista, y el enlace "Ver todos ×" limpia la selección; el rango manual Desde/Hasta sigue teniendo prioridad sobre la semana móvil; sin errores nuevos de consola.

**Publicación:** commit de código en `origin` (hash `ba4d980`) y equivalente en `3is` vía cherry-pick (hash `c0b2dc0`, historias independientes); commit separado de documentación del panel "Acerca de" en `origin` (hash `137f33b`) y `3is` (hash `d2b38f8`) -- ambos remotos confirmados al día.

**Documentación:** este archivo, y el panel "Acerca de"/"Sobre"/"About" del visor (nueva entrada de historial de versiones y notas de la sección "Capas externas y frescura", en los 3 idiomas).

## 2026-11-30 — Alertas SENAMHI (Perú): avisos hidrológicos y meteorológicos recortados a la cuenca

Réplica del modelo IDEAM (Progreso 6) para Perú, a partir de la plataforma de interoperabilidad del Observatorio Nacional del Tiempo, Agua y Clima del SENAMHI (observatorio.senamhi.gob.pe).

1. **Nuevo pipeline determinista** `scripts/fetch_senamhi_alerts.py` + `.github/workflows/fetch-senamhi.yml`:
   - **Avisos hidrológicos** (`/api/hydrology/warnings`): un punto por estación con aviso vigente (río, estación, nivel, plazo, vigencia, coordenadas). Se conservan solo las estaciones dentro de `amazon_basin_project.geojson`.
   - **Avisos meteorológicos** (`/api/risks/weather-warnings` y `/{id}`): para cada aviso Vigente o Emitido se toma el mapa del día (hora de Lima) o, si el aviso aún no empieza, el primero. La geometría viene del WFS de IDESEP (URL que entrega la propia API en `maps[].downloads.geojson`); se descarta el "Nivel 1" (sin aviso), se une por nivel, se recorta a la cuenca y se simplifica (~500 m, 4 decimales).
   - Salidas en `SENAMHI_Alerts/`: `hidrologia.geojson`, `avisos_meteorologicos.geojson`, `meta.json`. Instantánea sin historial; nunca escribe en `Events/` ni en `Impacts/`.
   - Corre 3 veces al día (`15 11,17,23 * * *` UTC = 06:15, 12:15 y 18:15 Bogotá/Lima), con su script, y a mano. **Primer workflow con grupo de concurrencia propio** (`fetch-senamhi`) y bucle de reintento de `pull --rebase`/`push` (3 intentos), según la mejora propuesta en la guía técnica (5.6).
   - Si la API falla o cambia de forma, el script termina con error antes de escribir: se conservan las capas anteriores.
2. **Nueva pestaña "Alertas SENAMHI — Perú"** en el visor, visible **solo con el filtro de país en Perú** (misma regla que IDEAM con Colombia). Mapa propio con las dos capas, popups trilingües y leyenda con la escala común **Alto/Medio/Bajo = Extremo/Fuerte/Moderado** (mismos colores que IDEAM). Los avisos emitidos que aún no entran en vigencia se dibujan con borde punteado y relleno tenue.
3. `SENAMHI_Alerts/meta.json` entra al cálculo de "Última actualización" del Monitor, junto con eventos, FIRMS e IDEAM.

**Primera corrida (30-11-2026, 22:34 Lima):** 12 avisos hidrológicos vigentes en Perú, 7 en la cuenca (Loreto: Napo —Extremo—, Marañón y Nanay —Fuerte—, Amazonas ×2; San Martín: Biavo; Junín: Tulumayo); 8 avisos meteorológicos vigentes o emitidos, 5 con área en la cuenca. Salida total ~80 KB.

**Verificación:** consulta en vivo de la API; script probado de punta a punta; visor probado en local con Playwright (1400 y 375 px, ES/PT/EN): la pestaña aparece solo con Perú, se oculta y regresa al Monitor al cambiar de país, popups y leyenda traducidos, sin errores de consola; `node --check` del script embebido.

**Hallazgo en la primera corrida en GitHub Actions (30-11-2026):** los runners de GitHub reciben *timeout* de conexión contra `servicios.senamhi.gob.pe` (IPv4 190.119.131.16), mientras que desde Colombia la misma consulta responde en menos de un segundo: el SENAMHI filtra por IP de origen. Ajustes: (1) el script comprueba primero si el servidor es alcanzable y, si no, emite un aviso (`::warning::`) y termina sin escribir, conservando la última instantánea; (2) la pestaña muestra un aviso de antigüedad cuando la última actualización exitosa tiene más de 24 h, con enlace al Observatorio; (3) la instantánea publicada se generó desde un equipo en Colombia. **Pendiente:** acordar con el SENAMHI el acceso desde GitHub (cuenta institucional de la API y, si hace falta, habilitación de origen) o definir otro entorno de ejecución con salida permitida.

**Nota de acceso:** las consultas usadas responden sin clave. La API documentada del SENAMHI pide una cuenta gratuita aprobada; se recomienda registrarla con correo institucional de 3iS para tener la vía oficial si el acceso abierto cambia. Las capas WMS/WFS de IDESEP no requieren registro.

## 2026-12-02 — Alertas SENAMHI en vivo desde el navegador (API + WMS de IDESEP)

Respuesta al hallazgo del 30-11 (los runners de GitHub no alcanzan al SENAMHI). Se verificó que el **navegador** sí puede consultarlo: la API del Observatorio (`servicios.senamhi.gob.pe/api`) responde con CORS abierto (`Access-Control-Allow-Origin: *`) y el GeoServer de IDESEP sirve imágenes WMS (no requieren CORS). La pestaña pasa a consultar en vivo:

1. **Avisos meteorológicos — hoy:** la API da la lista y el detalle de cada aviso Vigente; se elige el mapa cuya fecha es hoy (hora de Lima) y se pide como WMS `g_aviso:view_aviso` con `viewparams=qry:<número>_<mapa>_<año>` y `cql_filter=cod_even<>13`, los mismos parámetros que usa la API en sus descargas. Todos los avisos van en una sola capa WMS (varios `layers`/`viewparams`), ordenados para que los niveles altos queden encima.
2. **Avisos meteorológicos — próximos días** (apagada): primer mapa de los avisos Emitidos que aún no empiezan.
3. **Avisos hidrológicos:** puntos por estación desde `/hydrology/warnings`, filtrados a la cuenca en el navegador (ray casting sobre `amazon_basin_project.geojson`), con el color oficial del nivel.
4. **Activación de quebradas — hoy** (apagada): WMS `g_acti_quebrada:view_av_activ_qdra` (verificado: 13 240 polígonos con fecha del día).
5. **Índice de peligro de incendios FWI** (apagada): WMS `g_09_03:09_03_999_03_001_513_0000_00_00` (verificado: fecha del día), con su leyenda oficial (`GetLegendGraphic`).
6. **Popup por punto:** como el GeoServer no permite `GetFeatureInfo` desde otro origen (sin CORS, `X-Frame-Options: SAMEORIGIN`, sin JSONP), el clic en el mapa consulta `/risks/weather-warnings/by-location` y muestra los avisos vigentes en ese punto con la descripción del mapa del día.
7. Las capas WMS se recortan a la cuenca con un `clip-path` propio del mapa de la pestaña (coordenadas de capa, recalculado en `zoomend`).
8. **Respaldo:** si la API no responde (15 s), se usa la instantanea `SENAMHI_Alerts/*` y se muestra su antigüedad. `fetch-senamhi.yml` pasa a 1 corrida diaria.
9. Colores de la pestaña alineados con los del SENAMHI (amarillo `#ffff00`, naranja `#ffa500`, rojo `#ff0000`), para que coincidan con las imágenes WMS.

**Capas evaluadas y descartadas:** `g_04_08:*` (peligro de movimientos en masa por lluvias, 24–168 h): son 3 polígonos disueltos sin fecha, no se pudo verificar su vigencia. `g_100_02:AVISO_PRONOSTICO_FWI`, `g_aviso:view_aviso` sin `viewparams` y `view_aviso_24horas_5dias_ultimos`: vacías.

**Verificación:** consultas en vivo desde Colombia (API, WFS de conteo y fechas, GetMap y GetLegendGraphic); modo de respaldo probado en local con Playwright; modo en vivo probado en el sitio publicado.

**Limitación:** no se pudo comprobar el acceso desde fuera de Colombia y Perú; si el SENAMHI bloquea al usuario, la pestaña cae al respaldo.

**Corrección en el Monitor (mismo día):** el recorte de GLOFAS/GWIS/CIIFEN a la cuenca (Progreso 14) calculaba el `clip-path` en coordenadas de contenedor (`latLngToContainerPoint`), pero el pane vive dentro de `mapPane`, que se traslada al arrastrar: tras un arrastre, el recorte quedaba desplazado tantos píxeles como se hubiera movido el mapa (comprobado: traslado de 250×80 px = desfase de 250×80 px). Ahora usa coordenadas de capa (`latLngToLayerPoint`). La pestaña SENAMHI usa el mismo método y además dibuja el límite de la cuenca.

## 2026-12-15 — Concurrencia por workflow y reintento de push

**Problema:** los cuatro workflows que escriben en `main` (agregados, FIRMS, IDEAM y GDACS) compartían el grupo de concurrencia `amazon-monitor-main-writes`. GitHub admite una ejecución en curso y una en espera por grupo; si llega una tercera, cancela la que esperaba. El 15-12, el push de la tarea diaria (`4a0ced0`) disparó tres workflows a la vez y la reconstrucción de agregados quedó cancelada, así que los eventos nuevos no aparecieron en el visor hasta que se ejecutó a mano.

**Cambio:**
- Cada workflow tiene ahora su propio grupo de concurrencia (`rebuild-aggregates`, `publish-firms`, `fetch-ideam`, `fetch-gdacs`; `fetch-senamhi` ya lo tenía), con `cancel-in-progress: false`. Así un workflow solo se encola detrás de sí mismo y nunca cancela a otro.
- El paso de publicación de esos cuatro workflows reintenta `git pull --rebase` + `git push` hasta 5 veces, con espera creciente, como ya hacía SENAMHI. Como cada workflow escribe archivos distintos, el rebase no genera conflictos.

**Operación nueva (mismo día):** la tarea diaria corre en Claude Desktop (Cowork) con la cuenta institucional, que no permite `git push` desde su entorno. La tarea deja su commit en la rama local `daily` del computador del monitor, y una tarea del Programador de tareas de Windows (`push_prisma.sh`, 10:15 y 13:15) lo publica a nombre de la cuenta de servicio `lab3is`.

## 2026-12-15 (continuación) — Horas en hora de Bogotá

- **Visor:** todas las horas visibles se muestran en hora de Bogotá (UTC−5, sin horario de verano), con la etiqueta "(UTC−5, Bogotá)": "Última actualización", fecha de actualización de IDEAM y SENAMHI, hora de consulta en vivo del SENAMHI, ventana y popups de los focos FIRMS. El indicador de frescura de los eventos cuenta los días según la fecha de Bogotá. Los datos (`meta.json`, `IDEAM_Alerts/meta.json`, `SENAMHI_Alerts/meta.json`, `firms_hotspots.json`) se siguen guardando en UTC: solo cambia la presentación.
- **GitHub Actions:** los mensajes de los commits automáticos usan la hora de Bogotá ("… hora Bogotá"). Los `cron` siguen en UTC, porque GitHub los interpreta así, pero cada uno lleva un comentario con su hora en Bogotá.

## 2026-12-16 — Reglas de cierre, duplicados y fecha de actualización (aprobado por el usuario)

- Avisos/pronósticos: ENDED al vencer su vigencia.
- Lluvia extrema, tormenta e inundación: ENDED tras 30 días sin fuente nueva, sin afirmar fecha de fin.
- Calor extremo: re-verificación cada 7 días.
- La nota SIN RESPALDO y los cierres administrativos NO cambian LAST_UPDATED_DATE (última información real).
- Duplicados cerrados: AMZ-20261204-001 (de 20261201-001) y AMZ-20261116-001 (de 20261111-002). Eliminado Impacts/AMZ-20261204-001.json (500 familias contadas dos veces).
- Cerrados por caducidad: AMZ-20260911-002, 20261002-001, 20260914-002, 20260907-001, 20261016-001.
- Actualizados: texto "Acerca de" de index.html y reglas de scripts/daily_monitor_claude.py.

## 2026-12-16 (b) — Plazos de cierre redefinidos por el usuario (reemplazan los de la entrada anterior)

Re-verificación / cierre sin fuente nueva: lluvia extrema, tormenta, inundación repentina 7/14 días; inundación de río 14/21; deslizamiento 14/21; incendio 7-10/11; calor extremo 7/14; sequía 30/60; deforestación 30-60/60. Sismo: 2 días después (ORANGE/RED o con riesgo secundario: seguimiento). Pronóstico/aviso: al vencer vigencia. La nota SIN RESPALDO deja de usarse (el cierre llega antes).

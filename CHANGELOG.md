# Changelog — Obsidian Markdown Comparator

## [0.12.0] — Módulos en ventana propia

### Nuevas funciones
- **Inventario de PCs Windows** — por SSH, o «Esta PC» para la computadora donde corre la app
- **Usuario y contraseña** — alternativa a la clave SSH; la contraseña no se guarda
- **Completar** — copia al otro panel solo lo que falta o está vacío, sin pisar contenido
- **Marcar distintos** y **Ordenar el otro igual** en los dos paneles, para cualquier nota

### Cambios
- «Aplicar marcados →» pasa a llamarse «Guardar marcados en la ficha»; los botones del
  módulo tienen nombres más claros y explicación al pasar el mouse
- El módulo avisa antes de descartar cambios sin guardar en los paneles
- Reordenar conserva las propiedades marcadas
- «→ A vacíos» pasa a la lista de acciones como «Copiar solo si existe vacía»; la lista
  ya no repite lo que hacen los botones

### Correcciones
- «Copiar vacía» borraba el contenido si la propiedad ya existía; ahora solo la crea si falta
- **Menú Módulos** — la barra de inventario sale de la ventana principal y pasa a
  «Inventario de PCs», una ventana aparte con los mismos botones ordenados en pasos
- La ventana del módulo muestra sus propios mensajes de estado y, si se cierra y se
  vuelve a abrir, conserva la lectura

### Cambios internos
- `modulos/` — cada módulo es una clase que hereda de `ModuleWindow` y se suma a `MODULES`

## [0.11.0] — Filtro de propiedades y relevamiento por consola

### Nuevas funciones
- **Filtro al escribir** — el campo de la pestaña de propiedades muestra solo las que
  coinciden en nombre o contenido, sin distinguir mayúsculas ni tildes
- **`relevar.py`** — releva una o varias PCs Linux por SSH y guarda un JSON por equipo
  para abrir con «Abrir JSON» en la barra de inventario

### Cambios
- "Todo" y las acciones por lote solo alcanzan a las propiedades visibles en el filtro

## [0.10.0] — Barra de inventario y guardado que conserva el formato

Fusión de `markdown-fusion-compare-inventario-v3`, que partía de la 0.0.7.

### Nuevas funciones
- **Barra de inventario** — lee una PC Linux por SSH (o un JSON), verifica la huella
  del equipo, busca su ficha por MAC, marca las diferencias y aplica las elegidas
  con backup y registro en incidencias
- **Historial por MAC** — guarda cada lectura por SSH y avisa si cambió o rotó un disco
- **→ A vacíos** — copia lo marcado solo donde el destino tiene la propiedad vacía
- **Orden de propiedades** — A → Z, Z → A o como el otro panel

### Cambios
- **Guardar** solo modifica las líneas que cambiaron en la nota cargada y deja un
  backup en `~/.markdown-fusion-compare/backups`
- La barra de acciones por lote pasa a dos filas para que la ventana entre en pantalla

### Correcciones
- Guardar una nota nueva o importada de JSON fallaba con "No filepath specified"
- Guardar sobre un archivo distinto del cargado ya no mezcla los dos contenidos

## [0.9.0] — Importación de índices JSON del inventario

### Nuevas funciones
- **Abrir el JSON de `Recolectar-InventarioPC.ps1`** desde un panel y cargar sus campos como propiedades comparables con el YAML de la ficha
- Importar arreglos de hardware como valores de lista y mantener el JSON original sin modificaciones
- Reconocer colecciones comunes (`resultados`, `equipos`, `notas`) y objetos o listas JSON simples
- Abrir índices JSON como argumento al iniciar `main.py`, junto con una nota Markdown opcional
- Guardar la importación como una nota Markdown nueva sin sobrescribir el JSON ni el informe de origen

## [0.8.1] — Fix renderizado Markdown

### Correcciones
- **WikiLinks renderizados correctamente** — `[[enlace]]` aparece como
  píldora morada en vez de CSS crudo. Causa: las comillas dobles dentro
  del f-string `style="..."` rompían el atributo HTML. Fix: las reglas
  de estilo se movieron a clases CSS (`.wikilink`, `.inline-code`, `.tag`)
  definidas en el template, eliminando el conflicto de comillas
- **Código inline** (`\`código\``) muestra fondo verde correcto en vez
  de texto plano
- **Itálica** no cruza saltos de línea (regex ajustado a `[^*\n]+`)
- Estilos `a`, `del` y `blockquote` presentes en todas las vistas

## [0.8.0] — Layout en tabs + WikiLink en editor + Agregar propiedades

### Nuevas funciones
- **Layout en dos tabs por panel** — "⚙ Propiedades YAML" y "📝 Cuerpo"
  intercambiables; el editor ocupa el panel completo en su tab
- **Barra de búsqueda en tab Cuerpo** — búsqueda rápida en el texto
  sin salir del editor
- **⟳ Convertir selección a WikiLink** — clic derecho sobre texto
  seleccionado en el editor convierte la selección a `[[texto]]`
- **＋ Propiedad** — botón en la bulk bar para agregar nueva propiedad
  con nombre personalizado vía diálogo
- **Checkbox "En ambos"** — cuando está activo, agregar propiedad la
  crea simultáneamente en los dos paneles
- **Clic derecho en fondo del panel YAML** — menú contextual con opción
  "＋ Agregar nueva propiedad"
## [0.7.0] — Editor unificado + Undo corregido + Nodos mejorado

### Nuevas funciones
- **Sincronizar vista** — checkbox en la barra inferior: al cambiar
  Editar/Markdown en un panel, el otro panel espeja el mismo modo
- **Checkbox "Mostrar YAML"** en el editor de cuerpo — muestra u oculta
  el bloque frontmatter en el mismo editor (reemplaza los modos
  Cuerpo/Fuente separados)
- **Checkbox "Solo palabras completas"** en Conectar Nodos (activo por
  defecto) — cada token se valida individualmente por largo mínimo
- **`EditorToolbar`** (`ui/editor_toolbar.py`) — barra de botones
  declarativa y reutilizable; agregar un botón nuevo es una línea

### Correcciones
- **Ctrl+Z / Deshacer** corregido — el QTextEdit interno ya no maneja
  su propio historial (`setUndoRedoEnabled=False`); todas las operaciones
  (tipeo, propiedades, Conectar Nodos) pasan por `NoteFile`
- **Debounce de 800ms** — mientras el usuario tipea, el modelo se
  actualiza silenciosamente; el punto de undo se registra solo después
  de una pausa, evitando un punto por cada tecla
- **Conectar Nodos** — frases como "de la nota" ya no aparecen: `min_len`
  ahora cuenta caracteres alfanuméricos por token (sin espacios); frases
  que empiezan o terminan con stop-word son rechazadas
- **Layout duplicado** eliminado — el editor de cuerpo ya no está
  envuelto en un QTabWidget adicional; vive directamente bajo el panel
  de propiedades

### Cambios internos
- `NoteFile.set_body_silent()` — actualiza el body sin crear punto de undo
- `NoteFile.checkpoint()` — registra explícitamente un punto de undo
  (llamado por el debounce timer del editor)
- `_extract_phrases()` — validación a nivel de token, rechaza frases
  con stop-words en los extremos
- `_undo()` en `PropsPanel` delega a `BodyEditor.undo()` para mantener
  UI y modelo sincronizados

## [0.6.0] — Refactor modular + motor de nodos
### Nuevas funciones
- **Diccionario de Nodos** (`core/node_dict.py`): persistencia en `data/nodes.json` y `data/blacklist.json`
- Detección de frases **multi-palabra** (2–4 tokens) comunes entre ambos cuerpos
- Lista negra de palabras/frases que nunca se convierten a WikiLink
- Diálogo **📚 Diccionario** para gestionar nodos y lista negra (mover entre listas, limpiar)
- Menú contextual por ítem en la lista de Conectar Nodos: aceptar → dict, ignorar → blacklist
- Botón "💾 Guardar en diccionario" en el panel Conectar Nodos
- Stop-words en español e inglés con toggle "Ignorar conectores"

### Mejoras
- `apply_node_connections` reemplaza frases largas antes que palabras cortas (evita `[[[[Juan]]]] Carlos]]`)
- Resultados de búsqueda agrupados y color-codificados: 🟣 diccionario, 🔵 frases, ⚪ palabras

---

## [0.5.0] — Editor unificado + Buscar y Reemplazar
### Nuevas funciones
- **Modo de vista unificado** en el tab Cuerpo: botones 📝 Cuerpo / 🗒 Fuente / 👁 Markdown (reemplaza tres tabs separados)
- Modo **Fuente**: muestra YAML + cuerpo completo con syntax highlighting
- Modo **Markdown**: render HTML con soporte de tablas, headings, bold, italic, WikiLinks, listas, blockquotes, código
- **¶ Pilcrow**: botón para mostrar/ocultar caracteres invisibles (tabs, espacios, saltos de línea)
- **🔍 Buscar y Reemplazar** (`ui/find_replace_dialog.py`): no-modal, modos Normal / Extendido / Regex, opciones mayúsculas y palabra completa, scope todo el doc o solo selección
- **≡ Líneas**: menú con operaciones — eliminar duplicadas, eliminar duplicadas consecutivas, ordenar A→Z / Z→A (todas o selección)

### Correcciones
- Fix `AttributeError: 'body_edit'` al activar modo Markdown desde BodyEditor
- Fix tablas Markdown no renderizadas (`| col |` → `<table>`)
- Fix `setOpenExternalLinks` en QTextEdit (reemplazado por QTextBrowser)

---

## [0.4.0] — Comparación visual + Fuente + Conectar Nodos
### Nuevas funciones
- **Colores de estado** por fila de propiedad (7 estados): igual 🟢, diferente 🟡, WikiLink-diff 🔵, lista parcial 🟣, solo izquierda 🔴, solo derecha 💙, vacío ⚫
- **Zebra striping**: filas alternadas dentro de cada grupo de estado
- **Tooltip enriquecido**: muestra valor del panel actual Y del panel opuesto al pasar el mouse
- **Clic derecho en toda la fila** abre el menú contextual (no solo el botón ···)
- **🔗 Conectar Nodos**: busca palabras en común entre ambos cuerpos, lista checkeable, convierte a WikiLink en ambos paneles
- **Tab Fuente**: editor de texto plano con syntax highlighting YAML+Markdown, botón Aplicar
- **Clic derecho en cuerpo**: copiar selección al otro panel en 3 posiciones (cursor / principio / final)
- **Barra de búsqueda** en el panel de propiedades: buscar en cuerpo, agregar como propiedad, agregar a tags
- Módulo `core/compare.py` con lógica pura de comparación
- Módulo `ui/highlighter.py` compartido entre Fuente y Cuerpo

### Mejoras
- Botones ✎ y ··· movidos al lado izquierdo de cada fila

---

## [0.3.0] — Refactor modular
### Arquitectura
- Proyecto separado en módulos: `core/` (lógica pura) y `ui/` (widgets)
- `core/yaml_parser.py` — parseo y serialización de frontmatter
- `core/utils.py` — WikiLinks, timestamps, merge de cuerpo
- `core/models.py` — `NoteFile` con historial de undo (hasta 50 pasos)
- `ui/styles.py` — todo el QSS en un solo archivo (paleta Catppuccin Mocha)
- `ui/prop_row.py` — fila de propiedad individual
- `ui/props_panel.py` — panel completo con bulk bar y scroll
- `ui/dialogs.py` — diálogos de cuerpo y plantilla
- `ui/main_window.py` — ventana principal

### Nuevas funciones
- **↩ Deshacer** por panel (hasta 50 pasos)
- **Nuevo archivo** en blanco editable, se guarda solo cuando el usuario decide
- **Checkbox `updated`**: agrega/actualiza la propiedad `updated: YYYY-MM-DDTHH:MM` al guardar
- **Auto-comparar** al abrir el segundo archivo
- **Edición inline** de propiedades (doble clic o botón ✎), soporta renombrar clave y editar valor
- **Resaltado de fila** al abrir el menú ···
- **Acciones en lote** con combo desplegable (mismas opciones que menú ···)
- **Opción "Copiar vacía"** en menú y en lote
- **Eliminar propiedad** desde el menú ··· y en lote

### Correcciones
- Toolbar eliminada (duplicaba botones de los paneles)
- BottomBar compacta (altura fija 42px)

---

## [0.2.0] — Funciones principales
### Nuevas funciones
- Dos paneles verticales con propiedades YAML ordenadas alfabéticamente
- Propiedades sin par marcadas con borde rojo
- Menú contextual ··· con: copiar →/←, agregar como lista, copiar como WikiLink, convertir a WikiLink
- Conversión a WikiLink en lote para propiedades seleccionadas
- Copia bidireccional del cuerpo de la nota con deduplicación de líneas
- Selector inicio/final al copiar cuerpo
- **Guardar como plantilla**: genera `.md` con propiedades seleccionadas (con valor o vacías)
- Tab separado para editar el cuerpo de cada nota
- Barra inferior compacta con acciones globales

---

## [0.1.0] — Versión inicial
- Comparador básico de dos archivos Markdown con frontmatter YAML
- Parseo y serialización de propiedades (strings y listas)
- Apertura y guardado de archivos
- Interfaz PySide6 con tema oscuro

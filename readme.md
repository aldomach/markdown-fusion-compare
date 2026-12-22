# markdown-fusion-compare

Herramienta de escritorio para comparar y fusionar dos notas Markdown de Obsidian. Permite copiar propiedades YAML y contenido de forma bidireccional, con previsualización de cambios antes de guardar.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![PySide6](https://img.shields.io/badge/PySide6-6.x-green) ![Version](https://img.shields.io/badge/version-0.12.0-orange)

<img width="1280" height="700" alt="20260513-165028_python" src="https://github.com/user-attachments/assets/ca5b6fa7-76e3-45d7-9541-29e6c0cb8368" />
<img width="1282" height="732" alt="20260513-165155_python" src="https://github.com/user-attachments/assets/76b9dff7-2724-442f-89a1-6301b0f9f52b" />
<img width="1280" height="700" alt="20260513-165201_python" src="https://github.com/user-attachments/assets/cf2d5901-0b56-4aa9-911e-a636f839885f" />

---

## Características

### Propiedades YAML
- Visualización lado a lado de las propiedades de ambos archivos, ordenadas alfabéticamente para facilitar la comparación visual
- Las propiedades que solo existen en uno de los archivos se resaltan con borde de color
- Por cada propiedad se puede elegir entre:
  - Copiar al otro archivo (lo crea o reemplaza el valor)
  - Completar: copia solo si en el otro archivo no existe o está vacía, nunca pisa contenido
  - Copiar solo si existe vacía: no crea propiedades nuevas
  - Crear vacía si no existe: agrega el nombre sin contenido y no toca las que ya están
  - Agregar como ítem de lista (no reemplaza, suma al array)
  - Copiar convertido a WikiLink (`[[enlace]]`)
  - Convertir a WikiLink en el mismo panel
- **Marcar distintos** (en los dos paneles) marca lo que tiene dato y es distinto en el otro archivo
- **Copiar marcados** (reemplaza) y **Completar** (no pisa contenido) pasan lo marcado al otro panel, sin guardar el archivo
- **Ordenar el otro igual** pone el otro panel en el mismo orden (A → Z o Z → A)
- Conversión por lote: seleccioná múltiples propiedades con checkboxes y convertí todas a WikiLink de una vez

### Cuerpo de la nota
- Pestaña dedicada con editor de texto para cada archivo
- Copia del cuerpo en dirección izquierda→derecha o derecha→izquierda
- Elección de posición: al principio o al final del archivo destino
- Deduplicación automática: no agrega líneas que ya existen en el destino
- Vista previa de las líneas nuevas antes de confirmar

### Edición y flujo de trabajo
- Edición directa en cualquiera de los dos paneles sin necesidad de cerrar la app
- Botón **Volver a comparar** para refrescar la vista después de editar manualmente
- Los cambios se simulan en memoria; no se escribe nada en disco hasta que el usuario haga clic en **Guardar**
- Soporte de argumentos por línea de comandos para abrir los dos archivos directamente al lanzar la app

### Importar relevamientos JSON del inventario
- Abrí el JSON que devuelve `inventario/Recolectar-InventarioPC.ps1` desde cualquiera de los paneles; no uses `indice.json` del recolector SSH para comparar hardware
- Carga cada campo del relevamiento como propiedad del panel, incluidos hostname, CPU, RAM, BIOS, discos e interfaces de red
- Convierte los arreglos de componentes en valores de lista para compararlos y copiarlos como propiedades
- Si el JSON contiene varios equipos, permite elegir cuál importar
- Admite índices con varios registros y también objetos o listas JSON simples
- El JSON se usa como fuente. **Guardar** solicita una ruta Markdown nueva, por lo que no modifica el archivo de relevamiento

### Filtro de propiedades
- Al escribir en el campo de la pestaña **Propiedades YAML** quedan visibles solo las que coinciden en nombre o contenido
- "Todo" y las acciones por lote no tocan lo que el filtro oculta
- Enter o 🔍 buscan el texto en el cuerpo de la nota

### Módulos
- El menú **Módulos** abre cada función extra en su propia ventana, sin ocupar lugar en la principal
- La ventana del módulo no bloquea la principal: podés revisar y marcar propiedades con las dos abiertas
- Para sumar uno, creá `modulos/<nombre>.py` con una clase que herede de `ModuleWindow` y agregala a `MODULES` en `modulos/__init__.py`

### Módulo Inventario de PCs
- **Leer PC** releva equipos Linux o Windows por SSH, o la PC Windows donde corre la app con **Esta PC**
- Entra con la clave del agente SSH (por ejemplo KeePassXC) o con usuario y contraseña; la contraseña no se guarda
- Una PC Linux necesita `python3`. Una PC Windows necesita **OpenSSH Server** instalado e iniciado; si no lo tiene, usá `Recolectar-InventarioPC.ps1` en esa PC y después **Abrir JSON…**
- Si la huella del equipo es nueva o cambió, la muestra y pide confirmación antes de registrarla
- Busca la ficha por MAC en la bóveda o en la carpeta elegida
- **Guardar marcados en la ficha** escribe lo marcado en el panel izquierdo, con confirmación, backup en `inventario/backups-fichas` de la bóveda y registro en incidencias
- Cada lectura por SSH queda en `inventario/historial-mac` de la bóveda
- El **Abrir JSON** del módulo adapta la lectura a las propiedades de la ficha; el **Abrir…** de cada panel carga todos los campos del JSON

### Relevar desde la consola
```bash
python relevar.py 192.168.0.10 192.168.0.11
```
Con `--windows` lee PCs Windows y con `--contrasena` pide la contraseña. Guarda un JSON por PC en el historial de la bóveda elegida en la app (o en `--salida CARPETA`) y no modifica fichas. Abrilo con **Abrir JSON** en Módulos → Inventario de PCs.

### Plantillas
- Guarda un archivo `.md` con el frontmatter YAML en blanco a partir de las propiedades de ambos archivos
- Selección granular de qué propiedades incluir en la plantilla

---

## Requisitos

- Python 3.10 o superior
- PySide6
- paramiko (solo para leer PCs con contraseña)

```
pip install -r requirements.txt
```

---

## Instalación

```bash
git clone https://github.com/aldomach/markdown-fusion-compare.git
cd markdown-fusion-compare
pip install -r requirements.txt
```

---

## Uso

**Interfaz gráfica:**
```bash
python main.py
```

**Abriendo archivos directamente desde la terminal:**
```bash
python main.py nota_a.md nota_b.md
```

También podés iniciar la comparación directamente con el índice JSON y una nota:

```bash
python main.py indice.json nota.md
```

Una vez abierta la app:

1. Usá los botones **Abrir…** o la barra de herramientas para cargar los archivos
2. Navegá por las pestañas **Propiedades YAML** y **Cuerpo** en cada panel
3. Hacé clic en `···` sobre cualquier propiedad para ver las opciones de copia
4. Cuando estés conforme con los cambios, hacé clic en **Guardar** en el panel correspondiente

---

## Estructura del proyecto

```
markdown-fusion-compare/
├── prompts/
│   └── markdown-fusion-compare-0.0.1.md   # Prompt original de generación
├── core/          # Modelo, YAML, comparación e importación de JSON
├── ui/            # Ventana principal y paneles
├── modulos/       # Ventanas que se abren desde el menú Módulos
├── inventario/    # Relevamiento SSH, historial y escritura de fichas
├── CHANGELOG.md
├── main.py        # Punto de entrada
├── README.md
└── requirements.txt
```

---

## Changelog

Ver [CHANGELOG.md](CHANGELOG.md) para el historial de versiones y los prompts asociados a cada cambio.

---

## Licencia

MIT

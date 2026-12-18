"""Barra de inventario: lectura de la PC a la izquierda, ficha a la derecha."""
import json
from pathlib import Path

from PySide6.QtCore import QSettings, QThread, Signal
from PySide6.QtWidgets import (QComboBox, QFileDialog, QFrame, QHBoxLayout, QInputDialog, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QVBoxLayout)

from core.compare import DIFF, EMPTY_DIFF, LEFT_ONLY, WIKI_DIFF, compare_props
from inventario import collect, history, vault

EMPTY = ("", "''", '""', "null", [])


class Reader(QThread):
    done = Signal(dict)
    failed = Signal(str)

    def __init__(self, host, user, parent):
        super().__init__(parent)
        self.host, self.user = host, user

    def run(self):
        try:
            self.done.emit(collect.read_linux(self.host, self.user))
        except Exception as exc:
            self.failed.emit(str(exc))


class InventoryBar(QFrame):
    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self.reading = None
        self.settings = QSettings("aldo", "markdown-fusion-compare")
        self.setObjectName("BottomBar")
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 4, 10, 4)
        first, second = QHBoxLayout(), QHBoxLayout()
        root.addLayout(first)
        root.addLayout(second)

        self.host = QLineEdit(placeholderText="IP o hostname")
        self.host.setMaximumWidth(160)
        self.user = QComboBox(editable=True)
        self.user.addItems(["administrador", "servicio"])
        first.addWidget(self.host)
        first.addWidget(self.user)
        self.read_button = self.button(first, "Leer PC", self.read)
        self.button(first, "Abrir JSON", self.open_json)
        self.button(first, "Otra PC", self.reset)
        first.addStretch()
        self.button(first, "Marcar distintos", self.mark)
        self.button(first, "Aplicar marcados →", self.apply)

        self.button(second, "Bóveda…", self.change_vault)
        self.button(second, "Carpeta de notas…", self.change_folder)
        self.button(second, "Toda la bóveda", self.clear_folder)
        self.button(second, "Ordenar ambos ⇅", self.toggle_sort)
        self.button(second, "Buscar por MAC", self.search)
        self.button(second, "Elegir ficha", self.choose)
        self.where = QLabel()
        self.where.setObjectName("BarLabel")
        second.addWidget(self.where)
        second.addStretch()
        self.update_where()

    def button(self, layout, label, slot):
        button = QPushButton(label)
        button.setObjectName("BodyBtn")
        button.clicked.connect(lambda _=False: slot())
        layout.addWidget(button)
        return button

    def status(self, text):
        self.win.statusBar().showMessage(text)

    def saved_dir(self, key):
        path = self.settings.value(key, "")
        return Path(path) if path and Path(path).is_dir() else None

    def update_where(self):
        root, folder = self.saved_dir("vault"), self.saved_dir("folder")
        self.where.setText(f"Bóveda: {root or 'sin elegir'} · Busca en: {folder or 'toda la bóveda'}")

    def vault_path(self):
        return self.saved_dir("vault") or self.pick_vault()

    def pick_vault(self):
        path = QFileDialog.getExistingDirectory(self, "Carpeta de la bóveda",
                                                self.settings.value("vault", ""))
        if not path:
            return None
        self.settings.setValue("vault", path)
        self.settings.remove("folder")
        self.update_where()
        return Path(path)

    def change_vault(self):
        if self.pick_vault():
            self.research()

    def change_folder(self):
        root = self.vault_path()
        if not root:
            return
        path = QFileDialog.getExistingDirectory(self, "Carpeta donde buscar", str(root))
        if not path:
            return
        if not Path(path).resolve().is_relative_to(root.resolve()):
            return QMessageBox.warning(self, "Carpeta", "La carpeta debe estar dentro de la bóveda.")
        self.settings.setValue("folder", path)
        self.update_where()
        self.research()

    def clear_folder(self):
        self.settings.remove("folder")
        self.update_where()
        self.research()

    def toggle_sort(self):
        mode = "desc" if self.win.left_panel.sort_mode == "asc" else "asc"
        self.win.right_panel.sort_mode = mode
        self.win.left_panel.set_sort(mode)
        self.win.right_panel.set_sort(mode)

    def research(self):
        self.clear_note()
        if self.reading:
            self.search()

    def clear_panel(self, panel):
        panel.note.new_empty()
        panel._sync_ui_from_note()
        panel.save_btn.setEnabled(False)

    def clear_note(self):
        self.clear_panel(self.win.right_panel)
        if self.reading:
            self.show_reading()

    def reset(self):
        self.reading = None
        self.clear_panel(self.win.left_panel)
        self.clear_panel(self.win.right_panel)
        self.host.clear()
        self.host.setFocus()
        self.status("Listo para otra PC.")

    def read(self):
        if not self.vault_path():
            return
        self.status("Consultando por SSH…")
        self.read_button.setEnabled(False)
        reader = Reader(self.host.text().strip(), self.user.currentText().strip(), self)
        reader.done.connect(self.on_reading)
        reader.failed.connect(self.on_error)
        reader.finished.connect(lambda: self.read_button.setEnabled(True))
        reader.start()

    def on_error(self, error):
        self.status("Error de lectura")
        if "Host key verification failed" not in error:
            QMessageBox.critical(self, "No se pudo leer la PC", error)
            return
        host = self.host.text().strip()
        try:
            keys, prints = collect.scan_host_key(host)
            question = (f"La clave de {host} es nueva o cambió (normal al rotar discos).\n\n{prints}"
                        "\n\nVerificá la huella en la PC. ¿Coincide y la registro?")
            if QMessageBox.question(self, "Verificar huella", question) == QMessageBox.Yes:
                collect.trust_host_key(host, keys)
                self.read()
        except Exception as exc:
            QMessageBox.critical(self, "Huella", str(exc))

    def open_json(self):
        path, _ = QFileDialog.getOpenFileName(self, "Lectura", "", "JSON (*.json)")
        if path and self.vault_path():
            try:
                self.on_reading(json.loads(Path(path).read_text(encoding="utf-8-sig")), save=False)
            except Exception as exc:
                QMessageBox.critical(self, "JSON inválido", str(exc))

    def on_reading(self, reading, save=True):
        warnings = []
        if save:
            try:
                _, warnings = history.save(self.vault_path() / "inventario" / "historial-mac", reading)
            except Exception as exc:
                QMessageBox.critical(self, "Historial", str(exc))
                return
        self.reading = reading
        self.research()
        if warnings:
            QMessageBox.warning(self, "Discos", "\n".join(warnings))

    def show_reading(self):
        """Carga la lectura a la izquierda, imitando el formato de la ficha."""
        read = collect.to_props(self.reading)
        props = {**dict.fromkeys(collect.MANUAL_KEYS, ""), **dict.fromkeys(collect.FLAT_KEYS, ""), **read}
        for key, value in self.win.right_panel.note.props.items():
            if key not in props or not isinstance(value, str):
                continue
            plain = value.strip("'\"")
            same_mac = key == "mac" and plain.lower().replace("-", ":") in collect.macs_of(self.reading)
            if plain == props[key] or same_mac or (not props[key] and value in EMPTY):
                props[key] = value
        panel = self.win.left_panel
        panel.note.new_empty()
        panel.note._props = props
        panel._sync_ui_from_note()
        panel.save_btn.setEnabled(False)
        panel.file_loaded.emit("left")

    def search(self):
        if not self.reading:
            return self.status("Primero leé una PC o abrí un JSON.")
        root = self.vault_path()
        if not root:
            return
        matches = vault.find_by_mac(root, collect.macs_of(self.reading), self.saved_dir("folder"))
        if len(matches) == 1:
            return self.load_note(matches[0])
        self.clear_note()
        if not matches:
            return QMessageBox.information(self, "Ficha", "Ninguna ficha tiene esa MAC. "
                                           "Cambiá la carpeta o usá «Elegir ficha».")
        names = [str(p.relative_to(root)) for p in matches]
        name, ok = QInputDialog.getItem(self, "MAC repetida", "Elegí la ficha:", names, 0, False)
        if ok:
            self.load_note(root / name)

    def choose(self):
        root = self.vault_path()
        if root:
            start = self.saved_dir("folder") or root
            path, _ = QFileDialog.getOpenFileName(self, "Ficha", str(start), "Markdown (*.md)")
            if path:
                self.load_note(path)

    def load_note(self, path):
        panel = self.win.right_panel
        panel._load_file(str(path))
        if self.reading:
            self.show_reading()
        self.status(f"Ficha: {path}")

    def mark(self):
        reading = self.win.left_panel.note.props
        status = compare_props(reading, self.win.right_panel.note.props)
        for key, box in self.win.left_panel.row_checks.items():
            changed = status.get(key) in (DIFF, EMPTY_DIFF, LEFT_ONLY, WIKI_DIFF)
            box.setChecked(changed and reading[key] not in EMPTY)

    def apply(self):
        source, target = self.win.left_panel, self.win.right_panel
        root = self.vault_path()
        if not self.reading or not target.note.filepath or not root:
            return self.status("Falta la lectura o la ficha.")
        note = Path(target.note.filepath)
        if not note.resolve().is_relative_to(root.resolve()):
            return QMessageBox.warning(self, "Ficha", "La ficha está fuera de la bóveda.")
        if target.note.dirty:
            return QMessageBox.warning(self, "Ficha", "La ficha tiene cambios sin guardar: "
                                       "guardala con «Guardar» antes de aplicar.")
        props = source.note.props
        keys = source._selected_keys()
        # Se compara contra el archivo en disco, no contra ediciones en pantalla
        disk = type(target.note)()
        disk.load(str(note))
        changes = {k: props[k] for k in keys if props[k] not in EMPTY and props[k] != disk.props.get(k)}
        if not changes:
            return self.status("No hay cambios marcados.")
        summary = "\n".join(f"{k}: {disk.props.get(k, '(vacío)')} → {v}" for k, v in changes.items())
        if note not in vault.find_by_mac(root, collect.macs_of(self.reading)):
            summary = "ATENCIÓN: la MAC de esta ficha no coincide con la PC leída.\n\n" + summary
        if QMessageBox.question(self, note.name, summary) != QMessageBox.Yes:
            return
        try:
            vault.apply(root, note, changes)
        except Exception as exc:
            return QMessageBox.critical(self, "No se pudo actualizar", str(exc))
        self.load_note(note)
        self.status(f"Actualizada: {note.name} (backup en inventario/backups-fichas)")

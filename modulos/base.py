"""Base de los módulos: ventana aparte que trabaja sobre los dos paneles de la app."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class ModuleWindow(QWidget):
    title = ""   # texto del menú y de la ventana

    def __init__(self, window):
        # Con padre y Qt.Window: queda por encima de la ventana principal sin
        # bloquearla, y se cierra con ella.
        super().__init__(window, Qt.Window)
        self.win = window
        self.setWindowTitle(self.title)
        self.content = QVBoxLayout()
        self.message = QLabel()
        self.message.setObjectName("BarLabel")
        self.message.setWordWrap(True)
        root = QVBoxLayout(self)
        root.addLayout(self.content)
        root.addStretch()
        root.addWidget(self.message)
        self.build()

    def build(self):
        """Cada módulo arma acá sus controles, dentro de self.content."""
        raise NotImplementedError

    def section(self, label):
        """Agrega un título y devuelve la fila donde poner los controles."""
        heading = QLabel(label)
        heading.setObjectName("PanelTitle")
        row = QHBoxLayout()
        self.content.addWidget(heading)
        self.content.addLayout(row)
        return row

    def button(self, layout, label, slot, tooltip=""):
        button = QPushButton(label)
        button.setToolTip(tooltip)
        button.setObjectName("BodyBtn")
        button.clicked.connect(lambda _=False: slot())
        layout.addWidget(button)
        return button

    def status(self, text):
        self.message.setText(text)
        self.win.statusBar().showMessage(text)

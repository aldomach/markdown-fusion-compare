"""
main.py
Entry point for Obsidian Markdown Comparator.
Usage:
    python main.py
    python main.py nota1.md nota2.md
    python main.py indice.json nota.md
"""

import sys
import os

from PySide6.QtWidgets import QApplication

from ui.styles import STYLESHEET
from ui.main_window import MainWindow

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    # Keep file paths out of Qt's own option parser; they are handled below.
    app = QApplication([sys.argv[0]])
    app.setApplicationName("Obsidian Markdown Comparator")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)

    window = MainWindow()
    window.show()

    # Optional: load files from CLI arguments
    args = sys.argv[1:]
    if len(args) >= 1 and os.path.isfile(args[0]):
        window.left_panel._load_path(args[0])
    if len(args) >= 2 and os.path.isfile(args[1]):
        window.right_panel._load_path(args[1])

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

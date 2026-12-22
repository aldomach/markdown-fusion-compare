"""Módulos de la app: cada uno es una ventana propia que se abre desde el menú Módulos.

Para agregar uno: crear modulos/<nombre>.py con una clase que herede de
ModuleWindow (ver modulos/base.py) y sumarla a MODULES.
"""
from modulos.inventario import InventoryWindow

MODULES = [InventoryWindow]

"""Pone la raíz del proyecto en sys.path para que los tests importen
los paquetes (language, catalog, ...) con imports absolutos."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

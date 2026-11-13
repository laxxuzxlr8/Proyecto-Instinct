"""Error de carga de un archivo del mundo, con su archivo y su línea."""


class LoadError(Exception):
    def __init__(self, filename, line, message):
        self.filename = filename
        self.line = line                 # entero (base 1) o None para el archivo completo
        self.message = message
        donde = filename if line is None else f"{filename}:{line}"
        super().__init__(f"{donde}: {message}")

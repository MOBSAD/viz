import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from .janela import Janela


def main():
    app = QApplication(sys.argv)
    janela = Janela()

    if len(sys.argv) > 1:
        alvo = Path(sys.argv[1]).expanduser().resolve()
        if alvo.is_dir():
            janela.abrir_pasta(alvo)
        elif alvo.is_file():
            janela.abrir_pasta(alvo.parent, selecionar=alvo)
        else:
            print(f"Caminho não encontrado: {alvo}", file=sys.stderr)
            sys.exit(1)
    elif not janela.escolher_pasta():
        sys.exit(0)

    janela.show()
    sys.exit(app.exec())

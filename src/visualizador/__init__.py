import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QLabel, QFileDialog

EXTENSOES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}


class Visualizador(QLabel):
    def __init__(self, caminho: Path):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(400, 300)

        self.pasta = caminho.parent
        self.imagens = sorted(
            p for p in self.pasta.iterdir() if p.suffix.lower() in EXTENSOES
        )
        self.indice = self.imagens.index(
            caminho) if caminho in self.imagens else 0

        QShortcut(QKeySequence("L"), self, self.proxima)
        QShortcut(QKeySequence("H"), self, self.anterior)
        QShortcut(QKeySequence("Right"), self, self.proxima)
        QShortcut(QKeySequence("Left"), self, self.anterior)
        QShortcut(QKeySequence("Q"), self, self.close)

        self.mostrar()

    def mostrar(self):
        if not self.imagens:
            self.setText("Nenhuma imagem encontrada")
            return
        caminho = self.imagens[self.indice]
        pixmap = QPixmap(str(caminho))
        self.setPixmap(
            pixmap.scaled(self.size(), Qt.KeepAspectRatio,
                          Qt.SmoothTransformation)
        )
        self.setWindowTitle(
            f"{caminho.name} ({self.indice + 1}/{len(self.imagens)})")

    def proxima(self):
        self.indice = (self.indice + 1) % len(self.imagens)
        self.mostrar()

    def anterior(self):
        self.indice = (self.indice - 1) % len(self.imagens)
        self.mostrar()

    def resizeEvent(self, event):
        self.mostrar()
        super().resizeEvent(event)


def main():
    app = QApplication(sys.argv)

    if len(sys.argv) > 1:
        caminho = Path(sys.argv[1]).resolve()
    else:
        arquivo, _ = QFileDialog.getOpenFileName(
            None, "Abrir imagem", str(Path.home()),
            "Imagens (*.png *.jpg *.jpeg *.gif *.bmp *.webp)",
        )
        if not arquivo:
            return
        caminho = Path(arquivo)

    janela = Visualizador(caminho)
    janela.show()
    sys.exit(app.exec())

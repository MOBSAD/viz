from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QImageReader, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
)


class VisorImagem(QGraphicsView):
    """Área da imagem: zoom com a roda, arrastar para mover, girar."""

    def __init__(self):
        super().__init__()
        self.cena = QGraphicsScene(self)
        self.setScene(self.cena)
        self.item = QGraphicsPixmapItem()
        self.item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self.cena.addItem(self.item)

        self.ajustado = True
        self.angulo = 0

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setBackgroundBrush(QBrush(QColor("#1e1e1e")))
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    def mostrar(self, caminho: Path):
        leitor = QImageReader(str(caminho))
        leitor.setAutoTransform(True)  # respeita a rotação do EXIF
        imagem = leitor.read()
        self.resetTransform()
        self.angulo = 0
        if imagem.isNull():
            self.limpar()
            return None
        pixmap = QPixmap.fromImage(imagem)
        self.item.setPixmap(pixmap)
        self.cena.setSceneRect(self.item.boundingRect())
        self.ajustar()
        return pixmap.size()

    def limpar(self):
        self.item.setPixmap(QPixmap())

    def ajustar(self):
        self.ajustado = True
        if not self.item.pixmap().isNull():
            self.fitInView(self.item, Qt.AspectRatioMode.KeepAspectRatio)

    def tamanho_real(self):
        self.ajustado = False
        self.resetTransform()
        self.rotate(self.angulo)

    def alternar(self):
        if self.ajustado:
            self.tamanho_real()
        else:
            self.ajustar()

    def zoom(self, fator: float):
        self.ajustado = False
        self.scale(fator, fator)

    def girar(self):
        self.angulo = (self.angulo + 90) % 360
        self.rotate(90)
        if self.ajustado:
            self.ajustar()

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        if self.ajustado:
            self.ajustar()

    def wheelEvent(self, evento):
        self.zoom(1.15 if evento.angleDelta().y() > 0 else 1 / 1.15)

    def mouseDoubleClickEvent(self, evento):
        self.alternar()
        super().mouseDoubleClickEvent(evento)

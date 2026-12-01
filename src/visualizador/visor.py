from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QImageReader, QMovie, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
)


class VisorImagem(QGraphicsView):
    """Área da imagem: zoom com a roda, arrastar para mover, girar e animações."""

    # (imagem é animada, animação está pausada)
    animacao_mudou = Signal(bool, bool)

    def __init__(self):
        super().__init__()
        self.cena = QGraphicsScene(self)
        self.setScene(self.cena)
        self.item = QGraphicsPixmapItem()
        self.item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self.cena.addItem(self.item)

        self.ajustado = True
        self.angulo = 0
        self.filme: QMovie | None = None

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setBackgroundBrush(QBrush(QColor("#1e1e1e")))
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    def mostrar(self, caminho: Path):
        self._parar_filme()
        leitor = QImageReader(str(caminho))
        leitor.setAutoTransform(True)  # respeita a rotação do EXIF

        if leitor.supportsAnimation() and leitor.imageCount() > 1:
            filme = QMovie(str(caminho))
            if filme.isValid():
                filme.jumpToFrame(0)
                pixmap = filme.currentPixmap()
                if not pixmap.isNull():
                    self.filme = filme
                    self._exibir(pixmap)
                    filme.frameChanged.connect(self._novo_quadro)
                    filme.start()
                    self.animacao_mudou.emit(True, False)
                    return pixmap.size()

        imagem = leitor.read()
        if imagem.isNull():
            self.limpar()
            return None
        pixmap = QPixmap.fromImage(imagem)
        self._exibir(pixmap)
        return pixmap.size()

    def _exibir(self, pixmap: QPixmap):
        self.resetTransform()
        self.angulo = 0
        self.item.setPixmap(pixmap)
        self.cena.setSceneRect(self.item.boundingRect())
        self.ajustar()

    def _novo_quadro(self):
        if self.filme is not None:
            self.item.setPixmap(self.filme.currentPixmap())

    def _parar_filme(self):
        if self.filme is not None:
            self.filme.stop()
            self.filme.deleteLater()
            self.filme = None
        self.animacao_mudou.emit(False, False)

    def alternar_animacao(self):
        if self.filme is None:
            return
        pausar = self.filme.state() == QMovie.MovieState.Running
        self.filme.setPaused(pausar)
        self.animacao_mudou.emit(True, pausar)

    def limpar(self):
        self._parar_filme()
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

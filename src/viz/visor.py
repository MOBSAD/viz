from pathlib import Path

from PySide6.QtCore import QSizeF, Qt, QUrl, Signal
from PySide6.QtGui import QBrush, QColor, QImageReader, QMovie, QPainter, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
)

EXTENSOES_VIDEO = frozenset({".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v"})


class VisorImagem(QGraphicsView):
    """Área da imagem: zoom com a roda, arrastar para mover, girar, animações e vídeos."""

    # (imagem é animada, animação está pausada)
    animacao_mudou = Signal(bool, bool)
    # resolução do vídeo, conhecida só depois que ele começa a carregar
    video_carregado = Signal(QSizeF)
    video_falhou = Signal(str)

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

        # o player só é criado no primeiro vídeo, para não pesar na abertura
        self.player: QMediaPlayer | None = None
        self.audio: QAudioOutput | None = None
        self.item_video: QGraphicsVideoItem | None = None
        self.video_ativo = False
        self.mudo = False

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setBackgroundBrush(QBrush(QColor("#1e1e1e")))
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    def mostrar(self, caminho: Path):
        self._parar_video()
        self._parar_filme()
        if caminho.suffix.lower() in EXTENSOES_VIDEO:
            return self._mostrar_video(caminho)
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

    # ---------- vídeo ----------
    def _criar_player(self):
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.audio.setMuted(self.mudo)
        self.item_video = QGraphicsVideoItem()
        self.cena.addItem(self.item_video)
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.item_video)
        self.player.setLoops(QMediaPlayer.Loops.Infinite)
        self.item_video.nativeSizeChanged.connect(self._ajustar_video)
        self.player.playbackStateChanged.connect(self._estado_video)
        self.player.errorOccurred.connect(self._erro_video)

    def _mostrar_video(self, caminho: Path):
        if self.player is None:
            self._criar_player()
        self.resetTransform()
        self.angulo = 0
        self.ajustado = True
        self.video_ativo = True
        self.item.setPixmap(QPixmap())
        self.item.hide()
        self.item_video.show()
        self.player.setSource(QUrl.fromLocalFile(str(caminho)))
        self.player.play()
        self.animacao_mudou.emit(True, False)
        return QSizeF()  # o tamanho real chega pelo sinal video_carregado

    def _ajustar_video(self, tamanho: QSizeF):
        if not self.video_ativo or tamanho.isEmpty():
            return
        self.item_video.setSize(tamanho)
        self.cena.setSceneRect(self.item_video.boundingRect())
        if self.ajustado:
            self.ajustar()
        self.video_carregado.emit(tamanho)

    def _estado_video(self, estado):
        if self.video_ativo:
            tocando = estado == QMediaPlayer.PlaybackState.PlayingState
            self.animacao_mudou.emit(True, not tocando)

    def _erro_video(self, _erro, mensagem: str):
        if self.video_ativo:
            self.video_falhou.emit(mensagem)

    def _parar_video(self):
        if not self.video_ativo:
            return
        self.video_ativo = False
        self.player.stop()
        self.player.setSource(QUrl())  # libera o arquivo
        self.item_video.hide()
        self.item.show()

    def alternar_mudo(self):
        self.mudo = not self.mudo
        if self.audio is not None:
            self.audio.setMuted(self.mudo)
        return self.mudo

    def avancar(self, ms: int):
        if self.video_ativo:
            destino = self.player.position() + ms
            self.player.setPosition(max(0, min(destino, self.player.duration())))

    def quadro_atual(self) -> QPixmap:
        """O que está na tela agora: a imagem ou o quadro atual do vídeo."""
        if not self.video_ativo:
            return self.item.pixmap()
        imagem = self.item_video.videoSink().videoFrame().toImage()
        return QPixmap.fromImage(imagem)

    def _item_atual(self):
        return self.item_video if self.video_ativo else self.item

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
        if self.video_ativo:
            if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
                self.player.pause()
            else:
                self.player.play()
            return
        if self.filme is None:
            return
        pausar = self.filme.state() == QMovie.MovieState.Running
        self.filme.setPaused(pausar)
        self.animacao_mudou.emit(True, pausar)

    def limpar(self):
        self._parar_video()
        self._parar_filme()
        self.item.setPixmap(QPixmap())

    def ajustar(self):
        self.ajustado = True
        item = self._item_atual()
        if not item.boundingRect().isEmpty():
            self.fitInView(item, Qt.AspectRatioMode.KeepAspectRatio)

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

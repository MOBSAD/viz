import sys
from pathlib import Path

from PySide6.QtCore import QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QImageReader,
    QKeySequence,
    QPainter,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

TAMANHO_MINIATURA = 64


def tamanho_humano(n: float) -> str:
    for unidade in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f} {unidade}" if unidade == "B" else f"{n:.1f} {unidade}"
        n /= 1024
    return f"{n:.1f} GB"


class VisorImagem(QGraphicsView):
    """Área da imagem: zoom com a roda, arrastar para mover, girar."""

    def __init__(self):
        super().__init__()
        self.cena = QGraphicsScene(self)
        self.setScene(self.cena)
        self.item = QGraphicsPixmapItem()
        self.item.setTransformationMode(
            Qt.TransformationMode.SmoothTransformation)
        self.cena.addItem(self.item)

        self.ajustado = True
        self.angulo = 0

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setBackgroundBrush(QBrush(QColor("#1e1e1e")))
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse)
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


class Janela(QMainWindow):
    def __init__(self):
        super().__init__()
        self.resize(1100, 700)
        self.pasta: Path | None = None
        self.geracao = 0  # cancela o carregamento de miniaturas ao trocar de pasta
        self.extensoes = {
            "." + bytes(f).decode().lower()
            for f in QImageReader.supportedImageFormats()
        }

        self.filtro = QLineEdit()
        self.filtro.setPlaceholderText("Filtrar por nome  ( / )")
        self.filtro.setClearButtonEnabled(True)
        self.filtro.textChanged.connect(self.aplicar_filtro)
        self.filtro.returnPressed.connect(lambda: self.lista.setFocus())

        self.lista = QListWidget()
        self.lista.setIconSize(QSize(TAMANHO_MINIATURA, TAMANHO_MINIATURA))
        self.lista.setUniformItemSizes(True)
        self.lista.currentItemChanged.connect(self.ao_mudar_item)

        self.painel = QWidget()
        layout = QVBoxLayout(self.painel)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.filtro)
        layout.addWidget(self.lista)

        self.visor = VisorImagem()

        divisor = QSplitter()
        divisor.addWidget(self.painel)
        divisor.addWidget(self.visor)
        divisor.setStretchFactor(0, 0)
        divisor.setStretchFactor(1, 1)
        divisor.setSizes([300, 800])
        self.setCentralWidget(divisor)

        self.statusBar()
        self._criar_atalhos()

    # ---------- atalhos ----------
    def _criar_atalhos(self):
        mapa = {
            "J": lambda: self.mover(1),
            "L": lambda: self.mover(1),
            "Right": lambda: self.mover(1),
            "K": lambda: self.mover(-1),
            "H": lambda: self.mover(-1),
            "Left": lambda: self.mover(-1),
            "G, G": self.primeira,
            "Shift+G": self.ultima,
            "+": lambda: self.visor.zoom(1.25),
            "=": lambda: self.visor.zoom(1.25),
            "-": lambda: self.visor.zoom(0.8),
            "0": self.visor.ajustar,
            "1": self.visor.tamanho_real,
            "R": self.visor.girar,
            "F": self.alternar_tela_cheia,
            "F11": self.alternar_tela_cheia,
            "B": self.alternar_lista,
            "/": self.focar_filtro,
            "Escape": self.escape,
            "O": self.escolher_pasta,
            "Ctrl+O": self.escolher_pasta,
            "Q": self.close,
        }
        for tecla, acao in mapa.items():
            atalho = QShortcut(QKeySequence(tecla), self)
            atalho.activated.connect(acao)

    def escape(self):
        if self.filtro.hasFocus():
            self.lista.setFocus()
        elif self.isFullScreen():
            self.alternar_tela_cheia()

    def alternar_tela_cheia(self):
        if self.isFullScreen():
            self.showNormal()
            self.painel.show()
            self.statusBar().show()
        else:
            self.showFullScreen()
            self.painel.hide()
            self.statusBar().hide()

    def alternar_lista(self):
        self.painel.setVisible(not self.painel.isVisible())

    def focar_filtro(self):
        self.painel.show()
        self.filtro.setFocus()
        self.filtro.selectAll()

    # ---------- navegação ----------
    def _visiveis(self):
        return [
            i for i in range(self.lista.count()) if not self.lista.item(i).isHidden()
        ]

    def mover(self, delta: int):
        linhas = self._visiveis()
        if not linhas:
            return
        atual = self.lista.currentRow()
        pos = linhas.index(
            atual) if atual in linhas else (-1 if delta > 0 else 0)
        self.lista.setCurrentRow(linhas[(pos + delta) % len(linhas)])

    def primeira(self):
        linhas = self._visiveis()
        if linhas:
            self.lista.setCurrentRow(linhas[0])

    def ultima(self):
        linhas = self._visiveis()
        if linhas:
            self.lista.setCurrentRow(linhas[-1])

    def aplicar_filtro(self, texto: str):
        texto = texto.lower().strip()
        for i in range(self.lista.count()):
            item = self.lista.item(i)
            item.setHidden(texto not in item.text().lower())
        atual = self.lista.currentItem()
        if atual is None or atual.isHidden():
            linhas = self._visiveis()
            self.lista.setCurrentRow(linhas[0] if linhas else -1)

    # ---------- pasta e imagens ----------
    def escolher_pasta(self) -> bool:
        inicio = (
            str(self.pasta)
            if self.pasta
            else QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.PicturesLocation
            )
        )
        escolhida = QFileDialog.getExistingDirectory(
            self, "Escolha a pasta com as imagens", inicio
        )
        if not escolhida:
            return False
        return self.abrir_pasta(Path(escolhida))

    def abrir_pasta(self, pasta: Path, selecionar: Path | None = None) -> bool:
        try:
            imagens = sorted(
                (
                    p
                    for p in pasta.iterdir()
                    if p.is_file() and p.suffix.lower() in self.extensoes
                ),
                key=lambda p: p.name.lower(),
            )
        except OSError as erro:
            QMessageBox.warning(
                self, "Erro", f"Não foi possível ler a pasta:\n{erro}")
            return False

        self.pasta = pasta
        self.geracao += 1
        self.filtro.blockSignals(True)
        self.filtro.clear()
        self.filtro.blockSignals(False)
        self.lista.clear()
        self.setWindowTitle(f"Visualizador — {pasta}")

        if not imagens:
            self.visor.limpar()
            self.statusBar().showMessage(
                "Nenhuma imagem nesta pasta (O para escolher outra)"
            )
            return True

        linha = 0
        for i, caminho in enumerate(imagens):
            item = QListWidgetItem(caminho.name)
            item.setData(Qt.ItemDataRole.UserRole, str(caminho))
            item.setToolTip(caminho.name)
            self.lista.addItem(item)
            if selecionar is not None and caminho == selecionar:
                linha = i

        self.lista.setCurrentRow(linha)
        self.lista.setFocus()
        QTimer.singleShot(0, lambda g=self.geracao: self._miniaturas(0, g))
        return True

    def _miniaturas(self, i: int, geracao: int):
        """Carrega uma miniatura por vez, sem travar a interface."""
        if geracao != self.geracao or i >= self.lista.count():
            return
        item = self.lista.item(i)
        leitor = QImageReader(item.data(Qt.ItemDataRole.UserRole))
        leitor.setAutoTransform(True)
        tam = leitor.size()
        if tam.isValid():
            tam.scale(
                TAMANHO_MINIATURA,
                TAMANHO_MINIATURA,
                Qt.AspectRatioMode.KeepAspectRatio,
            )
            leitor.setScaledSize(tam)
        imagem = leitor.read()
        if not imagem.isNull():
            item.setIcon(QIcon(QPixmap.fromImage(imagem)))
        QTimer.singleShot(0, lambda: self._miniaturas(i + 1, geracao))

    def ao_mudar_item(self, atual, anterior):
        if atual is None:
            self.visor.limpar()
            return
        caminho = Path(atual.data(Qt.ItemDataRole.UserRole))
        tamanho = self.visor.mostrar(caminho)
        if tamanho is None:
            msg = f"Não foi possível abrir {caminho.name}"
        else:
            pos = self.lista.row(atual) + 1
            total = self.lista.count()
            msg = (
                f"{pos}/{total} · {caminho.name} · "
                f"{tamanho.width()}×{tamanho.height()} · "
                f"{tamanho_humano(caminho.stat().st_size)}"
            )
        self.statusBar().showMessage(msg)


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

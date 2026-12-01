from pathlib import Path

from PySide6.QtCore import QSettings, QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QIcon, QImageReader, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .visor import VisorImagem

TAMANHO_MINIATURA = 64
ORDENS = ("nome", "data", "tamanho")


def tamanho_humano(n: float) -> str:
    for unidade in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f} {unidade}" if unidade == "B" else f"{n:.1f} {unidade}"
        n /= 1024
    return f"{n:.1f} GB"


class Janela(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = QSettings("MOBSAD", "visualizador")
        geometria = self.config.value("geometria")
        if geometria:
            self.restoreGeometry(geometria)
        else:
            self.resize(1100, 700)
        self.pasta: Path | None = None
        ordem = self.config.value("ordem", "nome")
        self.ordem = ordem if ordem in ORDENS else "nome"
        self.invertido = self.config.value("invertido", False, type=bool)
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

        self.seletor_ordem = QComboBox()
        self.seletor_ordem.addItems([o.capitalize() for o in ORDENS])
        self.seletor_ordem.setCurrentIndex(ORDENS.index(self.ordem))
        self.seletor_ordem.setToolTip("Ordenar por  ( s )")
        self.seletor_ordem.activated.connect(self.ao_escolher_ordem)

        self.botao_inverter = QToolButton()
        self.botao_inverter.setToolTip("Inverter ordem  ( Shift+S )")
        self.botao_inverter.clicked.connect(self.inverter_ordem)
        self._atualizar_botao_ordem()

        barra_ordem = QHBoxLayout()
        barra_ordem.addWidget(self.seletor_ordem, 1)
        barra_ordem.addWidget(self.botao_inverter)

        self.painel = QWidget()
        layout = QVBoxLayout(self.painel)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.filtro)
        layout.addLayout(barra_ordem)
        layout.addWidget(self.lista)

        self.visor = VisorImagem()

        divisor = QSplitter()
        divisor.addWidget(self.painel)
        divisor.addWidget(self.visor)
        divisor.setStretchFactor(0, 0)
        divisor.setStretchFactor(1, 1)
        divisor.setSizes([300, 800])
        self.setCentralWidget(divisor)

        self.botao_animacao = QToolButton()
        self.botao_animacao.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.botao_animacao.setToolTip("Pausar/reproduzir animação  ( Espaço )")
        self.botao_animacao.clicked.connect(self.visor.alternar_animacao)
        self.botao_animacao.hide()
        self.visor.animacao_mudou.connect(self.ao_animacao_mudou)

        self.statusBar().addPermanentWidget(self.botao_animacao)
        self._criar_atalhos()

    def closeEvent(self, evento):
        if not self.isFullScreen():
            self.config.setValue("geometria", self.saveGeometry())
        super().closeEvent(evento)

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
            "S": self.alternar_ordem,
            "Shift+S": self.inverter_ordem,
            "Space": self.visor.alternar_animacao,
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

    def ao_animacao_mudou(self, animado: bool, pausado: bool):
        self.botao_animacao.setVisible(animado)
        self.botao_animacao.setText("▶ Reproduzir" if pausado else "⏸ Pausar")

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

    # ---------- ordenação ----------
    def _chave(self, caminho: Path):
        if self.ordem == "data":
            return caminho.stat().st_mtime
        if self.ordem == "tamanho":
            return caminho.stat().st_size
        return caminho.name.lower()

    def alternar_ordem(self):
        indice = (ORDENS.index(self.ordem) + 1) % len(ORDENS)
        self.ordem = ORDENS[indice]
        self._reordenar()

    def ao_escolher_ordem(self, indice: int):
        self.ordem = ORDENS[indice]
        self._reordenar()

    def inverter_ordem(self):
        self.invertido = not self.invertido
        self._reordenar()

    def _atualizar_botao_ordem(self):
        self.botao_inverter.setText("↓" if self.invertido else "↑")

    def _reordenar(self):
        self.seletor_ordem.setCurrentIndex(ORDENS.index(self.ordem))
        self._atualizar_botao_ordem()
        self.config.setValue("ordem", self.ordem)
        self.config.setValue("invertido", self.invertido)
        if self.pasta is None:
            return
        atual = self.lista.currentItem()
        selecionar = Path(atual.data(Qt.ItemDataRole.UserRole)) if atual else None
        self.abrir_pasta(self.pasta, selecionar)
        seta = "↓" if self.invertido else "↑"
        self.statusBar().showMessage(f"Ordenado por {self.ordem} {seta}")

    # ---------- pasta e imagens ----------
    def escolher_pasta(self) -> bool:
        inicio = str(
            self.pasta
            or self.config.value("ultima_pasta", "")
            or QStandardPaths.writableLocation(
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
                key=self._chave,
                reverse=self.invertido,
            )
        except OSError as erro:
            QMessageBox.warning(
                self, "Erro", f"Não foi possível ler a pasta:\n{erro}")
            return False

        self.pasta = pasta
        self.config.setValue("ultima_pasta", str(pasta))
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

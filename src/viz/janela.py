from pathlib import Path

from PySide6.QtCore import (
    QFileSystemWatcher,
    QSettings,
    QSize,
    QSizeF,
    QStandardPaths,
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QIcon,
    QImageReader,
    QKeySequence,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QSlider,
    QSplitter,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from send2trash import send2trash

from .visor import EXTENSOES_VIDEO, VisorImagem

TAMANHO_MINIATURA = 64
ORDENS = ("nome", "data", "tamanho")

TEXTO_ATALHOS = """
<h3>Atalhos de teclado</h3>
<table cellpadding="3">
<tr><td><b>Ctrl+O</b></td><td>Abrir pasta</td></tr>
<tr><td><b>← / →</b></td><td>Imagem anterior / próxima</td></tr>
<tr><td><b>Home / End</b></td><td>Primeira / última imagem</td></tr>
<tr><td><b>Ctrl+F</b></td><td>Filtrar por nome</td></tr>
<tr><td><b>Ctrl++ / Ctrl+-</b></td><td>Aumentar / diminuir zoom</td></tr>
<tr><td><b>Ctrl+0</b></td><td>Ajustar à janela</td></tr>
<tr><td><b>Ctrl+1</b></td><td>Tamanho real</td></tr>
<tr><td><b>Ctrl+R</b></td><td>Girar 90°</td></tr>
<tr><td><b>Espaço</b></td><td>Pausar/reproduzir vídeo ou animação</td></tr>
<tr><td><b>Shift+← / →</b></td><td>Voltar / avançar 5 s no vídeo</td></tr>
<tr><td><b>M</b></td><td>Ligar/desligar o som</td></tr>
<tr><td><b>Ctrl+B</b></td><td>Mostrar/ocultar a lista</td></tr>
<tr><td><b>F11</b></td><td>Tela cheia (Esc sai)</td></tr>
<tr><td><b>Ctrl+C</b></td><td>Copiar imagem</td></tr>
<tr><td><b>Ctrl+Shift+C</b></td><td>Copiar caminho do arquivo</td></tr>
<tr><td><b>Delete</b></td><td>Mover para a lixeira</td></tr>
<tr><td><b>Ctrl+Q</b></td><td>Sair</td></tr>
</table>
<h3>Modo vi (opcional)</h3>
<p>Ative em <i>Ajuda → Atalhos estilo vi</i>.</p>
<table cellpadding="3">
<tr><td><b>j / l &nbsp; k / h</b></td><td>Próxima / anterior</td></tr>
<tr><td><b>gg / G</b></td><td>Primeira / última</td></tr>
<tr><td><b>/</b></td><td>Filtrar</td></tr>
<tr><td><b>o</b></td><td>Abrir pasta</td></tr>
<tr><td><b>s / S</b></td><td>Alternar / inverter ordenação</td></tr>
<tr><td><b>+ - 0 1 r</b></td><td>Zoom, ajustar, tamanho real, girar</td></tr>
<tr><td><b>f / b</b></td><td>Tela cheia / lista</td></tr>
<tr><td><b>y / Y</b></td><td>Copiar caminho / imagem</td></tr>
<tr><td><b>dd</b></td><td>Mover para a lixeira</td></tr>
<tr><td><b>q</b></td><td>Sair</td></tr>
</table>
"""


def tempo_humano(ms: int) -> str:
    minutos, segundos = divmod(ms // 1000, 60)
    horas, minutos = divmod(minutos, 60)
    if horas:
        return f"{horas}:{minutos:02d}:{segundos:02d}"
    return f"{minutos}:{segundos:02d}"


def tamanho_humano(n: float) -> str:
    for unidade in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f} {unidade}" if unidade == "B" else f"{n:.1f} {unidade}"
        n /= 1024
    return f"{n:.1f} GB"


class Janela(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = QSettings("MOBSAD", "viz")
        geometria = self.config.value("geometria")
        if geometria:
            self.restoreGeometry(geometria)
        else:
            self.resize(1100, 700)
        self.pasta: Path | None = None
        ordem = self.config.value("ordem", "nome")
        self.ordem = ordem if ordem in ORDENS else "nome"
        self.invertido = self.config.value("invertido", False, type=bool)
        self.modo_vi = self.config.value("modo_vi", False, type=bool)
        self.geracao = 0  # cancela o carregamento de miniaturas ao trocar de pasta
        self.extensoes = {
            "." + bytes(f).decode().lower()
            for f in QImageReader.supportedImageFormats()
        } | EXTENSOES_VIDEO

        self.filtro = QLineEdit()
        self.filtro.setPlaceholderText("Filtrar por nome  (Ctrl+F)")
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
        self.seletor_ordem.setToolTip("Ordenar por")
        self.seletor_ordem.activated.connect(lambda i: self.definir_ordem(ORDENS[i]))

        self.botao_inverter = QToolButton()
        self.botao_inverter.setToolTip("Inverter a ordem")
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
        self.visor.mudo = self.config.value("mudo", False, type=bool)

        divisor = QSplitter()
        divisor.addWidget(self.painel)
        divisor.addWidget(self.visor)
        divisor.setStretchFactor(0, 0)
        divisor.setStretchFactor(1, 1)
        divisor.setSizes([300, 800])
        self.setCentralWidget(divisor)

        self.botao_animacao = QToolButton()
        self.botao_animacao.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.botao_animacao.setToolTip("Pausar/reproduzir animação  (Espaço)")
        self.botao_animacao.clicked.connect(self.visor.alternar_animacao)
        self.botao_animacao.hide()
        self.visor.animacao_mudou.connect(self.ao_animacao_mudou)

        self.statusBar().addPermanentWidget(self.botao_animacao)
        self._criar_controles_video()
        self.visor.video_carregado.connect(self.ao_carregar_video)
        self.visor.video_falhou.connect(self.ao_falhar_video)

        # só a janela aceita soltar arquivos; os filhos repassam o evento
        for widget in (
            self.visor,
            self.visor.viewport(),
            self.lista,
            self.lista.viewport(),
            self.filtro,
        ):
            widget.setAcceptDrops(False)
        self.setAcceptDrops(True)

        # observa a pasta aberta e atualiza a lista quando algo muda
        self.vigia = QFileSystemWatcher(self)
        self.timer_atualizar = QTimer(self)
        self.timer_atualizar.setSingleShot(True)
        self.timer_atualizar.setInterval(400)
        self.timer_atualizar.timeout.connect(self.atualizar_pasta)
        self.vigia.directoryChanged.connect(lambda _: self.timer_atualizar.start())

        self._criar_acoes()
        self._criar_menus()
        self._criar_barra()
        self._criar_atalhos_vi()

    def closeEvent(self, evento):
        self.visor.limpar()  # para o vídeo antes de destruir a janela
        if not self.isFullScreen():
            self.config.setValue("geometria", self.saveGeometry())
        super().closeEvent(evento)

    # ---------- vídeo ----------
    def _criar_controles_video(self):
        self.controles_video = QWidget()
        layout = QHBoxLayout(self.controles_video)
        layout.setContentsMargins(0, 0, 0, 0)

        self.posicao = QSlider(Qt.Orientation.Horizontal)
        self.posicao.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.posicao.setFixedWidth(220)
        self.posicao.actionTriggered.connect(self.ao_buscar)

        self.rotulo_tempo = QLabel()
        self.botao_mudo = QToolButton()
        self.botao_mudo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.botao_mudo.setToolTip("Ligar/desligar o som  (M)")
        self.botao_mudo.clicked.connect(self.alternar_mudo)
        self._atualizar_botao_mudo()

        layout.addWidget(self.posicao)
        layout.addWidget(self.rotulo_tempo)
        layout.addWidget(self.botao_mudo)
        self.controles_video.hide()
        self.statusBar().addPermanentWidget(self.controles_video)

    def _conectar_player(self):
        """O player nasce no primeiro vídeo, então a ligação é feita depois."""
        if getattr(self, "_player_conectado", False):
            return
        self.visor.player.positionChanged.connect(self.ao_posicao_mudar)
        self.visor.player.durationChanged.connect(self.ao_duracao_mudar)
        self._player_conectado = True

    def ao_posicao_mudar(self, ms: int):
        if not self.posicao.isSliderDown():
            self.posicao.setValue(ms)
        total = tempo_humano(self.posicao.maximum())
        self.rotulo_tempo.setText(f"{tempo_humano(ms)} / {total}")

    def ao_duracao_mudar(self, ms: int):
        self.posicao.setRange(0, ms)
        self.ao_posicao_mudar(self.visor.player.position())

    def ao_buscar(self, _acao):
        # sliderPosition já tem o novo valor quando actionTriggered é emitido
        if self.visor.video_ativo:
            self.visor.player.setPosition(self.posicao.sliderPosition())

    def alternar_mudo(self):
        self.config.setValue("mudo", self.visor.alternar_mudo())
        self._atualizar_botao_mudo()

    def _atualizar_botao_mudo(self):
        self.botao_mudo.setText("🔇" if self.visor.mudo else "🔊")

    def ao_carregar_video(self, tamanho: QSizeF):
        caminho = self._caminho_atual()
        if caminho is not None:
            self._mostrar_status(caminho, tamanho.toSize())

    def ao_falhar_video(self, mensagem: str):
        caminho = self._caminho_atual()
        if caminho is not None:
            self.statusBar().showMessage(
                f"Não foi possível abrir {caminho.name}: {mensagem}"
            )

    def _mostrar_status(self, caminho: Path, tamanho: QSize):
        partes = [
            f"{self.lista.currentRow() + 1}/{self.lista.count()}",
            caminho.name,
        ]
        if not tamanho.isEmpty():
            partes.append(f"{tamanho.width()}×{tamanho.height()}")
        partes.append(tamanho_humano(caminho.stat().st_size))
        self.statusBar().showMessage(" · ".join(partes))

    # ---------- ações, menus e barra ----------
    def _acao(
        self,
        texto,
        slot,
        atalhos=(),
        icone=None,
        padrao=None,
        checkable=False,
    ):
        acao = QAction(texto, self)
        figura = QIcon.fromTheme(icone) if icone else QIcon()
        if figura.isNull() and padrao is not None:
            figura = self.style().standardIcon(padrao)
        if not figura.isNull():
            acao.setIcon(figura)
        if atalhos:
            acao.setShortcuts([QKeySequence(a) for a in atalhos])
        acao.setCheckable(checkable)
        dica = texto.rstrip("…")
        if atalhos:
            dica += f"  ({atalhos[0]})"
        acao.setToolTip(dica)
        acao.triggered.connect(slot)
        # também na janela, para o atalho funcionar com menu/barra ocultos
        self.addAction(acao)
        return acao

    def _criar_acoes(self):
        SP = QStyle.StandardPixmap
        self.a_abrir = self._acao(
            "Abrir pasta…",
            self.escolher_pasta,
            ["Ctrl+O"],
            "document-open",
            SP.SP_DirOpenIcon,
        )
        self.a_sair = self._acao("Sair", self.close, ["Ctrl+Q"], "application-exit")

        self.a_copiar_imagem = self._acao(
            "Copiar imagem", self.copiar_imagem, ["Ctrl+C"], "edit-copy"
        )
        self.a_copiar_caminho = self._acao(
            "Copiar caminho do arquivo",
            self.copiar_caminho,
            ["Ctrl+Shift+C"],
            "edit-copy",
        )
        self.a_filtrar = self._acao(
            "Filtrar por nome", self.focar_filtro, ["Ctrl+F"], "edit-find"
        )

        self.a_lixeira = self._acao(
            "Mover para a lixeira",
            self.mover_para_lixeira,
            ["Delete"],
            "edit-delete",
            SP.SP_TrashIcon,
        )

        self.a_anterior = self._acao(
            "Imagem anterior",
            lambda: self.mover(-1),
            ["Left"],
            "go-previous",
            SP.SP_ArrowLeft,
        )
        self.a_proxima = self._acao(
            "Próxima imagem",
            lambda: self.mover(1),
            ["Right"],
            "go-next",
            SP.SP_ArrowRight,
        )
        self.a_primeira = self._acao(
            "Primeira imagem", self.primeira, ["Home"], "go-first"
        )
        self.a_ultima = self._acao("Última imagem", self.ultima, ["End"], "go-last")

        self.a_zoom_mais = self._acao(
            "Aumentar zoom",
            lambda: self.visor.zoom(1.25),
            ["Ctrl++", "Ctrl+="],
            "zoom-in",
        )
        self.a_zoom_menos = self._acao(
            "Diminuir zoom", lambda: self.visor.zoom(0.8), ["Ctrl+-"], "zoom-out"
        )
        self.a_ajustar = self._acao(
            "Ajustar à janela", self.visor.ajustar, ["Ctrl+0"], "zoom-fit-best"
        )
        self.a_real = self._acao(
            "Tamanho real (100%)", self.visor.tamanho_real, ["Ctrl+1"], "zoom-original"
        )
        self.a_girar = self._acao(
            "Girar 90°", self.visor.girar, ["Ctrl+R"], "object-rotate-right"
        )
        self.a_animacao = self._acao(
            "Pausar/reproduzir",
            self.visor.alternar_animacao,
            ["Space"],
            "media-playback-pause",
        )
        self.a_voltar_5s = self._acao(
            "Voltar 5 s", lambda: self.visor.avancar(-5000), ["Shift+Left"]
        )
        self.a_avancar_5s = self._acao(
            "Avançar 5 s", lambda: self.visor.avancar(5000), ["Shift+Right"]
        )
        self.a_mudo = self._acao("Ligar/desligar som", self.alternar_mudo, ["M"])
        self.a_lista = self._acao(
            "Mostrar lista de imagens",
            self.painel.setVisible,
            ["Ctrl+B"],
            checkable=True,
        )
        self.a_lista.setChecked(True)
        self.a_tela_cheia = self._acao(
            "Tela cheia", self.alternar_tela_cheia, ["F11"], "view-fullscreen"
        )

        self.a_inverter = self._acao(
            "Ordem inversa", self.inverter_ordem, checkable=True
        )
        self.a_inverter.setChecked(self.invertido)

        self.a_atalhos = self._acao(
            "Atalhos de teclado", self.mostrar_atalhos, ["F1"], "help-contents"
        )
        self.a_vi = self._acao(
            "Atalhos estilo vi (j/k/h/l…)", self.definir_modo_vi, checkable=True
        )
        self.a_vi.setChecked(self.modo_vi)

        QShortcut(QKeySequence("Escape"), self).activated.connect(self.escape)

    def _criar_menus(self):
        barra = self.menuBar()

        menu = barra.addMenu("&Arquivo")
        menu.addAction(self.a_abrir)
        menu.addSeparator()
        menu.addAction(self.a_lixeira)
        menu.addSeparator()
        menu.addAction(self.a_sair)

        menu = barra.addMenu("&Editar")
        menu.addAction(self.a_copiar_imagem)
        menu.addAction(self.a_copiar_caminho)
        menu.addSeparator()
        menu.addAction(self.a_filtrar)

        menu = barra.addMenu("&Navegar")
        menu.addAction(self.a_anterior)
        menu.addAction(self.a_proxima)
        menu.addSeparator()
        menu.addAction(self.a_primeira)
        menu.addAction(self.a_ultima)

        menu = barra.addMenu("E&xibir")
        menu.addAction(self.a_zoom_mais)
        menu.addAction(self.a_zoom_menos)
        menu.addAction(self.a_ajustar)
        menu.addAction(self.a_real)
        menu.addSeparator()
        menu.addAction(self.a_girar)
        menu.addAction(self.a_animacao)
        menu.addAction(self.a_voltar_5s)
        menu.addAction(self.a_avancar_5s)
        menu.addAction(self.a_mudo)
        menu.addSeparator()
        menu.addAction(self.a_lista)
        menu.addAction(self.a_tela_cheia)

        menu = barra.addMenu("&Ordenar")
        grupo = QActionGroup(self)
        grupo.setExclusive(True)
        self.acoes_ordem = {}
        for ordem in ORDENS:
            acao = QAction(ordem.capitalize(), self)
            acao.setCheckable(True)
            acao.setChecked(ordem == self.ordem)
            acao.triggered.connect(lambda _=False, o=ordem: self.definir_ordem(o))
            grupo.addAction(acao)
            menu.addAction(acao)
            self.acoes_ordem[ordem] = acao
        menu.addSeparator()
        menu.addAction(self.a_inverter)

        menu = barra.addMenu("A&juda")
        menu.addAction(self.a_atalhos)
        menu.addSeparator()
        menu.addAction(self.a_vi)

    def _criar_barra(self):
        self.barra = self.addToolBar("Principal")
        self.barra.setMovable(False)
        self.barra.setIconSize(QSize(22, 22))

        self.barra.addAction(self.a_abrir)
        self.barra.addSeparator()
        self.barra.addAction(self.a_anterior)
        self.barra.addAction(self.a_proxima)
        self.barra.addSeparator()
        self.barra.addAction(self.a_zoom_menos)
        self.barra.addAction(self.a_zoom_mais)
        self.barra.addAction(self.a_ajustar)
        self.barra.addAction(self.a_real)
        self.barra.addSeparator()
        self.barra.addAction(self.a_girar)
        self.barra.addAction(self.a_copiar_imagem)
        self.barra.addAction(self.a_lixeira)
        self.barra.addSeparator()
        self.barra.addAction(self.a_tela_cheia)

        botao = self.barra.widgetForAction(self.a_abrir)
        if isinstance(botao, QToolButton):
            botao.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

    def _criar_atalhos_vi(self):
        mapa = {
            "J": lambda: self.mover(1),
            "L": lambda: self.mover(1),
            "K": lambda: self.mover(-1),
            "H": lambda: self.mover(-1),
            "G, G": self.primeira,
            "Shift+G": self.ultima,
            "S": self.alternar_ordem,
            "Shift+S": self.inverter_ordem,
            "+": lambda: self.visor.zoom(1.25),
            "=": lambda: self.visor.zoom(1.25),
            "-": lambda: self.visor.zoom(0.8),
            "0": self.visor.ajustar,
            "1": self.visor.tamanho_real,
            "R": self.visor.girar,
            "F": self.alternar_tela_cheia,
            "B": self.a_lista.trigger,
            "/": self.focar_filtro,
            "O": self.escolher_pasta,
            "Y": self.copiar_caminho,
            "Shift+Y": self.copiar_imagem,
            "D, D": self.mover_para_lixeira,
            "Q": self.close,
        }
        self.atalhos_vi = []
        for tecla, acao in mapa.items():
            atalho = QShortcut(QKeySequence(tecla), self)
            atalho.activated.connect(acao)
            atalho.setEnabled(self.modo_vi)
            self.atalhos_vi.append(atalho)

    def definir_modo_vi(self, ativo: bool):
        self.modo_vi = ativo
        self.config.setValue("modo_vi", ativo)
        for atalho in self.atalhos_vi:
            atalho.setEnabled(ativo)
        self.statusBar().showMessage(
            "Atalhos estilo vi ativados" if ativo else "Atalhos estilo vi desativados",
            4000,
        )

    def mostrar_atalhos(self):
        QMessageBox.information(self, "Atalhos de teclado", TEXTO_ATALHOS)

    def escape(self):
        if self.filtro.hasFocus():
            self.lista.setFocus()
        elif self.isFullScreen():
            self.alternar_tela_cheia()

    def alternar_tela_cheia(self):
        if self.isFullScreen():
            self.showNormal()
            self.menuBar().show()
            self.barra.show()
            self.statusBar().show()
            self.painel.setVisible(self.a_lista.isChecked())
        else:
            self.showFullScreen()
            self.menuBar().hide()
            self.barra.hide()
            self.statusBar().hide()
            self.painel.hide()

    def focar_filtro(self):
        self.a_lista.setChecked(True)
        self.painel.show()
        self.filtro.setFocus()
        self.filtro.selectAll()

    def ao_animacao_mudou(self, animado: bool, pausado: bool):
        self.botao_animacao.setVisible(animado)
        video = self.visor.video_ativo
        if video:
            self._conectar_player()
        self.controles_video.setVisible(video)
        self.botao_animacao.setText("▶ Reproduzir" if pausado else "⏸ Pausar")

    # ---------- copiar ----------
    def _caminho_atual(self) -> Path | None:
        item = self.lista.currentItem()
        if item is None:
            return None
        return Path(item.data(Qt.ItemDataRole.UserRole))

    def copiar_caminho(self):
        caminho = self._caminho_atual()
        if caminho is None:
            return
        QApplication.clipboard().setText(str(caminho))
        self.statusBar().showMessage(f"Caminho copiado: {caminho}", 4000)

    def copiar_imagem(self):
        pixmap = self.visor.quadro_atual()
        if pixmap.isNull():
            return
        QApplication.clipboard().setPixmap(pixmap)
        self.statusBar().showMessage("Imagem copiada", 4000)

    # ---------- arrastar e soltar ----------
    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()

    def dropEvent(self, evento):
        for url in evento.mimeData().urls():
            if not url.isLocalFile():
                continue
            alvo = Path(url.toLocalFile())
            if alvo.is_dir():
                self.abrir_pasta(alvo)
                break
            if alvo.is_file() and alvo.suffix.lower() in self.extensoes:
                self.abrir_pasta(alvo.parent, selecionar=alvo)
                break
        else:
            self.statusBar().showMessage("Solte uma pasta, imagem ou vídeo aqui", 4000)
        evento.acceptProposedAction()

    # ---------- atualização automática ----------
    def atualizar_pasta(self):
        if self.pasta is None:
            return
        if not self.pasta.is_dir():
            self.statusBar().showMessage("A pasta não existe mais (Ctrl+O)")
            return
        try:
            agora = {
                p
                for p in self.pasta.iterdir()
                if p.is_file() and p.suffix.lower() in self.extensoes
            }
        except OSError:
            return
        mostradas = {
            Path(self.lista.item(i).data(Qt.ItemDataRole.UserRole))
            for i in range(self.lista.count())
        }
        if agora == mostradas:
            return

        atual = self._caminho_atual()
        linha = self.lista.currentRow()
        texto = self.filtro.text()
        existe = atual is not None and atual.exists()
        self.abrir_pasta(self.pasta, selecionar=atual if existe else None)
        if not existe and self.lista.count():
            self.lista.setCurrentRow(min(linha, self.lista.count() - 1))
        if texto:
            self.filtro.setText(texto)
        self.statusBar().showMessage(
            f"Pasta atualizada: {self.lista.count()} arquivos", 4000
        )

    # ---------- lixeira ----------
    def mover_para_lixeira(self):
        caminho = self._caminho_atual()
        if caminho is None:
            return
        resposta = QMessageBox.question(
            self,
            "Mover para a lixeira",
            f'Mover "{caminho.name}" para a lixeira?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return
        try:
            send2trash(str(caminho))
        except Exception as erro:
            QMessageBox.warning(
                self, "Erro", f"Não foi possível mover para a lixeira:\n{erro}"
            )
            return

        linha = self.lista.currentRow()
        self.lista.takeItem(linha)
        restantes = self._visiveis()
        if restantes:
            seguintes = [i for i in restantes if i >= linha]
            self.lista.setCurrentRow(seguintes[0] if seguintes else restantes[-1])
        self.statusBar().showMessage(f"Movido para a lixeira: {caminho.name}", 4000)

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
        pos = linhas.index(atual) if atual in linhas else (-1 if delta > 0 else 0)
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
        self.definir_ordem(ORDENS[indice])

    def definir_ordem(self, ordem: str):
        self.ordem = ordem
        self._reordenar()

    def inverter_ordem(self):
        self.invertido = not self.invertido
        self._reordenar()

    def _atualizar_botao_ordem(self):
        self.botao_inverter.setText("↓" if self.invertido else "↑")

    def _reordenar(self):
        self.seletor_ordem.setCurrentIndex(ORDENS.index(self.ordem))
        self.acoes_ordem[self.ordem].setChecked(True)
        self.a_inverter.setChecked(self.invertido)
        self._atualizar_botao_ordem()
        self.config.setValue("ordem", self.ordem)
        self.config.setValue("invertido", self.invertido)
        if self.pasta is None:
            return
        selecionar = self._caminho_atual()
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
            self, "Escolha a pasta com imagens ou vídeos", inicio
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
            QMessageBox.warning(self, "Erro", f"Não foi possível ler a pasta:\n{erro}")
            return False

        self.pasta = pasta
        self.config.setValue("ultima_pasta", str(pasta))
        if self.vigia.directories():
            self.vigia.removePaths(self.vigia.directories())
        self.vigia.addPath(str(pasta))
        self.geracao += 1
        self.filtro.blockSignals(True)
        self.filtro.clear()
        self.filtro.blockSignals(False)
        self.lista.clear()
        self.setWindowTitle(f"viz — {pasta}")

        if not imagens:
            self.visor.limpar()
            self.statusBar().showMessage(
                "Nenhuma imagem ou vídeo nesta pasta (Ctrl+O para escolher outra)"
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
        caminho = Path(item.data(Qt.ItemDataRole.UserRole))
        if caminho.suffix.lower() in EXTENSOES_VIDEO:
            # ícone genérico: decodificar um quadro de cada vídeo pesaria demais
            item.setIcon(
                QIcon.fromTheme(
                    "video-x-generic",
                    self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay),
                )
            )
            QTimer.singleShot(0, lambda: self._miniaturas(i + 1, geracao))
            return
        leitor = QImageReader(str(caminho))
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
            self.statusBar().showMessage(f"Não foi possível abrir {caminho.name}")
        else:
            # no vídeo o tamanho ainda está vazio e chega depois pelo sinal
            self._mostrar_status(
                caminho, QSize() if self.visor.video_ativo else tamanho
            )

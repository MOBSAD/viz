# visualizador

<p align="center">
  <img src="docs/screenshot.png" alt="Captura de tela do visualizador" width="800">
</p>

Visualizador de imagens leve para Linux, feito com **Python** e **PySide6 (Qt)**, com navegação por teclado no estilo **vi**.

Ao abrir, você escolhe uma pasta e o programa mostra uma lista com miniaturas ao lado da imagem selecionada. Dá pra navegar só com `j`/`k`, filtrar por nome, dar zoom e girar, sem encostar no mouse.

## Funcionalidades

- **Seletor de pasta** ao iniciar (ou passe a pasta/arquivo pela linha de comando)
- **Lista lateral com miniaturas**, carregadas aos poucos para não travar em pastas grandes
- **Filtro por nome** em tempo real
- **Ordenação** por nome, data ou tamanho, com caixa de seleção e botão de inverter na lista (ou `s`/`S`), lembrada entre sessões
- **GIFs animados** com botão de pausar/reproduzir na barra de status (ou `Espaço`)
- **Zoom** com a roda do mouse ou teclado, e arrastar para mover a imagem
- **Ajustar à janela** ou **tamanho real**, com alternância por duplo clique
- **Girar** em passos de 90°
- **Tela cheia** com a lista oculta
- Respeita a **orientação EXIF** das fotos
- Barra de status com posição, nome, dimensões e tamanho do arquivo
- Detecta automaticamente os formatos suportados pelo Qt (PNG, JPEG, GIF, BMP, WebP, TIFF, ICO...)
- **Lembra a última pasta** e o tamanho/posição da janela entre uma abertura e outra

## Instalação

Requer [uv](https://docs.astral.sh/uv/) (no Arch: `sudo pacman -S uv`).

```bash
git clone https://github.com/MOBSAD/visualizador.git
cd visualizador
uv tool install .
```

O comando `visualizador` fica disponível no terminal (garanta que `~/.local/bin` está no seu `PATH`).

Para só testar sem instalar:

```bash
uv run visualizador
```

> No Arch, se o Qt reclamar do plugin `xcb`, instale `xcb-util-cursor`.

## Uso

```bash
visualizador                  # abre o seletor de pasta
visualizador ~/Imagens        # abre uma pasta
visualizador ~/Imagens/a.png  # abre a pasta com a.png já selecionada
```

## Atalhos

### Navegação

| Tecla | Ação |
|-------|------|
| `j` / `l` / `→` | Próxima imagem |
| `k` / `h` / `←` | Imagem anterior |
| `gg` | Primeira imagem |
| `G` (Shift+g) | Última imagem |
| `/` | Filtrar por nome (`Enter` ou `Esc` volta para a lista) |
| `o` / `Ctrl+O` | Escolher outra pasta |
| `s` | Alternar ordenação (nome → data → tamanho) |
| `S` (Shift+s) | Inverter a ordem |

### Visualização

| Tecla | Ação |
|-------|------|
| `+` / `=` | Aumentar zoom |
| `-` | Diminuir zoom |
| `0` | Ajustar à janela |
| `1` | Tamanho real (100%) |
| `r` | Girar 90° |
| `Espaço` | Pausar/reproduzir animação (GIF) |
| `f` / `F11` | Alternar tela cheia |
| `b` | Mostrar/ocultar a lista |
| `Esc` | Sair da tela cheia / sair do filtro |
| `q` | Sair |

### Mouse

- **Roda:** zoom
- **Arrastar:** mover a imagem
- **Duplo clique:** alterna entre ajustar à janela e tamanho real

## Desenvolvimento

```bash
git clone https://github.com/MOBSAD/visualizador.git
cd visualizador
uv sync
uv run visualizador
```

Para instalar em modo editável, onde as alterações valem na hora:

```bash
uv tool install --editable .
```

Estrutura:

```
src/visualizador/__init__.py   # expõe main()
src/visualizador/app.py        # argumentos e inicialização
src/visualizador/janela.py     # janela, lista, filtro, ordenação e atalhos
src/visualizador/visor.py      # área da imagem (zoom, rotação, animações)
pyproject.toml                 # dependências e comando `visualizador`
```

## Limitações e ideias futuras

- Busca apenas na pasta escolhida, sem subpastas
- Ideias: copiar caminho/imagem, excluir para a lixeira, apresentação de slides, tema claro

## Licença

Distribuído sob a licença [MIT](LICENSE).

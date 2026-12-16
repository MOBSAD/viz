# viz

[![CI](https://github.com/MOBSAD/viz/actions/workflows/ci.yml/badge.svg)](https://github.com/MOBSAD/viz/actions/workflows/ci.yml)

<p align="center">
  <img src="docs/screenshot.png" alt="Captura de tela do viz" width="800">
</p>

Visualizador de imagens e vídeos leve para Linux, feito com **Python** e **PySide6 (Qt)**.

Ao abrir, você escolhe uma pasta e o programa mostra uma lista com miniaturas ao lado da imagem ou do vídeo selecionado. Tudo pode ser feito pelos **menus**, pela **barra de ferramentas** e pelo mouse, com atalhos de teclado comuns. Quem preferir pode ativar o **modo vi** (`j`/`k`, `gg`, `/`...) em _Ajuda → Atalhos estilo vi_.

## Funcionalidades

- **Menus e barra de ferramentas** com abrir pasta, navegar, zoom, girar, copiar e tela cheia
- **Seletor de pasta** ao iniciar (ou passe a pasta/arquivo pela linha de comando)
- **Lista lateral com miniaturas**, carregadas aos poucos para não travar em pastas grandes
- **Filtro por nome** em tempo real
- **Ordenação** por nome, data ou tamanho, com caixa de seleção e botão de inverter na lista (ou menu _Ordenar_), lembrada entre sessões
- **Vídeos** (MP4, MKV, WebM, MOV, AVI, M4V) que tocam sozinhos e em loop, como os GIFs
- **Controles de vídeo** na barra de status: pausar, barra de posição, tempo e mudo (lembrado entre sessões)
- **GIFs animados** com botão de pausar/reproduzir na barra de status
- **Copiar imagem** (ou o quadro atual do vídeo) ou **caminho do arquivo** para a área de transferência
- **Mover para a lixeira** (`Delete`) com confirmação, usando a lixeira do sistema, então dá para restaurar
- **Arrastar e soltar** uma pasta, imagem ou vídeo na janela para abri-la
- **Atualização automática:** arquivos adicionados, apagados ou renomeados na pasta aberta são atualizados na lista sem reabrir
- **Integração com o desktop:** aparece no menu de aplicativos e em "Abrir com", e pode ser o visualizador padrão de imagens
- **Zoom** com a roda do mouse ou teclado, e arrastar para mover (imagens e vídeos)
- **Ajustar à janela** ou **tamanho real**, com alternância por duplo clique
- **Girar** em passos de 90°
- **Tela cheia** com a interface oculta
- Respeita a **orientação EXIF** das fotos
- Barra de status com posição, nome, dimensões e tamanho do arquivo
- Detecta automaticamente os formatos suportados pelo Qt (PNG, JPEG, GIF, BMP, WebP, TIFF, ICO...)
- **Lembra a última pasta**, a ordenação, o modo vi e o tamanho/posição da janela
- **Modo vi opcional** para quem gosta de navegar só pelo teclado

## Instalação

Requer [uv](https://docs.astral.sh/uv/) (no Arch: `sudo pacman -S uv`).

```bash
git clone https://github.com/MOBSAD/viz.git
cd viz
uv tool install .
```

O comando `viz` fica disponível no terminal (garanta que `~/.local/bin` está no seu `PATH`).

Para só testar sem instalar:

```bash
uv run viz
```

> Os vídeos usam o `QtMultimedia`, que vem no pacote `pyside6-addons` (o `uv` baixa sozinho; é um download grande).

> No Arch, se o Qt reclamar do plugin `xcb`, instale `xcb-util-cursor`.

### Atalho no menu de aplicativos

Para o viz aparecer no menu de aplicativos e em "Abrir com" no gerenciador de arquivos, rode dentro da pasta do projeto, depois de instalar:

```bash
bash data/install-desktop.sh            # instala o atalho e o ícone
bash data/install-desktop.sh --padrao   # também define como visualizador padrão de imagens
bash data/install-desktop.sh --remover  # remove o atalho e o ícone
```

Tudo é instalado só para o seu usuário, em `~/.local/share`.

## Uso

```bash
viz                  # abre o seletor de pasta
viz ~/Imagens        # abre uma pasta
viz ~/Imagens/a.png  # abre a pasta com a.png já selecionada
viz ~/Videos/b.mp4   # abre a pasta com b.mp4 já tocando
```

## Atalhos

Todos os atalhos também aparecem em _Ajuda → Atalhos de teclado_ (`F1`).

### Padrão

| Tecla               | Ação                                                   |
| ------------------- | ------------------------------------------------------ |
| `Ctrl+O`            | Abrir pasta                                            |
| `←` / `→` | Arquivo anterior / próximo |
| `Home` / `End` | Primeiro / último arquivo |
| `Ctrl+F`            | Filtrar por nome (`Enter` ou `Esc` volta para a lista) |
| `Ctrl++` / `Ctrl+-` | Aumentar / diminuir zoom                               |
| `Ctrl+0`            | Ajustar à janela                                       |
| `Ctrl+1`            | Tamanho real (100%)                                    |
| `Ctrl+R`            | Girar 90°                                              |
| `Espaço` | Pausar/reproduzir vídeo ou GIF |
| `Shift+←` / `Shift+→` | Voltar / avançar 5 s no vídeo |
| `M` | Ligar/desligar o som |
| `Ctrl+B`            | Mostrar/ocultar a lista                                |
| `F11`               | Tela cheia (`Esc` sai)                                 |
| `Ctrl+C`            | Copiar imagem                                          |
| `Ctrl+Shift+C`      | Copiar caminho do arquivo                              |
| `Delete`            | Mover para a lixeira                                   |
| `F1`                | Lista de atalhos                                       |
| `Ctrl+Q`            | Sair                                                   |

### Modo vi (opcional)

Ative em _Ajuda → Atalhos estilo vi_. A escolha fica salva.

| Tecla      | Ação                            |
| ---------- | ------------------------------- |
| `j` / `l` | Próximo arquivo |
| `k` / `h` | Arquivo anterior |
| `gg` / `G` | Primeiro / último arquivo |
| `/`        | Filtrar por nome                |
| `o`        | Abrir pasta                     |
| `s` / `S`  | Alternar / inverter ordenação   |
| `+` / `-`  | Aumentar / diminuir zoom        |
| `0` / `1`  | Ajustar à janela / tamanho real |
| `r`        | Girar 90°                       |
| `f`        | Tela cheia                      |
| `b`        | Mostrar/ocultar a lista         |
| `y` / `Y`  | Copiar caminho / copiar imagem  |
| `dd`       | Mover para a lixeira            |
| `q`        | Sair                            |

### Mouse

- **Roda:** zoom
- **Arrastar:** mover a imagem ou o vídeo
- **Duplo clique:** alterna entre ajustar à janela e tamanho real

## Desenvolvimento

```bash
git clone https://github.com/MOBSAD/viz.git
cd viz
uv sync
uv run viz
```

Para instalar em modo editável, onde as alterações valem na hora:

```bash
uv tool install --editable .
```

Estrutura:

```
src/viz/__init__.py   # expõe main()
src/viz/app.py        # argumentos e inicialização
src/viz/janela.py     # janela, menus, barra, lista, filtro, ordenação e atalhos
src/viz/visor.py      # área de exibição (zoom, rotação, animações e vídeos)
src/viz/viz.svg       # ícone
data/                 # atalho .desktop e script de instalação
pyproject.toml        # dependências e comando `viz`
```

## Limitações e ideias futuras

- Busca apenas na pasta escolhida, sem subpastas
- Vídeos aparecem na lista com um ícone genérico, sem miniatura
- O atalho `.desktop` ainda registra só formatos de imagem em "Abrir com"
- Ideias: controle de volume, miniaturas de vídeo, apresentação de slides, modo grade, tema claro

## Licença

Distribuído sob a licença [MIT](LICENSE).

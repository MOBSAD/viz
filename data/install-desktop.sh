#!/usr/bin/env bash
# Instala (ou remove) o atalho e o ícone do viz para o usuário atual.
#
#   bash data/install-desktop.sh            instala
#   bash data/install-desktop.sh --padrao   instala e define como visualizador padrão
#   bash data/install-desktop.sh --remover  remove
set -euo pipefail

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dados="${XDG_DATA_HOME:-$HOME/.local/share}"
icones="$dados/icons/hicolor/scalable/apps"
apps="$dados/applications"

tipos=(
  image/png image/jpeg image/gif image/webp
  image/bmp image/tiff image/x-icon image/vnd.microsoft.icon
)

atualizar_caches() {
  update-desktop-database "$apps" 2>/dev/null || true
  gtk-update-icon-cache -f -t "$dados/icons/hicolor" 2>/dev/null || true
}

if [[ "${1:-}" == "--remover" ]]; then
  rm -f "$icones/viz.svg" "$apps/viz.desktop"
  atualizar_caches
  echo "Atalho e ícone do viz removidos."
  exit 0
fi

if ! command -v viz >/dev/null 2>&1; then
  echo "O comando 'viz' não foi encontrado." >&2
  echo "Instale antes com: uv tool install ." >&2
  exit 1
fi

caminho="$(command -v viz)"
mkdir -p "$icones" "$apps"
install -m 644 "$raiz/src/viz/viz.svg" "$icones/viz.svg"
# usa o caminho completo, porque o menu gráfico nem sempre enxerga ~/.local/bin
sed "s|^Exec=viz|Exec=$caminho|" "$raiz/data/viz.desktop" > "$apps/viz.desktop"
chmod 644 "$apps/viz.desktop"
atualizar_caches

if [[ "${1:-}" == "--padrao" ]]; then
  for tipo in "${tipos[@]}"; do
    xdg-mime default viz.desktop "$tipo"
  done
  echo "viz definido como visualizador padrão de imagens."
fi

echo "Atalho e ícone do viz instalados em $dados."

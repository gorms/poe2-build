# Workspace environment; relocatable (source this file).
_WS_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
export PATH="$_WS_ROOT/.local/bin:$PATH"
export POB2_RUNTIME_DIR="${POB2_RUNTIME_DIR:-$_WS_ROOT/.local/share/pob4agents2}"
unset _WS_ROOT

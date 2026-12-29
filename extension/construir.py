#!/usr/bin/env python3
"""Construye la extensión de Claude (.mcpb) de un conector: parlaibero-mcp o cualquiera con la misma carpeta.

    python3 extension/construir.py                       # la de ParlaIbero: comprueba y empaqueta en extension/dist/
    python3 extension/construir.py RUTA/luz_tools/extension   # la de Luz y Taquígrafos, con este mismo programa
    python3 extension/construir.py [CARPETA] --bloquear  # además rehace uv.lock (al cambiar de versión)

La carpeta lleva `ficha.json` (lo que enseña Claude al instalar) y `paquete/`. La versión manda en un
solo sitio, `paquete/pyproject.toml`. El manifiesto se escribe aquí, y la
lista de herramientas se contrasta con las que da el conector instalado: si sobra o falta una, no
se empaqueta. Necesita uv y npx (el empaquetador oficial, @anthropic-ai/mcpb).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path

_carpetas = [a for a in sys.argv[1:] if not a.startswith("--")]
AQUI = Path(_carpetas[0]).resolve() if _carpetas else Path(__file__).resolve().parent
FICHA = json.loads((AQUI / "ficha.json").read_text(encoding="utf-8"))
HERRAMIENTAS: dict[str, str] = FICHA["herramientas"]
PAQUETE = AQUI / "paquete"
SALIDA = AQUI / "dist"
MCPB = ["npx", "--yes", "@anthropic-ai/mcpb@2.1.2"]
CONTENIDO = {".python-version", "icon.png", "manifest.json", "pyproject.toml", "src/server.py", "uv.lock"}


def ejecuta(orden: list[str], **kw) -> str:
    r = subprocess.run(orden, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"✗ {' '.join(orden)}\n{r.stdout}{r.stderr}")
    return r.stdout + r.stderr


def herramientas_del_conector() -> set[str]:
    codigo = (f"import asyncio,json;from {FICHA['modulo']} import server as s;"
              "print('@@'+json.dumps([t.name for t in asyncio.run(s._server.list_tools())]))")
    with tempfile.TemporaryDirectory() as tmp:  # el entorno, fuera del paquete
        salida = ejecuta(["uv", "run", "--frozen", "--project", str(PAQUETE), "python", "-c", codigo], cwd=AQUI,
                         env={**os.environ, "UV_PROJECT_ENVIRONMENT": f"{tmp}/venv"})
    return set(json.loads(re.search(r"@@(\[.*\])", salida)[1]))


def manifiesto(version: str) -> dict:
    datos = {k: v for k, v in FICHA.items() if k not in ("modulo", "archivo", "herramientas")}
    return {
        "manifest_version": "0.4",
        "version": version,
        **datos,
        "icon": "icon.png",
        "server": {
            "type": "uv",
            "entry_point": "src/server.py",
            "mcp_config": {"command": "uv", "args": ["run", "--directory", "${__dirname}", "src/server.py"]},
        },
        "tools": [{"name": n, "description": d} for n, d in HERRAMIENTAS.items()],
        "compatibility": {"platforms": ["darwin", "win32", "linux"]},
    }


def main() -> None:
    proyecto = tomllib.loads((PAQUETE / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    version = proyecto["version"]
    conector = FICHA["modulo"].replace("_", "-")
    if proyecto["dependencies"] != [f"{conector}=={version}"]:
        sys.exit("✗ La versión de la extensión y la del conector no coinciden en paquete/pyproject.toml")
    if "--bloquear" in sys.argv:
        ejecuta(["uv", "lock", "--project", str(PAQUETE)])
    ejecuta(["uv", "lock", "--check", "--project", str(PAQUETE)])

    reales = herramientas_del_conector()
    if reales != set(HERRAMIENTAS):
        sys.exit(f"✗ Herramientas: faltan {sorted(reales - set(HERRAMIENTAS))}, sobran {sorted(set(HERRAMIENTAS) - reales)}")

    (PAQUETE / "manifest.json").write_text(
        json.dumps(manifiesto(version), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ejecuta([*MCPB, "validate", str(PAQUETE / "manifest.json")])

    SALIDA.mkdir(exist_ok=True)
    destino = SALIDA / FICHA["archivo"]  # sin versión: el enlace de descarga de las webs es fijo
    destino.unlink(missing_ok=True)
    ejecuta([*MCPB, "pack", str(PAQUETE), str(destino)])
    dentro = set(zipfile.ZipFile(destino).namelist())
    if dentro != CONTENIDO:
        destino.unlink()
        sys.exit(f"✗ El paquete no lleva lo que debe. Sobra {sorted(dentro - CONTENIDO)}, falta {sorted(CONTENIDO - dentro)}")
    print(f"✓ {destino.relative_to(AQUI.parent)} · {destino.stat().st_size / 1024:.0f} KB · v{version} · {len(reales)} herramientas")


if __name__ == "__main__":
    main()

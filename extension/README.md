# Extensión de Claude para ParlaIbero

Instala el conector `parlaibero-mcp` en Claude Desktop con un doble clic, sin Terminal y sin editar ningún archivo.
No lleva código propio: pide a PyPI la versión del conector que tiene fijada, y Claude pone Python.

```bash
python3 extension/construir.py
```

Comprueba que las 34 herramientas del manifiesto son las del conector, valida, empaqueta con el programa oficial
(`@anthropic-ai/mcpb`) y deja `extension/dist/ParlaIbero.mcpb`. `dist/` no va a git: se publica en la *release* de GitHub.

El mismo programa construye la de Luz y Taquígrafos, que tiene su carpeta en `luz-tools`:

```bash
python3 extension/construir.py ../2REP/luz_tools/extension
```

| archivo | qué es |
|---|---|
| `ficha.json` | los textos que enseña Claude y la lista de herramientas |
| `paquete/pyproject.toml` | la versión, que manda en todo lo demás, y la del conector, que es la misma |
| `paquete/uv.lock` | las versiones exactas de todas las dependencias: lo que se prueba es lo que recibe la gente |
| `paquete/manifest.json` | lo que enseña Claude al instalar. **Se genera**: se cambia en `ficha.json` |
| `paquete/src/server.py` | arranca el conector |

## Al publicar una versión nueva del conector

Va **después** de subirla a PyPI, porque la extensión la baja de allí. Se cambian las dos cifras de `paquete/pyproject.toml` y:

```bash
python3 extension/construir.py --bloquear
gh release upload v<versión> extension/dist/ParlaIbero.mcpb
```

El archivo se llama siempre igual, sin versión, y **toda *release* nueva debe llevarlo**: las webs y los README enlazan a
`releases/latest/download/ParlaIbero.mcpb`, que deja de funcionar si la última no lo trae.

## Lo que conviene saber

- **Mac con Intel.** `cryptography`, una dependencia de `mcp`, dejó de publicar paquetes para ellos en la versión 49 (junio de 2026).
  La extensión pide ahí la 48 y, en los demás, de la 49 en adelante: la 48 no trae paquete para Windows con ARM. Con `uvx parlaibero-mcp` 0.6.3 no se instala en esos equipos: uv elige la más nueva e intenta compilarla.
- **Quien ya tenga el conector puesto a mano** debe quitar su bloque de `claude_desktop_config.json` al instalar la extensión; si no, aparece dos veces.
- **Los países grandes** (más de 1 GB) tardan, y Claude puede cansarse de esperar. Quien use la Terminal los baja con `uvx parlaibero-mcp download ES`;
  quien no, descarga los CSV de Harvard Dataverse y pide al asistente que los cargue (`import_from_folder`).
- **Cuentas de Team o Enterprise:** la organización puede tener las extensiones desactivadas. Queda la instalación a mano, la de `mcp/README.md`.
- **No va firmada.**

"""Arranque de la extensión: sirve el conector parlaibero-mcp, que instala uv desde PyPI."""
import sys

from parlaibero_mcp.cli import main

if __name__ == "__main__":
    sys.exit(main([]))

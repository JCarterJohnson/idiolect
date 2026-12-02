#!/usr/bin/env python3
"""Optional MCP server exposing Idiolect as tools. Requires: pip install mcp

Run locally (stdio):  python mcp-server/server.py
Set IDIOLECT_HOME to the folder holding your corpus, or use the default ~/.idiolect.
"""
import os
import subprocess
import sys
import tempfile

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "idiolect", "scripts", "idiolect.py")
mcp = FastMCP("idiolect", instructions=(
    "Write in the user's own style. Read style_card and exemplars before drafting, then call score_draft "
    "and revise until the verdict is PASS. Never add opinions, facts or conclusions the user did not supply."))


def run(*args, stdin=None):
    p = subprocess.run([sys.executable, SCRIPT, *args], input=stdin, capture_output=True, text=True)
    return (p.stdout + p.stderr).strip()


@mcp.tool()
def style_card() -> str:
    """The writer's measured style: rhythm, punctuation, glue words, signature phrases."""
    return run("profile")


@mcp.tool()
def exemplars(about: str = "", count: int = 3) -> str:
    """Real passages by the writer, for hearing the voice. Never copy sentences from them."""
    return run("exemplars", "--about", about, "-k", str(count))


@mcp.tool()
def score_draft(text: str) -> str:
    """Score a draft against the writer's own style. Returns PASS or REVISE with specific corrections."""
    return run("score", "-", stdin=text)


@mcp.tool()
def add_sample(text: str, title: str) -> str:
    """Add a piece of the writer's own writing to the corpus and rebuild the profile."""
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in title)[:60] or "sample"
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, safe + ".txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return run("add", path)


@mcp.tool()
def corpus_status() -> str:
    """List the writing samples in the corpus."""
    return run("status")


if __name__ == "__main__":
    mcp.run()

"""KWhale Dev Layer — portable codebase indexer, repo-map generator, docs interface, and MCP server.

Completely separated from the user/playlist operational MCP (`kwhale_agent.mcp_server`).
Relies only on Python stdlib (SQLite FTS5, tomllib, re, json), PyYAML, fastmcp, and local git.
"""

from .workspace import Workspace, WorkspaceRepo, discover_workspace

__all__ = ["Workspace", "WorkspaceRepo", "discover_workspace"]

# origin-mcp

![origin-mcp cover](docs/assets/github-readme-cover.png)

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-ge-shun-origin-mcp-27bf603b/badge.svg)](https://www.tensorblock.co/mcp/servers/github-ge-shun-origin-mcp-27bf603b)

[![PyPI version](https://img.shields.io/pypi/v/origin-mcp)](https://pypi.org/project/origin-mcp/)
[![Downloads](https://static.pepy.tech/badge/origin-mcp)](https://pepy.tech/projects/origin-mcp)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)](https://pypi.org/project/origin-mcp/)
[![origin-mcp MCP server](https://glama.ai/mcp/servers/Ge-Shun/origin-mcp/badges/score.svg)](https://glama.ai/mcp/servers/Ge-Shun/origin-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[简体中文](README.zh.md)

`origin-mcp` is a local Model Context Protocol (MCP) server that lets AI
assistants control Origin/OriginPro on Windows. An authenticated local bridge
runs inside Origin so automation stays on its UI thread. The project is still
in testing; real-workflow feedback and contributions are welcome.

## Highlights

- Import, edit, transform, and export worksheet, matrix, image, and connector data.
- Create and refine 2D, 3D, contour, statistical, and specialized plots.
- Run fitting, signal processing, statistics, Peak Analyzer, and batch workflows.
- Manage projects, folders, Notes, templates, analysis operations, and graph layouts.
- New table plots use the [Nature preset](docs/tools.md#palette-catalog) by default. Choose a palette or supply a custom template.

## Quick Start

You need Windows, a licensed Origin/OriginPro installation, and Python 3.10+
for the MCP server. Origin 2026/2026b is the current target family; the bridge
uses the Python bundled with Origin.

### Option 1: Install with an AI agent (recommended)

Send this prompt to an AI agent that can read web pages and run commands on your computer. Follow its instructions for any manual steps in Origin.

```text
Fetch and follow https://raw.githubusercontent.com/Ge-Shun/origin-mcp/main/docs/agentic/origin-mcp-bootstrap.md end to end.
```

### Option 2: Manual installation

1. Install the MCP server:

```bash
python -m pip install origin-mcp
```

2. Add the MCP server to your client (use the absolute `python.exe` path if
   `python` points to another environment):

```json
{
  "mcpServers": {
    "origin": {
      "command": "python",
      "args": ["-m", "origin_mcp"]
    }
  }
}
```

3. Install the Origin Start/Stop Apps, follow the short
   [registration guide](docs/origin-ui-buttons.md), then click
   **Origin MCP Bridge Start** once per Origin session:

```powershell
python -m origin_mcp install-origin-app
```

4. Verify the bridge and live Origin connection:

```powershell
origin-mcp status
origin-mcp doctor --ping-origin
```

Both diagnostic commands support `--json`. For manual bridge startup or
troubleshooting, see the [bridge guide](docs/origin-bridge.md).

### Upgrade

Click **Origin MCP Bridge Stop** and close MCP clients using this environment.
Use the same Python interpreter as the client. Back up any local edits to the
two App folders before replacing them.

For 0.1.4 or earlier, run both commands.

```powershell
python -m pip install --upgrade origin-mcp
python -m origin_mcp install-origin-app --force
```

From 0.1.5 onward, one command updates both the package and the Apps.

```powershell
python -m origin_mcp upgrade
```

Restart Origin and the MCP client, click **Origin MCP Bridge Start**, and run
`origin-mcp status` to compare versions. Existing registered buttons can be reused.

## Documentation

Nature styling uses `lcpmgh_auto` to select colors by series count. The legacy
palette name `nature` also selects automatic colors. Set
`ORIGIN_MCP_NATURE_PALETTE=lcpmgh_002_001` for a fixed two-color palette, or
`ORIGIN_MCP_DEFAULT_STYLE=origin_default` to use Origin styling. Restart the
server after changes. Per-call `style_mode` and `palette_name` take precedence.

Use the [journal export workflow](docs/tools.md#journal-png-export) to prepare 89 mm or 183 mm PNGs with scaled text, lines and markers.

- [MCP client configuration](docs/mcp-config.md)
- [Origin Start/Stop Apps](docs/origin-ui-buttons.md)
- [Bridge setup and troubleshooting](docs/origin-bridge.md)
- [Tools, profiles, styling, and error recovery](docs/tools.md)
- [Agentic bootstrap guide](docs/agentic/origin-mcp-bootstrap.md)

## Development

From a checkout, install with `pip install -e .` and run the full local gate:

```bash
python scripts/dev_check.py --tests
```

## Security

The bridge listens only on `127.0.0.1` and authenticates local requests by
default with a per-session token. Treat the token as a credential, keep its
handshake file in a user-private directory, and avoid
`ORIGIN_MCP_BRIDGE_NO_AUTH` unless every local process is trusted. Set
`ORIGIN_MCP_ALLOWED_ROOTS` to restrict which files tools may access.

## License

MIT. See [LICENSE](LICENSE).

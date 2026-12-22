# Install or upgrade origin-mcp on Windows

Use this guide to configure the current MCP client and the local Origin GUI.
Keep user projects open until the user has saved their work. Ask the user to
perform UI steps you cannot complete directly.

## 1. Choose the Python environment

Confirm Windows, licensed Origin/OriginPro and Python 3.10+ are available.
Reuse the interpreter configured for an existing origin server. For a new
installation prefer a dedicated virtual environment. In PowerShell:

```powershell
$dir = Join-Path $env:LOCALAPPDATA 'origin-mcp\venv'
$py = Join-Path $dir 'Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) { python -m venv $dir }
& $py -c "import sys; print(sys.executable, sys.version)"
```

For an existing client, set $py to its absolute interpreter path instead.
Use the server interpreter for these commands. Origin manages its own embedded
Python separately. No Git checkout is required.

## 2. Install the package and both Apps

Check the installed version with `& $py -m pip show origin-mcp`. Check for
existing Start or Stop folders in `%LOCALAPPDATA%\OriginLab\Apps`.

For a **new installation**, run each command only after the previous succeeds:

```powershell
& $py -m pip install origin-mcp
& $py -m origin_mcp install-origin-app
```

For an **upgrade**, have the user click **Origin MCP Bridge Stop** if running
and close clients using the environment. If the current agent runs in that
client, provide the commands to run after closing it. Preserve any local edits
to the two App folders before replacing them. From 0.1.5 onward run:

```powershell
& $py -m origin_mcp upgrade
```

For older releases or an existing App without a server installation, upgrade
the server first. Only after pip succeeds, refresh the App folders:

```powershell
& $py -m pip install --upgrade origin-mcp
& $py -m origin_mcp install-origin-app --force
```

Verify the installed package with `& $py -c "import origin_mcp; print(origin_mcp.__version__)"`.
Keep the two printed mkOPX commands for first registration. If a command fails,
report the failing command and relevant error before attempting recovery.

## 3. Configure the client

Merge the origin entry into the client's existing user configuration. Preserve
unrelated servers and environment variables. Set command to the absolute value
of $py and args to `["-m", "origin_mcp"]`. JSON clients such as Cursor use
`mcpServers.origin`; escape backslashes in JSON. The default compact profile
requires no environment variables.

Client-specific instructions are available for
[Codex](https://raw.githubusercontent.com/Ge-Shun/origin-mcp/main/docs/agentic/origin-mcp-bootstrap-codex.md)
and [Claude](https://raw.githubusercontent.com/Ge-Shun/origin-mcp/main/docs/agentic/origin-mcp-bootstrap-claude.md).

## 4. Register and start the bridge

Ask the user to open Origin. For first registration, run both printed mkOPX
commands in the Origin Command Window, then drag both generated OPX files into
Origin. See the [registration guide](https://github.com/Ge-Shun/origin-mcp/blob/main/docs/origin-ui-buttons.md).
For already registered buttons, restart Origin after updating the App folders.
Click **Origin MCP Bridge Start** once per session. The first start can install
dependencies into Origin Python. Set ORIGIN_MCP_INSTALL_MISSING=0 before
launching Origin if the user wants to manage these dependencies manually.

If registration is unavailable, run this in Origin's Python Console:

```python
import os, runpy
from pathlib import Path

app = Path(os.environ["LOCALAPPDATA"]) / "OriginLab/Apps/Origin MCP Bridge Start"
runpy.run_path(str(app / "start_bridge.py"), run_name="__main__")
```

## 5. Verify

Run `& $py -m origin_mcp status`. Confirm the bridge is reachable and compare
server and bridge versions. Reconnect the MCP client and check that origin tools
appear. For troubleshooting or an explicit request, run
`& $py -m origin_mcp doctor --ping-origin`. Avoid creating sample projects
during setup. Report completed steps, versions and any pending user actions.

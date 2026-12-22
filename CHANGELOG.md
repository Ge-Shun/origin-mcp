# Changelog

## 0.1.5

- Fix repeated dependency installs on Origin installations whose writable
  site-packages directory is outside embedded Python's search path (#32).
  Check package discovery again after pip reports success.
- Keep the MCP SDK on 1.x so fresh installations can import FastMCP.
- Show the server and live bridge versions in status and doctor. Report
  mismatches in both human-readable and JSON diagnostics.
- Install from PyPI using the AI setup guide without downloading the repository.
- Refresh the Python package and both registered Apps with
  `python -m origin_mcp upgrade` starting with this release.

### Upgrading from 0.1.4 or earlier

Stop the bridge and close MCP clients using the environment. Back up any
customizations to the Start and Stop App folders. Use the client's Python:

```powershell
python -m pip install --upgrade origin-mcp
python -m origin_mcp install-origin-app --force
```

Restart Origin and the MCP client, click **Origin MCP Bridge Start**, then
run `python -m origin_mcp doctor --ping-origin` to verify both versions.

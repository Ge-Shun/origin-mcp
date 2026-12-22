# Changelog

## 0.1.6

### Changes to existing workflows

- Named table plots now stop before importing data if the graph already exists.
  Use `on_conflict="create_new"` for a copy or `on_conflict="replace"` to
  redraw a supported graph in place. FigureSpec uses `runtime.on_conflict`.
- New table plots default to Nature styling. A supplied template keeps its own
  styling unless you explicitly choose another mode. Set
  `ORIGIN_MCP_DEFAULT_STYLE=origin_default` for Origin styling.
- The legacy palette name `nature` now maps to `lcpmgh_auto`. Colors follow the
  series count. Specify a palette ID to keep colors fixed across figures.

### Scientific plotting and data handling

- Export single-column (89 mm) and double-column (183 mm) PNGs directly from
  `origin_plot`, `origin_plot_auto` or FigureSpec at 300, 600 or 1200 dpi.
  Journal profiles scale typography, line widths and markers for print.
- Improve scientific labels, grouped legends and merged panel lettering.
  Apply Chart Atlas styling once and check plotted colors against the selected palette.
- Preserve untouched worksheet cells during partial writes and respect column
  index zero when selecting uncertainties for weighted fits.

### Upgrading from 0.1.5

Stop the bridge and close MCP clients using this Python environment. Back up
any local edits to the Start and Stop Apps, then run `python -m origin_mcp upgrade`.
Restart Origin and the MCP client, start the bridge and run `origin-mcp status`
to verify that both versions are 0.1.6.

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

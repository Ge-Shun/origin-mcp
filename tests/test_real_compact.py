"""Opt-in Origin integration tests over the same stdio interface used by AI clients.

Start a fresh test instance with the rebuilt bridge. These tests add a workbook
and graphs to the open project and leave them available for inspection.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import uuid
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(
    os.environ.get("ORIGIN_MCP_TEST_LIVE") != "1",
    reason="Requires an isolated Origin project and a running bridge",
)
def test_compact_scientific_workflow() -> None:
    asyncio.run(_exercise_compact_tools())


async def _exercise_compact_tools() -> None:
    suffix = uuid.uuid4().hex[:8]
    book = f"Fit{suffix}"
    graph = f"Plot{suffix}"
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "origin_mcp"],
        env={**os.environ, "ORIGIN_MCP_TOOL_PROFILE": "compact", "PYTHONPATH": str(ROOT / "src")},
    )
    async with stdio_client(server) as streams, ClientSession(*streams) as session:
        await session.initialize()

        async def call(name, **params):
            result = await session.call_tool(name, params)
            assert not result.isError, result.content
            response = result.structuredContent or json.loads(result.content[0].text)
            assert response["ok"], response
            return response["data"]

        target = {"book_name": book, "sheet_name": "Data"}
        rows = [[1, 0, 1], [1, 1, 3], [1, 2, 5], [100, 3, 30]]
        await call(
            "origin_write_worksheet",
            **target,
            columns=["Uncertainty", "Xval", "Yval"],
            rows=rows,
            create=True,
        )
        for error_column in [0, "Uncertainty"]:
            fit = await call(
                "origin_run_analysis",
                analysis="linear_fit",
                worksheet=f"[{book}]Data",
                x_col=1,
                y_col=2,
                options={"y_error_col": error_column},
            )
            params = {v["path"]: v["value"] for v in fit["result"]["parameters"]}
            # Inverse-variance fit. Dropping the weights would give slope 8.9.
            assert params["Parameters.Slope.Value"] == pytest.approx(2.00229946346)

        await call("origin_write_worksheet", **target, rows=[[2]], columns=["Uncertainty"])
        data = await call("origin_read_worksheet", **target)
        rows[0][0] = 2
        assert data["columns"] == ["Uncertainty", "Xval", "Yval"]
        assert [[row[key] for key in data["columns"]] for row in data["rows"]] == rows

        table = {
            "path": str(ROOT / "examples/sample_data.csv"),
            "x_col": "time",
            "y_cols": ["signal_a", "signal_b"],
        }
        recommendation = await call("origin_recommend_chart", **table)
        assert recommendation["selected"]["kind"] == "line"
        plotted = await call("origin_plot_auto", graph_name=graph, **table)
        assert plotted["recommendation"]["selected"] == recommendation["selected"]
        name = plotted["graph"]["graph_name"]
        info = await call("origin_get_graph_info", graph_name=name)
        assert info["layers"][0]["plots_count"] == 2
        preview = await session.call_tool(
            "origin_view_graph", {"graph_name": name, "max_width": 640}
        )
        assert any(
            block.type == "image" and block.mimeType == "image/png" for block in preview.content
        )

        histogram = await call(
            "origin_plot",
            path=table["path"],
            kind="histogram",
            selected_cols=["signal_a"],
            graph_name=f"Hist{suffix}",
        )
        counts = await call("origin_get_graph_info", graph_name=histogram["graph"]["graph_name"])
        lower, upper, step = counts["layers"][0]["axes"]["y"]["limits"]
        assert lower == 0 and upper >= 2
        assert step >= 1 and step == int(step)

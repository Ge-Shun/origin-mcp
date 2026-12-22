"""Behavioural tests for chart routing and range/template plotting."""

from __future__ import annotations

from pathlib import Path

import pytest

from origin_mcp.errors import OriginOperationError
from origin_mcp.origin_client import OriginClient


def _xy_csv(tmp_path: Path) -> Path:
    path = tmp_path / "data.csv"
    path.write_text("x,y1,y2\n1,4,9\n2,5,8\n3,6,7\n", encoding="utf-8")
    return path


# -- recommend_chart / chart_atlas_route (pure routing) -------------------


def test_recommend_chart_returns_selection(fake_client: OriginClient, tmp_path: Path) -> None:
    result = fake_client.recommend_chart(path=_xy_csv(tmp_path))

    assert "selected" in result
    assert "candidates" in result
    assert result["candidates"]


def test_recommend_chart_rejects_empty(fake_client: OriginClient, tmp_path: Path) -> None:
    empty = tmp_path / "empty.csv"
    empty.write_text("x,y\n", encoding="utf-8")
    with pytest.raises(OriginOperationError):
        fake_client.recommend_chart(path=empty)


def test_chart_atlas_route_resolves_intent(fake_client: OriginClient) -> None:
    route = fake_client.chart_atlas_route(intent="correlation", columns=["x", "y"])

    assert route["intent"]
    assert route["input_columns"] == ["x", "y"]


def test_chart_atlas_route_warns_on_matrix_misroute(fake_client: OriginClient) -> None:
    route = fake_client.chart_atlas_route(intent="correlation", columns=["x"], matrix=True)

    assert route.get("warnings")


# -- plot_range / batch ---------------------------------------------------


def test_plot_range_creates_plot(fake_client: OriginClient) -> None:
    graph = fake_client.plot_range(
        data_range="[Book1]Sheet1!(1,2)", template="line", graph_name="R1", title="T"
    )

    assert graph.graph_name
    page = fake_client.op.graphs[-1]
    assert len(page[0].plots) == 1


def test_plot_range_rejects_empty_range(fake_client: OriginClient) -> None:
    with pytest.raises(OriginOperationError):
        fake_client.plot_range(data_range="   ")


def test_batch_plot_from_template(fake_client: OriginClient, tmp_path: Path) -> None:
    result = fake_client.batch_plot_from_template(
        data_ranges=["[Book1]Sheet1!(1,2)", "[Book1]Sheet1!(1,3)"],
        template="line",
        output_dir=tmp_path,
    )

    assert result["count"] == 2
    assert all(Path(g["export_path"]).exists() for g in result["graphs"])


# -- list_graph_templates -------------------------------------------------


def test_list_graph_templates_builtin(fake_client: OriginClient) -> None:
    result = fake_client.list_graph_templates()

    assert "line" in result["builtin"]
    assert "ternary" in result["builtin"]
    assert result["discovered"] == []


def test_list_graph_templates_discovers_files(fake_client: OriginClient, tmp_path: Path) -> None:
    (tmp_path / "custom.otp").write_bytes(b"tmpl")
    (tmp_path / "ignored.txt").write_text("x", encoding="utf-8")

    result = fake_client.list_graph_templates(template_dir=tmp_path)

    names = {entry["name"] for entry in result["discovered"]}
    assert names == {"custom"}


def test_list_graph_templates_missing_dir(fake_client: OriginClient, tmp_path: Path) -> None:
    with pytest.raises(OriginOperationError):
        fake_client.list_graph_templates(template_dir=tmp_path / "nope")


def test_default_plot_config_limits_program_tree_scan(tmp_path: Path) -> None:
    program = tmp_path / "Origin"
    templates = program / "Templates" / "Graph"
    unrelated = program / "Python" / "site-packages"
    templates.mkdir(parents=True)
    unrelated.mkdir(parents=True)
    (program / "direct.otp").write_bytes(b"template")
    (templates / "nested.otpu").write_bytes(b"template")
    (unrelated / "hidden.otp").write_bytes(b"not a graph template")

    client = OriginClient()
    client._capabilities = {}

    class FakeOrigin:
        def path(self, path_type: str = "u") -> str:
            if path_type == "e":
                return str(program)
            return str(tmp_path / "missing")

    client._op = FakeOrigin()
    config = client.default_plot_config(max_templates=10)

    names = {item["name"] for item in config["templates"]["discovered"]}
    assert names == {"direct", "nested"}


# -- plot_table_by_id (plotxy route) -------------------------------------


def test_plot_table_by_id_plotxy_route(fake_client: OriginClient, tmp_path: Path) -> None:
    worksheet, graph, command = fake_client.plot_table_by_id(
        path=_xy_csv(tmp_path),
        plot_type_id=200,
        template="line",
        selected_cols=["x", "y1"],
        graph_name="ById",
    )

    assert worksheet.columns == ["x", "y1", "y2"]
    assert command["command"] == "plotxy"
    assert command["plot_type_id"] == 200
    assert graph.template == "line"


@pytest.mark.parametrize("kind", ["scatter", "line", "line_symbol"])
def test_multi_y_uses_origin_group_styles(fake_client, tmp_path, kind):
    fake_client.plot_table(
        path=_xy_csv(tmp_path),
        style_mode="origin_default",
        kind=kind,
        x_col="x",
        y_cols=["y1", "y2"],
    )
    assert fake_client.op.graphs[-1][0].grouped


def test_explicit_palette_colors_without_changing_template(fake_client, tmp_path):
    _, graph = fake_client.plot_table(
        path=_xy_csv(tmp_path), kind="line", style_mode="origin_default", palette_name="nature"
    )
    plots = fake_client.op.graphs[-1][0].plot_list()
    assert [p.color for p in plots] == fake_client._named_palette("nature")[:2]
    assert graph.style_mode == "origin_default"


def test_invalid_plot_palette_fails_before_import(fake_client, tmp_path):
    with pytest.raises(OriginOperationError, match="Unsupported palette"):
        fake_client.plot_table(path=_xy_csv(tmp_path), kind="line", palette_name="bad-name")
    assert not fake_client.op.books
    assert not fake_client.op.graphs


def test_default_nature_and_environment_overrides(fake_client, tmp_path, monkeypatch):
    path = _xy_csv(tmp_path)
    monkeypatch.delenv("ORIGIN_MCP_DEFAULT_STYLE", raising=False)
    monkeypatch.setenv("ORIGIN_MCP_NATURE_PALETTE", "nature")
    _, graph = fake_client.plot_table(path=path, kind="line")
    assert graph.style_mode == "nature"
    assert graph.visual_defaults["palette_name"]["value"].startswith("lcpmgh_002_")
    _, graph = fake_client.plot_table(path=path, kind="line", template="line")
    assert graph.style_mode == "template"
    monkeypatch.setenv("ORIGIN_MCP_DEFAULT_STYLE", "origin_default")
    _, graph = fake_client.plot_table(path=path, kind="line")
    assert graph.style_mode == "origin_default"
    _, graph = fake_client.plot_table(
        path=path, kind="line", template="line", style_mode="nature", palette_name="lcpmgh_auto"
    )
    assert graph.style_mode == "nature"
    assert graph.visual_defaults["palette_name"]["requested"] == "lcpmgh_auto"


@pytest.mark.parametrize("palette", [None, "nature", "lcpmgh_auto"])
def test_auto_palette_diagnostics(fake_client, tmp_path, palette):
    result = fake_client.plot_auto(
        path=_xy_csv(tmp_path), x_col="x", y_cols=["y1", "y2"], palette_name=palette
    )
    assert (
        result["diagnostics"]["palette_name"]
        == result["graph"]["visual_defaults"]["palette_name"]["value"]
        == "lcpmgh_002_001"
    )
    assert not [i for i in result["diagnostics"]["issues"] if "palette" in i["code"]]


def test_conflict_before_import(fake_client, tmp_path):
    page = fake_client.op.add_graph("Taken")
    args = dict(path=_xy_csv(tmp_path), kind="line", graph_name="Taken")
    with pytest.raises(OriginOperationError, match="create_new"):
        fake_client.plot_table(**args)
    assert not fake_client.op.books
    _, graph = fake_client.plot_table(**args, on_conflict="create_new")
    assert graph.graph_name != "Taken"
    assert not graph.visual_defaults["target"]["reused"]
    assert not page[0].plot_list()


def test_strict_template_binding(fake_client, tmp_path, monkeypatch):
    for method in ("format_graph", "_apply_smart_visual_defaults", "apply_nature_style"):
        monkeypatch.setattr(fake_client, method, lambda *a, **kw: pytest.fail("template restyled"))
    fake_client.plot_table(
        path=_xy_csv(tmp_path), kind="line", template="line", style_mode="template"
    )
    assert len(fake_client.op.graphs[-1][0].plot_list()) == 2


def test_atlas_styles_once(fake_client, tmp_path, monkeypatch):
    from unittest.mock import Mock

    apply = Mock(wraps=fake_client.apply_nature_style)
    monkeypatch.setattr(fake_client, "apply_nature_style", apply)
    monkeypatch.setattr(fake_client, "_atlas_linear_fit", lambda **kw: {})
    result = fake_client.plot_chart_atlas(
        path=_xy_csv(tmp_path), intent="correlation", x_col="x", y_cols=["y1"]
    )
    apply.assert_called_once()
    assert result["style"]["palette_name"] == result["diagnostics"]["palette_name"]

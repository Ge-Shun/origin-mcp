from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from origin_mcp.chart_router import profile_table, recommend_chart
from origin_mcp.errors import OriginOperationError
from origin_mcp.origin_client import OriginClient


def _selected(df: pd.DataFrame, intent: str | None = None) -> dict[str, object]:
    return recommend_chart(profile_table(df), intent=intent)["selected"]


def test_recommends_time_series_for_date_and_numeric_values() -> None:
    df = pd.DataFrame(
        {
            "date": ["2026-01-01", "2026-01-02", "2026-01-03"],
            "signal": [1.0, 1.5, 2.0],
        }
    )

    selected = _selected(df)

    assert selected["chart"] == "time_series"
    assert selected["kind"] == "line"
    assert selected["x_col"] == "date"


def test_recommends_scatter_for_paired_numeric_relationship() -> None:
    df = pd.DataFrame({"dose": [0, 1, 2, 3], "response": [0.1, 0.4, 0.7, 0.9]})

    selected = _selected(df, intent="correlation")

    assert selected["chart"] == "scatter"
    assert selected["kind"] == "scatter"
    assert selected["x_col"] == "dose"
    assert selected["y_cols"] == ["response"]


def test_recommends_column_for_categorical_summary() -> None:
    df = pd.DataFrame(
        {
            "treatment": ["control", "drug"],
            "mean_response": [0.2, 0.8],
        }
    )

    selected = _selected(df, intent="comparison")

    assert selected["chart"] == "column"
    assert selected["kind"] == "column"
    assert selected["x_col"] == "treatment"
    assert selected["y_cols"] == ["mean_response"]


def test_recommends_box_for_categorical_observations() -> None:
    df = pd.DataFrame(
        {
            "condition": ["a", "a", "a", "b", "b", "b"],
            "signal": [1.0, 1.2, 0.9, 2.0, 1.8, 2.2],
        }
    )

    selected = _selected(df, intent="distribution")

    assert selected["chart"] == "box"
    assert selected["plot_type_id"] == 206
    assert selected["x_col"] == "condition"
    assert selected["y_cols"] == ["signal"]


def test_recommends_stacked_bar_for_categorical_composition() -> None:
    df = pd.DataFrame(
        {
            "sample": ["s1", "s2", "s3"],
            "phase_a": [0.2, 0.4, 0.3],
            "phase_b": [0.8, 0.6, 0.7],
        }
    )

    selected = _selected(df, intent="composition")

    assert selected["chart"] == "stacked_bar"
    assert selected["plot_type_id"] == 216
    assert selected["selected_cols"] == ["sample", "phase_a", "phase_b"]


def test_recommends_error_bar_when_error_column_is_present() -> None:
    df = pd.DataFrame(
        {
            "dose": [0, 1, 2],
            "mean": [0.2, 0.5, 0.8],
            "stderr": [0.03, 0.04, 0.05],
        }
    )

    selected = recommend_chart(
        profile_table(df),
        intent="effect_size",
        x_col="dose",
        y_cols=["mean"],
        y_error_col="stderr",
    )["selected"]

    assert selected["chart"] == "error_bar"
    assert selected["plot_type_id"] == 231
    assert selected["selected_cols"] == ["dose", "mean", "stderr"]


def test_recommends_bubble_for_size_encoded_relationship() -> None:
    df = pd.DataFrame(
        {
            "x": [0, 1, 2, 3],
            "y": [0.1, 0.4, 0.7, 0.9],
            "size": [5, 10, 20, 40],
        }
    )

    selected = _selected(df, intent="bubble")

    assert selected["chart"] == "bubble"
    assert selected["plot_type_id"] == 193
    assert selected["selected_cols"] == ["x", "y", "size"]


def test_recommends_bubble_color_mapped_for_size_and_color_values() -> None:
    df = pd.DataFrame(
        {
            "x": [0, 1, 2, 3],
            "y": [0.1, 0.4, 0.7, 0.9],
            "size": [5, 10, 20, 40],
            "intensity": [100, 120, 140, 160],
        }
    )

    selected = _selected(df, intent="color_mapped")

    assert selected["chart"] == "bubble_color_mapped"
    assert selected["plot_type_id"] == 248
    assert selected["selected_cols"] == ["x", "y", "size", "intensity"]


def test_recommends_candlestick_for_ohlc_columns() -> None:
    df = pd.DataFrame(
        {
            "date": ["2026-01-01", "2026-01-02"],
            "open": [10.0, 11.0],
            "high": [12.0, 13.0],
            "low": [9.0, 10.0],
            "close": [11.0, 12.0],
        }
    )

    selected = _selected(df)

    assert selected["chart"] == "candlestick"
    assert selected["plot_type_id"] == 221
    assert selected["selected_cols"] == ["date", "open", "high", "low", "close"]


def test_recommends_ternary_for_compositional_triplets() -> None:
    df = pd.DataFrame(
        {
            "ternary_a": [0.6, 0.5, 0.3],
            "ternary_b": [0.3, 0.2, 0.4],
            "ternary_c": [0.1, 0.3, 0.3],
        }
    )

    selected = _selected(df, intent="composition")

    assert selected["chart"] == "ternary"
    assert selected["plot_type_id"] == 245


def test_recommends_histogram_for_single_numeric_column() -> None:
    df = pd.DataFrame({"value": [1, 2, 2, 3, 5, 8]})

    selected = _selected(df, intent="histogram")

    assert selected["chart"] == "histogram"
    assert selected["plot_type_id"] == 219


def test_recommends_contour_for_regular_xyz_grid() -> None:
    df = pd.DataFrame(
        {
            "x": [0, 0, 1, 1],
            "y": [0, 1, 0, 1],
            "z": [0.1, 0.2, 0.3, 0.4],
        }
    )

    selected = _selected(df, intent="matrix")

    assert selected["chart"] == "contour"
    assert selected["plot_type_id"] == 243
    assert selected["selected_cols"] == ["x", "y", "z"]


def test_recommends_network_matrix_for_source_target_data() -> None:
    df = pd.DataFrame(
        {
            "source": ["a", "a", "b"],
            "target": ["b", "c", "c"],
            "weight": [1.0, 0.5, 0.75],
        }
    )

    selected = _selected(df, intent="network")

    assert selected["chart"] == "network_matrix"
    assert selected["kind"] == "heatmap"
    assert selected["selected_cols"] == ["source", "target", "weight"]
    assert selected["warnings"] == ["network_graph_not_yet_wrapped"]


def test_origin_client_recommend_chart_reads_csv(tmp_path: Path) -> None:
    path = tmp_path / "signals.csv"
    path.write_text("time,signal_a,signal_b\n0,0.1,0.2\n1,0.4,0.5\n", encoding="utf-8")

    result = OriginClient().recommend_chart(path, intent="time_series")

    assert result["selected"]["chart"] == "multi_series_line"
    assert result["selected"]["kind"] == "line"
    assert result["profile"]["row_count"] == 2


@pytest.mark.parametrize("time", ["time", "Time (s)", "时间（秒）", "elapsed_time_ms"])
def test_ordered_numeric_time_keeps_all_signals(time):
    df = pd.DataFrame({time: [0, 1, 2], "velocity": [2, 4, 8], "efficiency": [1, 2, 4]})
    assert profile_table(df).error_columns == []
    assert _selected(df)["kind"] == "line"
    assert _selected(df)["y_cols"] == ["velocity", "efficiency"]
    scatter = _selected(df, "correlation")
    assert scatter["kind"] == "scatter"
    assert scatter["y_cols"] == ["velocity", "efficiency"]


def test_single_signal_respects_order_and_explicit_intent():
    df = pd.DataFrame({"time": [0, 2, 1], "signal": [3, 2, 1]})
    assert _selected(df)["kind"] == "scatter"
    assert _selected(df, "line")["kind"] == "line"
    assert _selected(df.sort_values("time"))["kind"] == "line"


@pytest.mark.parametrize("bad", [-1, 2, "unknown"])
def test_invalid_selection_does_not_silently_choose_another_column(bad):
    profile = profile_table(pd.DataFrame({"x": [0, 1], "signal": [1, 2]}))
    with pytest.raises(OriginOperationError, match="zero-based"):
        recommend_chart(profile, y_cols=["signal", bad])

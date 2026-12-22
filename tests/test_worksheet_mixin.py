"""Behavioural tests for ``_WorksheetMixin`` against the in-memory fake Origin.

These exercise bounded reads, direct cell writes, and pandas-backed transforms
that previously only ran under live Origin validation.
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest
from fake_origin import FakeOp

from origin_mcp.errors import OriginOperationError
from origin_mcp.origin_client import OriginClient

# -- read / write ---------------------------------------------------------


def test_read_worksheet_windows_rows(fake_client: OriginClient, sample_df: pd.DataFrame) -> None:
    fake_client.op.add_book("Data", sample_df)

    result = fake_client.read_worksheet(start_row=1, max_rows=2)

    assert result["total_rows"] == 4
    assert result["returned_rows"] == 2
    assert result["columns"] == ["x", "y"]
    assert [row["x"] for row in result["rows"]] == [2, 3]
    sheet = fake_client.op.find_sheet("w", "Data")
    assert sheet is not None and sheet.to_df_calls == 0


def test_read_worksheet_selects_columns(fake_client: OriginClient, sample_df: pd.DataFrame) -> None:
    fake_client.op.add_book("Data", sample_df)

    result = fake_client.read_worksheet(columns=["y"])

    assert result["columns"] == ["y"]
    assert all(set(row) == {"y"} for row in result["rows"])


def test_blank_long_names_fall_back_to_origin_short_names(
    fake_client: OriginClient,
) -> None:
    sheet = fake_client.op.add_book("Data", pd.DataFrame({"first": [1, 2], "second": [3, 4]}))
    sheet.get_labels = lambda kind="L": ["", ""] if kind == "L" else ["A", "B"]

    result = fake_client.read_worksheet(columns=["B"])
    cell = fake_client.get_cell_value(row=0, column="A")
    fake_client.set_cell_value(row=1, column="B", value=99)

    assert result["columns"] == ["B"]
    assert result["rows"] == [{"B": 3}, {"B": 4}]
    assert cell["column"] == "A"
    assert cell["value"] == 1
    assert sheet.to_df().iloc[1, 1] == 99


def test_duplicate_long_names_use_later_columns_short_name(fake_client: OriginClient) -> None:
    sheet = fake_client.op.add_book("Data", pd.DataFrame({"first": [1], "second": [2]}))
    sheet.get_labels = lambda kind="L": ["Signal", "Signal"] if kind == "L" else ["A", "B"]

    result = fake_client.read_worksheet()

    assert result["columns"] == ["Signal", "B"]
    assert result["rows"] == [{"Signal": 1, "B": 2}]


@pytest.mark.parametrize(
    "kwargs",
    [{"start_row": -1}, {"max_rows": 0}, {"max_rows": 10_001}],
)
def test_read_worksheet_validates_bounds(
    fake_client: OriginClient, sample_df: pd.DataFrame, kwargs: dict[str, int]
) -> None:
    fake_client.op.add_book("Data", sample_df)
    with pytest.raises(OriginOperationError):
        fake_client.read_worksheet(**kwargs)


@pytest.mark.parametrize("create", [False, True])
def test_partial_write_preserves_neighbors(fake_client, monkeypatch, create):
    sheet = fake_client.op.add_book("Out", pd.DataFrame({"a": [1, 2], "b": [3, 4]}))

    # Origin's from_df writes a rectangle, while FakeWorksheet normally replaces the frame.
    def write_block(df, c1=0):
        sheet.from_list2([df["a"].tolist()], col=c1)

    monkeypatch.setattr(sheet, "from_df", write_block)
    fake_client.write_worksheet(rows=[{"a": 42}], book_name="Out", create=create)
    assert sheet.to_df().to_dict("list") == {"a": [42, 2], "b": [3, 4]}


def test_new_sheet_can_trim_template_columns(fake_client, monkeypatch):
    trims = []
    monkeypatch.setattr(fake_client, "_trim_worksheet_columns", lambda wks, n: trims.append(n))
    fake_client.write_worksheet(rows=[{"a": 42}], create=True)
    assert trims == [1]


def test_unsupported_offset_never_retries_from_column_zero(fake_client, monkeypatch):
    sheet = fake_client.op.add_book("Out", pd.DataFrame({"a": [1]}))
    writes = []
    monkeypatch.setattr(sheet, "from_df", lambda df: writes.append(df))
    with pytest.raises(OriginOperationError, match="start_col"):
        fake_client.write_worksheet(rows=[{"b": 42}], book_name="Out", start_col=1)
    assert not writes


def test_write_worksheet_rejects_empty(fake_client: OriginClient) -> None:
    with pytest.raises(OriginOperationError):
        fake_client.write_worksheet(rows=[], create=True)


def test_worksheet_info_reports_columns(fake_client: OriginClient, sample_df: pd.DataFrame) -> None:
    fake_client.op.add_book("Data", sample_df)

    info = fake_client.worksheet_info()

    assert info["columns_count"] == 2
    assert info["rows"] == 4
    assert info["labels"]["L"] == ["x", "y"]


def test_sort_worksheet_orders_descending(fake_client: OriginClient) -> None:
    fake_client.op.add_book("Data", pd.DataFrame({"x": [3, 1, 2], "y": [1, 2, 3]}))

    result = fake_client.sort_worksheet(by="x", ascending=False)

    assert result["sorted_by"] == "x"
    sheet = fake_client.op.find_sheet("w", "Data")
    assert sheet is not None and sheet.to_df()["x"].tolist() == [3, 2, 1]


# -- cells ----------------------------------------------------------------


def test_get_cell_value_reads(fake_client: OriginClient, sample_df: pd.DataFrame) -> None:
    fake_client.op.add_book("Data", sample_df)

    result = fake_client.get_cell_value(row=2, column="y")

    assert result["column"] == "y"
    assert result["value"] == 30.0


def test_get_cell_value_out_of_range(fake_client: OriginClient, sample_df: pd.DataFrame) -> None:
    fake_client.op.add_book("Data", sample_df)
    with pytest.raises(OriginOperationError):
        fake_client.get_cell_value(row=99, column=0)


def test_set_cell_value_writes(fake_client: OriginClient, sample_df: pd.DataFrame) -> None:
    fake_client.op.add_book("Data", sample_df)

    fake_client.set_cell_value(row=0, column="x", value=999)

    sheet = fake_client.op.find_sheet("w", "Data")
    assert sheet is not None and sheet.to_df()["x"].tolist()[0] == 999
    assert sheet is not None and sheet.from_df_calls == 0


def test_get_cell_value_returns_none_for_nan(fake_client: OriginClient) -> None:
    fake_client.op.add_book("Data", pd.DataFrame({"x": [math.nan, 2.0]}))

    result = fake_client.get_cell_value(row=0, column="x")

    assert result["value"] is None


# -- structural edits -----------------------------------------------------


def test_delete_columns_removes(fake_client: OriginClient) -> None:
    fake_client.op.add_book("Data", pd.DataFrame({"a": [1], "b": [2], "c": [3]}))

    result = fake_client.delete_columns(columns=["b"])

    assert result["deleted_columns"] == ["b"]
    assert result["worksheet"]["columns"] == ["a", "c"]


def test_clear_worksheet_keeps_columns(fake_client: OriginClient, sample_df: pd.DataFrame) -> None:
    fake_client.op.add_book("Data", sample_df)

    result = fake_client.clear_worksheet(keep_columns=True)

    assert result["kept_columns"] is True
    assert result["worksheet"]["columns"] == ["x", "y"]
    assert result["worksheet"]["rows"] == 0


def test_clear_worksheet_drops_columns(fake_client: OriginClient, sample_df: pd.DataFrame) -> None:
    fake_client.op.add_book("Data", sample_df)

    result = fake_client.clear_worksheet(keep_columns=False)

    assert result["worksheet"]["columns"] == []


def test_diagnose_worksheet_flags_missing_and_constant(fake_client: OriginClient) -> None:
    df = pd.DataFrame(
        {
            "all_null": [math.nan, math.nan, math.nan],
            "constant": [5, 5, 5],
            "label": ["a", "b", "c"],
        }
    )
    fake_client.op.add_book("Data", df)

    report = fake_client.diagnose_worksheet()

    codes = {issue["code"] for issue in report["issues"]}
    assert "all_null_column" in codes
    assert "non_numeric_column" in codes


# -- export ---------------------------------------------------------------


def test_export_worksheet_csv(
    fake_client: OriginClient, sample_df: pd.DataFrame, tmp_path: Path
) -> None:
    fake_client.op.add_book("Data", sample_df)
    out = tmp_path / "export.csv"

    result = fake_client.export_worksheet_csv(path=out)

    assert Path(result["path"]).exists()
    assert result["rows"] == 4
    written = pd.read_csv(out)
    assert list(written.columns) == ["x", "y"]


def test_export_worksheet_csv_refuses_overwrite(
    fake_client: OriginClient, sample_df: pd.DataFrame, tmp_path: Path
) -> None:
    fake_client.op.add_book("Data", sample_df)
    out = tmp_path / "export.csv"
    out.write_text("existing", encoding="utf-8")
    with pytest.raises(OriginOperationError):
        fake_client.export_worksheet_csv(path=out, overwrite=False)


# -- import (file -> worksheet) ------------------------------------------


def test_import_table_loads_csv(fake_client: OriginClient, tmp_path: Path) -> None:
    csv = tmp_path / "in.csv"
    csv.write_text("a,b\n1,2\n3,4\n", encoding="utf-8")

    ref = fake_client.import_table(path=csv, book_name="Imported")

    assert ref.columns == ["a", "b"]
    assert ref.rows == 2


def test_import_table_rejects_empty_file(fake_client: OriginClient, tmp_path: Path) -> None:
    csv = tmp_path / "empty.csv"
    csv.write_text("a,b\n", encoding="utf-8")
    with pytest.raises(OriginOperationError):
        fake_client.import_table(path=csv)


def test_data_connector_lifecycle(fake_client: OriginClient, tmp_path: Path) -> None:
    source = tmp_path / "source.csv"
    source.write_text("x,y\n1,2\n", encoding="utf-8")

    connected = fake_client.connect_data_source(
        str(source),
        book_name="Connected",
        dctype="CSV",
        selection="table-one",
    )
    assert connected["connector"]["connected"] is True
    assert connected["connector"]["selection"] == "table-one"

    updated = fake_client.update_connector(
        book_name="Connected",
        selection="table-two",
        post_import_script="col(C)=col(A)+col(B)",
        import_options="header:=1",
        flags=3,
        auto_refresh=True,
        refresh=True,
    )
    assert updated["refreshed"] is True
    assert updated["connector"]["selection"] == "table-two"
    assert updated["connector"]["post_import_script"] == "col(C)=col(A)+col(B)"
    assert updated["connector"]["import_options"] == "header:=1"
    assert updated["connector"]["flags"] == 3
    assert updated["connector"]["auto_refresh"] == 1

    refreshed = fake_client.refresh_connector(book_name="Connected")
    assert refreshed["refreshed"] is True

    selected = fake_client.connect_selection("table-three", book_name="Connected")
    assert selected["worksheet"]["sheet_name"] == "table-three"
    assert selected["connector"]["selection"] == "table-three"

    disconnected = fake_client.disconnect_connector(
        mode="sheet", book_name="Connected", sheet_name="table-three"
    )
    assert disconnected["connected"] is False


def test_connect_data_source_accepts_windows_file_uri(
    fake_client: OriginClient, tmp_path: Path
) -> None:
    source = tmp_path / "source data.csv"
    source.write_text("x,y\n1,2\n", encoding="utf-8")

    connected = fake_client.connect_data_source(
        source.resolve().as_uri(),
        book_name="URI Connected",
        dctype="CSV",
    )

    assert connected["connector"]["source"] == str(source.resolve())


def test_connector_info_reports_unconnected_sheet(
    fake_client: OriginClient, sample_df: pd.DataFrame
) -> None:
    fake_client.op.add_book("Data", sample_df)

    info = fake_client.connector_info(book_name="Data")

    assert info["connected"] is False


def test_connector_operations_require_existing_connector(
    fake_client: OriginClient, sample_df: pd.DataFrame
) -> None:
    fake_client.op.add_book("Data", sample_df)

    with pytest.raises(OriginOperationError) as excinfo:
        fake_client.refresh_connector(book_name="Data")

    assert excinfo.value.error_code == "data_connector_not_found"


def test_refresh_all_connectors_selects_scope(fake_client: OriginClient) -> None:
    project = fake_client.refresh_all_connectors(scope="project")
    folder = fake_client.refresh_all_connectors(scope="folder")

    assert project["refreshed"] is True
    assert folder["refreshed"] is True
    scripts = [args[0] for name, args in fake_client.op.calls if name == "lt_exec"]
    assert scripts[-2].startswith("doc -e LBC")
    assert scripts[-1].startswith("doc -ef LBC")


# -- worksheet_not_found path --------------------------------------------


def test_find_sheet_missing_raises() -> None:
    client = OriginClient()
    client._op = FakeOp()  # no books
    with pytest.raises(OriginOperationError) as excinfo:
        client.read_worksheet(book_name="Nope", sheet_name="Sheet1")
    assert excinfo.value.error_code == "worksheet_not_found"


# -- calculated columns & labels -----------------------------------------


def test_append_table_extends_sheet(fake_client: OriginClient, tmp_path: Path) -> None:
    fake_client.op.add_book("Data", pd.DataFrame({"a": [1], "b": [2]}))
    extra = tmp_path / "more.csv"
    extra.write_text("c,d\n5,6\n", encoding="utf-8")

    ref = fake_client.append_table(path=extra, book_name="Data", start_col=2)

    assert ref.columns == ["c", "d"]


def test_add_calculated_column(fake_client: OriginClient) -> None:
    fake_client.op.add_book("Data", pd.DataFrame({"x": [1, 2]}))

    result = fake_client.add_calculated_column(
        column_name="z", formula="col(x)*2", book_name="Data"
    )

    assert result["column_name"] == "z"
    assert result["formula"] == "col(x)*2"
    sheet = fake_client.op.find_sheet("w", "Data")
    assert sheet is not None and "z" in sheet.to_df().columns


def test_add_calculated_columns_validates_specs(fake_client: OriginClient) -> None:
    fake_client.op.add_book("Data", pd.DataFrame({"x": [1, 2]}))
    with pytest.raises(OriginOperationError):
        fake_client.add_calculated_columns(columns=[{"name": "z"}], book_name="Data")


def test_set_column_labels_records(fake_client: OriginClient) -> None:
    sheet = fake_client.op.add_book("Data", pd.DataFrame({"x": [1], "y": [2]}))

    fake_client.set_column_labels(labels=["Time", "Signal"], label_type="L", book_name="Data")

    assert sheet.label_calls
    applied_labels, label_type, _offset = sheet.label_calls[0]
    assert applied_labels == ["Time", "Signal"]
    assert label_type == "L"


def test_set_column_designations_records(fake_client: OriginClient) -> None:
    sheet = fake_client.op.add_book("Data", pd.DataFrame({"x": [1], "y": [2]}))

    fake_client.set_column_designations(spec="XY", book_name="Data")

    assert sheet.designation_calls
    assert sheet.designation_calls[0][0] == "XY"

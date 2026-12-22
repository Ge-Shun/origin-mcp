from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import pytest

import origin_mcp.cli as cli
import origin_mcp.diagnostics as diagnostics
from origin_mcp.diagnostics import (
    EXIT_DEGRADED,
    EXIT_DIAGNOSTIC_ERROR,
    EXIT_HEALTHY,
    EXIT_NOT_RUNNING,
    classify_diagnostics,
    status_file_candidates,
)
from origin_mcp.errors import OriginBridgeError


def diagnostic_report(
    *,
    bridge_ok: bool,
    origin: dict[str, Any] | None = None,
    status_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "config": {"host": "127.0.0.1", "port": 47631, "timeout": 2.0},
        "bridge": (
            {"ok": True, "response": {"bridge": "origin-mcp-bridge"}}
            if bridge_ok
            else {
                "ok": False,
                "error_code": "origin_bridge_unavailable",
                "message": "connection refused",
            }
        ),
        "origin": origin,
        "status_file": {
            "path": r"C:\Temp\origin-mcp\status.json",
            "exists": status_data is not None,
            "readable": status_data is not None,
            "data": status_data,
        },
        "status_diagnostics": status_data or {},
        "log": {"enabled": True, "exists": False, "path": r"C:\Temp\bridge.log"},
        "recommendations": ["Click the Origin MCP Bridge Start App."],
    }


def test_cli_without_arguments_starts_mcp_server(monkeypatch: pytest.MonkeyPatch) -> None:
    called = False

    def fake_server_main() -> None:
        nonlocal called
        called = True

    monkeypatch.setattr("origin_mcp.server.main", fake_server_main)

    assert cli.main([]) == EXIT_HEALTHY
    assert called is True


def test_status_prints_human_summary(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    report = diagnostic_report(bridge_ok=True)
    monkeypatch.setattr(cli, "collect_diagnostics", lambda **_kwargs: report)

    exit_code = cli.main(["status"])
    output = capsys.readouterr().out

    assert exit_code == EXIT_HEALTHY
    assert "Origin MCP bridge: RUNNING" in output
    assert "Bridge: reachable" in output
    assert "Address: 127.0.0.1:47631" in output


def test_status_json_reports_not_running(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    report = diagnostic_report(bridge_ok=False)
    monkeypatch.setattr(cli, "collect_diagnostics", lambda **_kwargs: report)

    exit_code = cli.main(["status", "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == EXIT_NOT_RUNNING
    assert payload["state"] == "not_running"
    assert payload["exit_code"] == EXIT_NOT_RUNNING
    assert payload["diagnostics"]["bridge"]["ok"] is False


def test_doctor_forwards_ping_origin_and_reports_degraded(
    monkeypatch: pytest.MonkeyPatch,
    capsys,
) -> None:
    captured: dict[str, Any] = {}
    report = diagnostic_report(
        bridge_ok=True,
        origin={
            "ok": False,
            "error_code": "origin_operation_failed",
            "message": "Origin is busy",
        },
    )

    def fake_collect(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return report

    monkeypatch.setattr(cli, "collect_diagnostics", fake_collect)

    exit_code = cli.main(["doctor", "--ping-origin"])
    output = capsys.readouterr().out

    assert exit_code == EXIT_DEGRADED
    assert captured["ping_origin"] is True
    assert "Origin MCP doctor: DEGRADED" in output
    assert "Origin: failed (origin_operation_failed)" in output


def test_diagnostics_command_failure_has_stable_exit_code(
    monkeypatch: pytest.MonkeyPatch,
    capsys,
) -> None:
    def fail(**_kwargs: Any) -> dict[str, Any]:
        raise RuntimeError("bad configuration")

    monkeypatch.setattr(cli, "collect_diagnostics", fail)

    exit_code = cli.main(["doctor", "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == EXIT_DIAGNOSTIC_ERROR
    assert payload == {
        "state": "diagnostic_error",
        "exit_code": EXIT_DIAGNOSTIC_ERROR,
        "error_type": "RuntimeError",
        "message": "bad configuration",
    }


def test_collect_diagnostics_reuses_structured_recovery_actions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        diagnostics,
        "read_bridge_status",
        lambda _path=None: {"exists": False, "readable": False, "data": None},
    )
    monkeypatch.setattr(diagnostics, "active_log_path", lambda: None)

    def unavailable(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        raise OriginBridgeError("connection refused", "origin_bridge_unavailable")

    report = diagnostics.collect_diagnostics(request_fn=unavailable)

    assert report["next_actions"] == report["recommendations"]
    assert any("Start App" in action for action in report["next_actions"])


def test_status_candidates_include_installed_start_app(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    local_appdata = tmp_path / "LocalAppData"
    monkeypatch.setenv("LOCALAPPDATA", str(local_appdata))
    monkeypatch.setattr("origin_mcp.diagnostics.read_handshake", lambda: None)

    candidates = status_file_candidates()

    expected = (
        local_appdata
        / "OriginLab"
        / "Apps"
        / "Origin MCP Bridge Start"
        / "origin-bridge.status.txt"
    ).resolve()
    assert expected in candidates


def test_read_status_prefers_newest_conventional_candidate(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    older = tmp_path / "older.json"
    newer = tmp_path / "newer.json"
    older.write_text('{"message": "older"}', encoding="utf-8")
    newer.write_text('{"message": "newer"}', encoding="utf-8")
    os.utime(older, (1, 1))
    os.utime(newer, (2, 2))
    monkeypatch.setattr(diagnostics, "status_file_candidates", lambda _path=None: [older, newer])
    monkeypatch.setattr(
        diagnostics,
        "_configured_status_file_candidates",
        lambda _path=None: [],
    )

    result = diagnostics.read_bridge_status()

    assert result["path"] == str(newer)
    assert result["data"]["message"] == "newer"


@pytest.mark.parametrize(
    ("status_data", "expected_state", "expected_exit"),
    [
        ({"install_phase": "checking_dependencies"}, "starting", EXIT_DEGRADED),
        (
            {"install_phase": "failed", "last_error": "pip failed"},
            "failed",
            EXIT_DEGRADED,
        ),
        ({"running": False, "message": "stopped"}, "stopped", EXIT_NOT_RUNNING),
        (
            {"updated_at": "2026-01-01T00:00:00Z"},
            "stale",
            EXIT_NOT_RUNNING,
        ),
    ],
)
def test_classify_non_running_states(
    status_data: dict[str, Any],
    expected_state: str,
    expected_exit: int,
) -> None:
    report = diagnostic_report(bridge_ok=False, status_data=status_data)

    result = classify_diagnostics(
        report,
        now=datetime(2026, 1, 2, tzinfo=timezone.utc),
    )

    assert result["state"] == expected_state
    assert result["exit_code"] == expected_exit


@pytest.mark.parametrize("version,match", [(cli.__version__, True), ("0.1.4", False), (None, None)])
def test_live_bridge_version(version, match, tmp_path, monkeypatch, capsys):
    report = diagnostics.collect_diagnostics(
        request_fn=lambda *args, **kwargs: {"version": version},
        status_path=str(tmp_path / "missing.json"),
    )
    assert report["versions"] == {"server": cli.__version__, "bridge": version, "match": match}
    monkeypatch.setattr(cli, "collect_diagnostics", lambda **kwargs: report)
    assert cli.main(["status"]) == 0
    output = capsys.readouterr().out
    assert f"server {cli.__version__}" in output
    assert ("Version mismatch" in output) == (match is False)
    assert cli.main(["doctor", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["diagnostics"]["versions"] == report["versions"]


@pytest.mark.parametrize("pip_code,app_code", [(0, 0), (1, 0), (0, 2)])
def test_upgrade_reloads_updated_package(monkeypatch, pip_code, app_code):
    calls = []

    def stopped(*args, **kwargs):
        raise ConnectionRefusedError

    def run(command):
        calls.append(command)
        return cli.subprocess.CompletedProcess(command, pip_code if len(calls) == 1 else app_code)

    monkeypatch.setattr(cli.socket, "create_connection", stopped)
    monkeypatch.setattr(cli.subprocess, "run", run)
    assert cli.main(["upgrade"]) == (pip_code or app_code)
    expected = [[cli.sys.executable, "-m", "pip", "install", "--upgrade", "origin-mcp"]]
    if not pip_code:
        expected.append([cli.sys.executable, "-m", "origin_mcp", "install-origin-app", "--force"])
    assert calls == expected


def test_upgrade_refuses_live_bridge(monkeypatch):
    from contextlib import nullcontext

    monkeypatch.setattr(cli.socket, "create_connection", lambda *a, **kw: nullcontext())
    monkeypatch.setattr(cli.subprocess, "run", lambda *a: pytest.fail("unexpected install"))
    assert cli.main(["upgrade"]) == 1

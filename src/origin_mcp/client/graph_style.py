from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ..errors import OriginOperationError
from ..nature_style_profiles import resolve_nature_style_profile
from .base import _OriginClientBase

_SCREEN_STYLE_PROFILE = resolve_nature_style_profile("screen")
NATURE_LEGEND_FONT_SIZE = _SCREEN_STYLE_PROFILE.legend_font_size
NATURE_AXIS_TITLE_SIZE = _SCREEN_STYLE_PROFILE.axis_title_size
NATURE_TICK_LABEL_SIZE = _SCREEN_STYLE_PROFILE.tick_label_size
NATURE_ANNOTATION_FONT_SIZE = _SCREEN_STYLE_PROFILE.annotation_font_size


class _GraphStyleMixin(_OriginClientBase):
    """Style presets and graph quality diagnostics.

    Methods here apply opinionated styling (Nature-style, image panel) or
    evaluate the current graph against a QA checklist. They lean
    on graph editing helpers (``_find_or_active_graph``, ``_layer_plots``,
    ``_set_origin_property`` etc.) from :class:`_GraphFormattingMixin` via
    ``self.<helper>`` MRO dispatch.
    """

    def apply_nature_style(
        self,
        graph_name: str | None = None,
        layer_index: int | None = None,
        chart_type: str | None = None,
        page_width: float | None = None,
        page_height: float | None = None,
        output_profile: str = "screen",
        font_family: str = "Arial",
        axis_title_size: int | None = None,
        tick_label_size: int | None = None,
        legend_font_size: int | None = None,
        line_width: float | None = None,
        symbol_size: float | None = None,
        transparency: float = 0.0,
        tick_length: int | None = None,
        show_legend: bool = True,
        palette_role: str | list[str] | None = None,
        palette_name: str | None = None,
        differentiate_series: bool = True,
        run_diagnostics: bool = True,
    ) -> dict[str, Any]:
        profile = resolve_nature_style_profile(output_profile)
        explicit_style = {
            "axis_title_size": axis_title_size is not None,
            "tick_label_size": tick_label_size is not None,
            "legend_font_size": legend_font_size is not None,
            "line_width": line_width is not None,
            "symbol_size": symbol_size is not None,
            "tick_length": tick_length is not None,
        }
        axis_title_size = int(
            profile.axis_title_size if axis_title_size is None else axis_title_size
        )
        tick_label_size = int(
            profile.tick_label_size if tick_label_size is None else tick_label_size
        )
        legend_font_size = int(
            profile.legend_font_size if legend_font_size is None else legend_font_size
        )
        line_width = float(profile.line_width if line_width is None else line_width)
        symbol_size = float(profile.symbol_size if symbol_size is None else symbol_size)
        tick_length = int(profile.tick_length if tick_length is None else tick_length)
        if min(axis_title_size, tick_label_size, legend_font_size) <= 0:
            raise OriginOperationError("Nature font sizes must be positive.")
        if line_width <= 0 or symbol_size <= 0 or tick_length < 0:
            raise OriginOperationError(
                "Nature line_width and symbol_size must be positive; "
                "tick_length must be nonnegative."
            )
        graph = self._find_or_active_graph(graph_name)
        graph_name_actual = self._object_name(graph, default=graph_name or "")
        palette_name_actual = self._normalize_palette_name(
            palette_name,
            default="lcpmgh_auto" if profile.target_width_mm and not palette_role else "nature",
        )
        if page_width is not None:
            self._set_origin_property(graph, "width", page_width)
        if page_height is not None:
            self._set_origin_property(graph, "height", page_height)

        print_scale = None
        if profile.target_width_mm:
            self._activate_graph(graph, graph_name_actual)
            page_mm = self._safe_eval("page.width/page.resx*25.4")
            if not page_mm or not math.isfinite(page_mm) or page_mm <= 0:
                raise OriginOperationError("Cannot determine Origin graph page width for printing.")
            print_scale = profile.target_width_mm / page_mm
            if not explicit_style["axis_title_size"]:
                axis_title_size = max(1, round(9 / print_scale))
            if not explicit_style["tick_label_size"]:
                tick_label_size = max(1, round(8 / print_scale))
            if not explicit_style["legend_font_size"]:
                legend_font_size = max(1, round(8 / print_scale))
            if not explicit_style["tick_length"]:
                tick_length = max(1, round(2 / print_scale))

        indexes = self._selected_layer_indexes(graph, layer_index)
        total_plots = sum(
            len(self._layer_plots(self._graph_layer(graph, index))) for index in indexes
        )
        auto_palette = None
        if palette_name_actual == "lcpmgh_auto":
            palette_name_actual, _palette_meta = self._select_palette_for_count(total_plots)
            auto_palette = self._auto_palette_notice(total_plots, palette_name_actual)
        palette = self._named_palette(palette_name_actual)
        semantic_palette = self._named_semantic_palette(palette_name_actual)
        chart_style = self._nature_chart_style(chart_type, line_width, symbol_size)
        actual_line_width = chart_style["line_width"]
        actual_symbol_size = chart_style["symbol_size"]
        if print_scale:
            if explicit_style["line_width"]:
                actual_line_width = line_width
            elif actual_line_width is not None:
                actual_line_width = round((actual_line_width / 3) / print_scale, 2)
            if explicit_style["symbol_size"]:
                actual_symbol_size = symbol_size
            elif actual_symbol_size is not None:
                actual_symbol_size = round(4 / print_scale, 2)
        series_distinction = (
            self._nature_series_distinction(chart_type, total_plots)
            if differentiate_series
            else {
                "enabled": False,
                "strategy": "none",
                "assignments": [],
                "warning": None,
            }
        )
        actual_transparency = float(transparency)
        if not 0 <= actual_transparency <= 100:
            raise OriginOperationError("transparency must be between 0 and 100.")
        styled_plots = 0
        applied_roles: list[str] = []
        roles = self._palette_roles(palette_role, total_plots, palette_name_actual)
        safe_font = self._escape_labtalk(font_family)
        global_plot_index = 0
        for index in indexes:
            layer = self._graph_layer(graph, index)
            plots = self._layer_plots(layer)
            for plot in plots:
                if actual_line_width is not None:
                    self._set_nature_plot_line_width(plot, actual_line_width)
                if actual_symbol_size is not None:
                    self._set_nature_plot_symbol_size(plot, actual_symbol_size)
                if callable(getattr(plot, "set_cmd", None)):
                    self._set_plot_command(plot, f"-qf font({safe_font})")
                    if print_scale:
                        self._set_plot_command(plot, f"-qs {tick_label_size}")
                role = roles[global_plot_index]
                color = (
                    semantic_palette[role] if role else palette[global_plot_index % len(palette)]
                )
                self._set_origin_property(plot, "color", color)
                try:
                    self._set_origin_property(plot, "transparency", actual_transparency)
                except OriginOperationError:
                    pass
                if series_distinction["enabled"]:
                    distinction = series_distinction["assignments"][global_plot_index]
                    line_style = distinction.get("line_style")
                    if line_style is not None:
                        self._set_plot_command(plot, f"-d {line_style}")
                    symbol_kind = distinction.get("symbol_kind")
                    if symbol_kind is not None:
                        self._set_nature_plot_symbol_kind(plot, symbol_kind)
                applied_roles.append(role or f"category_{global_plot_index + 1}")
                global_plot_index += 1
            styled_plots += len(plots)

        script_parts = (
            [f'win -a "{self._escape_labtalk(graph_name_actual)}";'] if graph_name_actual else []
        )
        axis_width = round(0.6 / print_scale, 2) if print_scale else 1.5
        for index in indexes:
            layer = self._graph_layer(graph, index)
            x_title = self._nature_axis_title_text(layer, "x", safe_font)
            y_title = self._nature_axis_title_text(layer, "y", safe_font)
            plot_count = len(self._layer_plots(layer))
            script_parts.append(f"layer -s {index + 1};")
            if index == 0:
                script_parts.append("layer.color=color(white);")
            script_parts.extend(
                [
                    f"layer.x.label.font=font({safe_font});",
                    f"layer.y.label.font=font({safe_font});",
                    f"layer.x.ticklabel.font=font({safe_font});",
                    f"layer.y.ticklabel.font=font({safe_font});",
                    f"layer.x.label.pt={axis_title_size};",
                    f"layer.y.label.pt={axis_title_size};",
                    f"layer.x.ticklabel.pt={tick_label_size};",
                    f"layer.y.ticklabel.pt={tick_label_size};",
                    f"xb.font=font({safe_font});",
                    f"yl.font=font({safe_font});",
                    f'xb.text$="{x_title}";',
                    f'yl.text$="{y_title}";',
                    f"xb.fsize={axis_title_size};",
                    f"yl.fsize={axis_title_size};",
                    "layer.x.grid.show=0; layer.y.grid.show=0;",
                    "layer.x.ticks=10; layer.y.ticks=10;",
                    f"layer.x.thickness={axis_width}; layer.y.thickness={axis_width};",
                    f"layer.x.ticklength={tick_length}; layer.y.ticklength={tick_length};",
                ]
            )
            if actual_line_width is not None:
                script_parts.extend(
                    self._nature_plot_line_width_script(plot_count, actual_line_width)
                )
            if show_legend:
                script_parts.extend(
                    [
                        f"legend.font=font({safe_font});",
                        f"legend.fsize={legend_font_size};",
                        "legend.showframe=0;",
                    ]
                )
        script = " ".join(script_parts)
        result = self.run_labtalk(script) if script_parts else {"result": None}
        if show_legend:
            try:
                self.format_legend(
                    graph_name_actual,
                    font_size=legend_font_size,
                    font_family=font_family,
                    show_frame=False,
                )
            except OriginOperationError:
                pass
        response = {
            "graph_name": graph_name_actual,
            "style": "nature",
            "output_profile": profile.name,
            "style_profile": profile.as_dict(),
            "resolved_style": {
                "axis_title_size": axis_title_size,
                "tick_label_size": tick_label_size,
                "legend_font_size": legend_font_size,
                "line_width": actual_line_width,
                "symbol_size": actual_symbol_size,
                "tick_length": tick_length,
            },
            "style_sources": {
                key: "user" if explicit else "output_profile"
                for key, explicit in explicit_style.items()
            },
            "palette_name": palette_name_actual,
            "chart_type": chart_style["chart_type"],
            "font_family": font_family,
            "transparency": actual_transparency,
            "palette": palette,
            "semantic_palette": semantic_palette,
            "palette_role": palette_role,
            "applied_palette_roles": applied_roles,
            "series_distinction": series_distinction,
            "styled_layers": indexes,
            "styled_plots": styled_plots,
            "script": script,
            **result,
        }
        if print_scale:
            response["estimated_print_pt"] = {
                name: round(value * print_scale, 2)
                for name, value in response["resolved_style"].items()
                if value is not None
            }
        if auto_palette is not None:
            response["auto_palette"] = auto_palette
        if run_diagnostics:
            response["diagnostics"] = self.diagnose_graph(
                graph_name=graph_name_actual,
                style="nature",
                palette_role=palette_role,
                palette_name=palette_name_actual,
                expected_transparency=actual_transparency,
                expected_symbol_size=actual_symbol_size,
            )
            if auto_palette is not None:
                response["diagnostics"]["auto_palette"] = auto_palette
            response["diagnostics"]["series_distinction"] = series_distinction
        return response

    def _nature_axis_title_text(self, layer: Any, axis_name: str, _safe_font: str) -> str:
        axis = layer.axis(axis_name)
        title = self._safe_origin_attr(axis, "title")
        # Font is assigned independently through xb.font/yl.font. Keeping the
        # title literal here prevents nested Origin escapes such as \x(00B5)
        # from being corrupted when a surrounding \f:Font(...) group is built.
        return self._labtalk_text(str(title or "")).replace('"', '\\"')

    def _set_nature_plot_line_width(self, plot: Any, line_width: float) -> None:
        self._set_plot_line_width(plot, line_width)

    def _set_nature_plot_symbol_size(self, plot: Any, symbol_size: float) -> None:
        # originpro's generic set_float("symbol_size", ...) can return without
        # changing a GDataPlot. Its public property setter is the reliable path.
        try:
            plot.symbol_size = symbol_size
        except Exception:
            self._set_origin_property(plot, "symbol_size", symbol_size)

    def _set_nature_plot_symbol_kind(self, plot: Any, symbol_kind: int) -> None:
        # As with symbol_size, set_int("symbol_kind", ...) is silently ignored
        # by some Origin builds while direct assignment updates the plot.
        try:
            plot.symbol_kind = symbol_kind
        except Exception:
            self._set_origin_property(plot, "symbol_kind", symbol_kind)

    def _nature_plot_line_width_script(self, plot_count: int, line_width: float) -> list[str]:
        native_width = self._origin_line_width_units(line_width)
        return [
            command
            for plot_index in range(1, plot_count + 1)
            for command in (
                f"range __omcpNaturePlot{plot_index} = !{plot_index};",
                f"set __omcpNaturePlot{plot_index} -w {native_width};",
                f"set __omcpNaturePlot{plot_index} -wp {line_width};",
            )
        ]

    def diagnose_graph(
        self,
        graph_name: str | None = None,
        style: str | None = None,
        palette_role: str | list[str] | None = None,
        palette_name: str | None = None,
        expected_transparency: float | None = None,
        expected_symbol_size: float | None = None,
        require_axis_titles: bool = True,
        require_plots: bool = True,
        require_legend: bool = False,
        require_panel_label: bool = False,
        require_scale_bar: bool = False,
        require_channel_label: bool = False,
        require_dynamic_range: bool = False,
        export_path: Path | str | None = None,
        min_export_width: int = 600,
        min_export_height: int = 400,
    ) -> dict[str, Any]:
        info = self.get_graph_info(graph_name)
        issues: list[dict[str, Any]] = []
        style_actual = self._normalize_style_mode(style) if style else None
        palette_name_actual, palette_warning = self._diagnostic_palette_name(
            palette_name,
            strict=style_actual == "nature",
        )
        palette_validation_name = "nature" if palette_warning else palette_name_actual
        expected_transparency_actual = self._numeric_or_none(expected_transparency)
        if expected_transparency is not None and (
            expected_transparency_actual is None or not 0 <= expected_transparency_actual <= 100
        ):
            raise OriginOperationError("expected_transparency must be between 0 and 100.")
        expected_symbol_size_actual = self._numeric_or_none(expected_symbol_size)
        if expected_symbol_size is not None and (
            expected_symbol_size_actual is None or expected_symbol_size_actual <= 0
        ):
            raise OriginOperationError("expected_symbol_size must be positive.")
        if palette_warning:
            issues.append(palette_warning)
        layers = info.get("layers", [])
        if not layers:
            issues.append(
                self._diagnostic_issue(
                    "no_layers",
                    "error",
                    "Graph has no layers.",
                )
            )

        palette = self._named_acceptable_palette(palette_validation_name)
        for layer in layers:
            layer_index = layer.get("index")
            if require_plots and layer.get("plots_count", 0) == 0:
                issues.append(
                    self._diagnostic_issue(
                        "no_plots",
                        "error",
                        "Layer has no plots.",
                        layer_index=layer_index,
                    )
                )
            if require_axis_titles:
                for axis_name in ("x", "y"):
                    axis = layer.get("axes", {}).get(axis_name)
                    if axis is None:
                        continue
                    if not self._has_meaningful_label(axis.get("title")):
                        issues.append(
                            self._diagnostic_issue(
                                "missing_axis_title",
                                "warning",
                                f"Layer {layer_index} has no {axis_name.upper()} axis title.",
                                layer_index=layer_index,
                                axis=axis_name,
                            )
                        )
            for axis_name in ("x", "y", "z"):
                axis = layer.get("axes", {}).get(axis_name)
                if axis:
                    issues.extend(self._axis_range_issues(layer_index, axis_name, axis))
            if require_legend and not layer.get("legend_present"):
                issues.append(
                    self._diagnostic_issue(
                        "missing_legend",
                        "warning",
                        "Layer has no detected legend label.",
                        layer_index=layer_index,
                    )
                )
            if require_panel_label and not layer.get("panel_label_present"):
                issues.append(
                    self._diagnostic_issue(
                        "missing_panel_label",
                        "warning",
                        "Layer has no detected panel label.",
                        layer_index=layer_index,
                    )
                )
            labels = layer.get("labels", [])
            if require_scale_bar and not self._label_present(
                labels,
                names={"ScaleBar", "ScaleBarLabel"},
                text_markers={"scale", "um", "µm", "mm", "nm"},
            ):
                issues.append(
                    self._diagnostic_issue(
                        "missing_scale_bar",
                        "warning",
                        "Layer has no detected scale bar label.",
                        layer_index=layer_index,
                    )
                )
            if require_channel_label and not self._label_present(
                labels,
                names={"ChannelLabel"},
                text_markers={"channel", "ch "},
            ):
                issues.append(
                    self._diagnostic_issue(
                        "missing_channel_label",
                        "warning",
                        "Layer has no detected channel label.",
                        layer_index=layer_index,
                    )
                )
            if require_dynamic_range and not self._label_present(
                labels,
                names={"DynamicRangeLabel"},
                text_markers={"range", "min", "max"},
            ):
                issues.append(
                    self._diagnostic_issue(
                        "missing_dynamic_range_label",
                        "warning",
                        "Layer has no detected dynamic range label.",
                        layer_index=layer_index,
                    )
                )
            expected_roles = self._palette_roles(
                palette_role,
                len(layer.get("plots", [])),
                palette_validation_name,
            )
            for plot in layer.get("plots", []):
                if style_actual == "nature":
                    color = self._rgb_tuple(plot.get("color"))
                    if color is not None and color not in palette:
                        issues.append(
                            self._diagnostic_issue(
                                "non_nature_palette_color",
                                "info",
                                "Plot color is outside the Nature-style palette.",
                                layer_index=layer_index,
                                plot_index=plot.get("index"),
                            )
                        )
                    plot_index = plot.get("index", 0)
                    expected_role = (
                        expected_roles[plot_index] if plot_index < len(expected_roles) else ""
                    )
                    expected_color = self._named_semantic_palette(palette_validation_name).get(
                        expected_role
                    )
                    if color is not None and expected_color is not None and color != expected_color:
                        issues.append(
                            self._diagnostic_issue(
                                "semantic_palette_mismatch",
                                "warning",
                                f"Plot color does not match palette role {expected_role!r}.",
                                layer_index=layer_index,
                                plot_index=plot_index,
                                palette_role=expected_role,
                            )
                        )
                    transparency = self._numeric_or_none(plot.get("transparency"))
                    if transparency is not None and not 0 <= transparency <= 100:
                        issues.append(
                            self._diagnostic_issue(
                                "invalid_transparency",
                                "warning",
                                "Plot transparency is outside the supported 0..100 range.",
                                layer_index=layer_index,
                                plot_index=plot.get("index"),
                                actual_transparency=transparency,
                            )
                        )
                    elif (
                        transparency is not None
                        and expected_transparency_actual is not None
                        and not math.isclose(
                            transparency,
                            expected_transparency_actual,
                            rel_tol=0.0,
                            abs_tol=1e-6,
                        )
                    ):
                        issues.append(
                            self._diagnostic_issue(
                                "transparency_mismatch",
                                "warning",
                                "Plot transparency does not match the resolved style decision.",
                                layer_index=layer_index,
                                plot_index=plot.get("index"),
                                actual_transparency=transparency,
                                expected_transparency=expected_transparency_actual,
                            )
                        )
                symbol_size_value = self._numeric_or_none(plot.get("symbol_size"))
                if symbol_size_value is not None and symbol_size_value < 0:
                    issues.append(
                        self._diagnostic_issue(
                            "invalid_symbol_size",
                            "warning",
                            "Plot symbol size is negative.",
                            layer_index=layer_index,
                            plot_index=plot.get("index"),
                        )
                    )
                elif (
                    symbol_size_value is not None
                    and expected_symbol_size_actual is not None
                    and not math.isclose(
                        symbol_size_value,
                        expected_symbol_size_actual,
                        rel_tol=0.0,
                        abs_tol=1e-6,
                    )
                ):
                    issues.append(
                        self._diagnostic_issue(
                            "symbol_size_mismatch",
                            "warning",
                            "Plot symbol size does not match the resolved style decision.",
                            layer_index=layer_index,
                            plot_index=plot.get("index"),
                            actual_symbol_size=symbol_size_value,
                            expected_symbol_size=expected_symbol_size_actual,
                        )
                    )

        export_inspection = None
        if export_path is not None:
            export_inspection = self.inspect_export(Path(export_path))
            for issue_code in export_inspection.get("quality_issues", []):
                issues.append(
                    self._diagnostic_issue(
                        f"export_{issue_code}",
                        "error",
                        f"Export quality issue: {issue_code}.",
                        export_path=str(export_path),
                    )
                )
            width = self._numeric_or_none(export_inspection.get("width"))
            height = self._numeric_or_none(export_inspection.get("height"))
            if width is not None and width < min_export_width:
                issues.append(
                    self._diagnostic_issue(
                        "export_width_too_small",
                        "warning",
                        f"Export width is below {min_export_width}px.",
                        export_path=str(export_path),
                    )
                )
            if height is not None and height < min_export_height:
                issues.append(
                    self._diagnostic_issue(
                        "export_height_too_small",
                        "warning",
                        f"Export height is below {min_export_height}px.",
                        export_path=str(export_path),
                    )
                )

        score = max(0, 100 - sum(self._diagnostic_penalty(issue) for issue in issues))
        passed = not any(issue["severity"] == "error" for issue in issues)
        response = {
            "graph_name": info.get("graph_name", graph_name or ""),
            "style": style_actual,
            "palette_name": palette_name_actual,
            "passed": passed,
            "score": score,
            "issues": issues,
            "checklist": self._qa_checklist(
                issues=issues,
                export_checked=export_path is not None,
                require_legend=require_legend,
                require_panel_label=require_panel_label,
                require_scale_bar=require_scale_bar,
                require_channel_label=require_channel_label,
                require_dynamic_range=require_dynamic_range,
            ),
            "summary": {
                "layers": info.get("layers_count", 0),
                "plots": sum(layer.get("plots_count", 0) for layer in layers),
                "errors": sum(1 for issue in issues if issue["severity"] == "error"),
                "warnings": sum(1 for issue in issues if issue["severity"] == "warning"),
                "info": sum(1 for issue in issues if issue["severity"] == "info"),
            },
        }
        if export_inspection is not None:
            response["export"] = export_inspection
        return response

    def apply_image_panel_style(
        self,
        graph_name: str | None = None,
        layer_index: int | None = None,
        panel_label: str | None = None,
        channel_label: str | None = None,
        scale_bar_label: str | None = None,
        dynamic_range_label: str | None = None,
        dark_panel: bool = False,
        font_size: int = NATURE_ANNOTATION_FONT_SIZE,
        run_diagnostics: bool = True,
    ) -> dict[str, Any]:
        graph = self._find_or_active_graph(graph_name)
        graph_name_actual = self._object_name(graph, default=graph_name or "")
        indexes = self._selected_layer_indexes(graph, layer_index)
        labels: list[dict[str, Any]] = []
        for index in indexes:
            if panel_label:
                labels.append(
                    self.add_graph_label(
                        panel_label,
                        graph_name=graph_name_actual,
                        layer_index=index,
                        font_family="Arial",
                        name="PanelLabel",
                        left=5,
                        top=5,
                        font_size=font_size + 2,
                    )
                )
            if channel_label:
                labels.append(
                    self.add_graph_label(
                        channel_label,
                        graph_name=graph_name_actual,
                        layer_index=index,
                        font_family="Arial",
                        name="ChannelLabel",
                        left=5,
                        top=28,
                        font_size=font_size,
                    )
                )
            if scale_bar_label:
                labels.append(
                    self.add_graph_label(
                        scale_bar_label,
                        graph_name=graph_name_actual,
                        layer_index=index,
                        font_family="Arial",
                        name="ScaleBarLabel",
                        left=72,
                        top=88,
                        font_size=font_size,
                    )
                )
            if dynamic_range_label:
                labels.append(
                    self.add_graph_label(
                        dynamic_range_label,
                        graph_name=graph_name_actual,
                        layer_index=index,
                        font_family="Arial",
                        name="DynamicRangeLabel",
                        left=72,
                        top=5,
                        font_size=font_size,
                    )
                )
        script_parts = [f'win -a "{self._escape_labtalk(graph_name_actual)}";']
        for index in indexes:
            script_parts.append(f"layer -s {index + 1};")
            if dark_panel:
                script_parts.append("layer.color=1;")
        script = " ".join(script_parts)
        result = self.run_labtalk(script) if script_parts else {"result": None}
        response = {
            "graph_name": graph_name_actual,
            "styled_layers": indexes,
            "dark_panel": dark_panel,
            "labels": labels,
            "script": script,
            **result,
        }
        if run_diagnostics:
            response["diagnostics"] = self.diagnose_graph(
                graph_name=graph_name_actual,
                require_panel_label=panel_label is not None,
                require_scale_bar=scale_bar_label is not None,
                require_channel_label=channel_label is not None,
                require_dynamic_range=dynamic_range_label is not None,
            )
        return response

    @staticmethod
    def _qa_checklist(
        issues: list[dict[str, Any]],
        export_checked: bool,
        require_legend: bool,
        require_panel_label: bool,
        require_scale_bar: bool,
        require_channel_label: bool,
        require_dynamic_range: bool,
    ) -> list[dict[str, Any]]:
        issue_codes = {issue["code"] for issue in issues}

        def check(name: str, codes: set[str], active: bool = True) -> dict[str, Any]:
            failed = sorted(issue_codes & codes)
            return {
                "name": name,
                "active": active,
                "passed": (not active) or not failed,
                "issues": failed,
            }

        return [
            check("layers", {"no_layers"}),
            check("plots", {"no_plots"}),
            check("axis_titles", {"missing_axis_title"}),
            check(
                "palette",
                {"non_nature_palette_color", "semantic_palette_mismatch"},
            ),
            check("transparency", {"invalid_transparency", "transparency_mismatch"}),
            check("symbols", {"invalid_symbol_size", "symbol_size_mismatch"}),
            check("legend", {"missing_legend"}, active=require_legend),
            check("panel_label", {"missing_panel_label"}, active=require_panel_label),
            check("scale_bar", {"missing_scale_bar"}, active=require_scale_bar),
            check("channel_label", {"missing_channel_label"}, active=require_channel_label),
            check(
                "dynamic_range",
                {"missing_dynamic_range_label"},
                active=require_dynamic_range,
            ),
            check(
                "export_quality",
                {
                    "export_all_pixels_transparent",
                    "export_single_color_image",
                    "export_blank_or_near_blank",
                    "export_low_color_complexity",
                },
                active=export_checked,
            ),
            check(
                "export_dimensions",
                {"export_width_too_small", "export_height_too_small"},
                active=export_checked,
            ),
        ]

    @staticmethod
    def _diagnostic_issue(
        code: str,
        severity: str,
        message: str,
        **context: Any,
    ) -> dict[str, Any]:
        issue = {"code": code, "severity": severity, "message": message}
        issue.update({key: value for key, value in context.items() if value is not None})
        return issue

    def _axis_range_issues(
        self,
        layer_index: int | None,
        axis_name: str,
        axis: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Flag axis limits that silently hide data (log <=0, degenerate, reversed)."""

        limits = axis.get("limits")
        if not isinstance(limits, (list, tuple)) or len(limits) < 2:
            return []
        start, end = limits[0], limits[1]
        if axis.get("scale") is None and axis.get("scale_name") is None:
            return []
        if isinstance(start, bool) or isinstance(end, bool):
            return []
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            return []

        label = axis_name.upper()
        if not (math.isfinite(start) and math.isfinite(end)):
            return [
                self._diagnostic_issue(
                    "degenerate_axis_limits",
                    "warning",
                    f"Layer {layer_index} {label} axis has non-finite limits.",
                    layer_index=layer_index,
                    axis=axis_name,
                )
            ]

        out: list[dict[str, Any]] = []
        scale_name = str(axis.get("scale_name") or "").lower()
        is_log = "log" in scale_name or scale_name == "ln"
        if is_log and (start <= 0 or end <= 0):
            out.append(
                self._diagnostic_issue(
                    "nonpositive_log_axis",
                    "error",
                    f"Layer {layer_index} {label} axis uses {scale_name} scale but its range "
                    f"{start}..{end} includes non-positive values; data will not render.",
                    layer_index=layer_index,
                    axis=axis_name,
                )
            )
        if start == end:
            out.append(
                self._diagnostic_issue(
                    "degenerate_axis_limits",
                    "warning",
                    f"Layer {layer_index} {label} axis has a zero-width range at {start}.",
                    layer_index=layer_index,
                    axis=axis_name,
                )
            )
        elif start > end:
            out.append(
                self._diagnostic_issue(
                    "reversed_axis_limits",
                    "info",
                    f"Layer {layer_index} {label} axis range is reversed ({start} > {end}).",
                    layer_index=layer_index,
                    axis=axis_name,
                )
            )
        return out

    @staticmethod
    def _diagnostic_penalty(issue: dict[str, Any]) -> int:
        severity = str(issue.get("severity") or "")
        return {"error": 35, "warning": 15, "info": 5}.get(severity, 0)

    @staticmethod
    def _has_meaningful_label(value: Any) -> bool:
        if value is None:
            return False
        text = str(value).strip()
        return bool(text and text.lower() not in {"none", "axis"})

    @staticmethod
    def _rgb_tuple(value: Any) -> tuple[int, int, int] | None:
        if not isinstance(value, (list, tuple)) or len(value) < 3:
            return None
        try:
            return (int(value[0]), int(value[1]), int(value[2]))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _numeric_or_none(value: Any) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _label_present(
        labels: list[dict[str, Any]],
        names: set[str],
        text_markers: set[str],
    ) -> bool:
        lower_names = {name.lower() for name in names}
        lower_markers = {marker.lower() for marker in text_markers}
        for label in labels:
            name = str(label.get("name") or "").lower()
            text = str(label.get("text") or "").lower()
            if name in lower_names:
                return True
            if any(marker in text for marker in lower_markers):
                return True
        return False

    @classmethod
    def _diagnostic_palette_name(
        cls,
        palette_name: str | None,
        strict: bool,
    ) -> tuple[str, dict[str, Any] | None]:
        try:
            return cls._normalize_palette_name(palette_name), None
        except OriginOperationError:
            if strict:
                raise
            return (
                palette_name or "nature",
                cls._diagnostic_issue(
                    "external_palette_name",
                    "info",
                    "Palette name is not in the built-in origin-mcp palette catalog; "
                    "diagnostics skipped palette-specific validation.",
                    palette_name=palette_name,
                ),
            )

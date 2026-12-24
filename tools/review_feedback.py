#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Validate rippope --dev feedback bundles and run Gemini CLI reviews."""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from typing import Any, TextIO

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_FEEDBACK_DIR = ROOT / "build" / "feedback"
DEFAULT_GEMINI_BIN = shutil.which("gemini") or "/opt/homebrew/bin/gemini"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
SCHEMA_VERSION = 1
PROMPT_TEMPLATE_VERSION = "rippope-dev-review-v1"
STDERR_TAIL_LIMIT = 2000

ALLOWED_DEPS: dict[str, tuple[str, ...]] = {
    "pkg/piece_table": (),
    "pkg/lang": (),
    "pkg/vault": (),
    "pkg/game": (),
    "pkg/sfx": ("audio",),
    "pkg/render": ("ui", "bgpu", "bgpu_core", "bgpu_types"),
    "pkg/editor": ("pkg/lang", "pkg/piece_table", "syntax"),
    "pkg/judge": ("pkg/lang", "diff"),
    "pkg/content": ("pkg/lang", "pkg/judge"),
    "pkg/campaign": ("pkg/content",),
    "app/rippope/map": ("app/rippope", "pkg/campaign", "pkg/content", "pkg/render", "ui"),
    "app/rippope/prefs": ("app/rippope", "pkg/lang", "pkg/render", "ui"),
    "app/rippope/debug": (
        "app/rippope",
        "pkg/content",
        "pkg/judge",
        "pkg/lang",
        "pkg/editor",
        "pkg/piece_table",
        "pkg/render",
        "ui",
    ),
    "app/rippope/run": (
        "app/rippope",
        "pkg/campaign",
        "pkg/content",
        "pkg/judge",
        "pkg/lang",
        "pkg/render",
        "ui",
    ),
    "app/rippope/edit": (
        "app/rippope",
        "pkg/vault",
        "pkg/game",
        "pkg/lang",
        "pkg/editor",
        "pkg/piece_table",
        "syntax",
        "ui",
    ),
    "app/rippope/dev": ("app/rippope", "pkg/render", "ui"),
    "app/rippope": (
        "app/rippope/map",
        "app/rippope/prefs",
        "app/rippope/debug",
        "app/rippope/run",
        "app/rippope/edit",
        "app/rippope/dev",
        "pkg/vault",
        "pkg/campaign",
        "pkg/content",
        "pkg/judge",
        "pkg/lang",
        "pkg/editor",
        "pkg/piece_table",
        "pkg/game",
        "pkg/sfx",
        "pkg/render",
        "syntax",
        "image",
        "ui",
        "bgpu",
    ),
    "app/web": (
        "app/rippope",
        "app/rippope/edit",
        "app/rippope/run",
        "app/rippope/prefs",
        "pkg/vault",
        "pkg/sfx",
        "pkg/render",
        "pkg/lang",
        "pkg/judge",
        "ui",
    ),
}


class BundleError(Exception):
    """Raised when a feedback bundle violates schema, path, or PNG invariants."""


@dataclass(frozen=True)
class RectPt:
    x: float
    y: float
    w: float
    h: float


@dataclass(frozen=True)
class RectPx:
    x: int
    y: int
    w: int
    h: int


@dataclass(frozen=True)
class RegionGeometry:
    window_w_pt: float
    window_h_pt: float
    backing_scale: float
    window_w_px: int
    window_h_px: int
    logical_pt: RectPt
    pixel_px: RectPx


@dataclass(frozen=True)
class PaneAttribution:
    pane: str
    rect_pt: RectPt
    overlap_share: float
    is_modal: bool
    source_files: tuple[str, ...]


@dataclass(frozen=True)
class TextAttribution:
    text: str
    rect_pt: RectPt
    size_pt: float
    face_kind: str
    is_overlay: bool


@dataclass(frozen=True)
class ProblemContext:
    room_idx: int
    id: str
    tag: str
    title: str
    realm: str
    chapter_title: str
    status: str
    time_limit_ms: int
    memory_limit_mb: int


@dataclass(frozen=True)
class EditorDiagnostic:
    line_1based: int
    col_1based: int
    severity: str
    message: str


@dataclass(frozen=True)
class EditorRegionContext:
    file_name: str
    language: str
    save_status: str
    cursor_line_1based: int
    cursor_col_1based: int
    scroll_x: float
    scroll_y: float
    overlapped_line_start_1based: int | None
    overlapped_line_end_1based: int | None
    overlapped_lines: tuple[str, ...]
    source_excerpt: str
    diagnostics: tuple[EditorDiagnostic, ...]


@dataclass(frozen=True)
class JudgeArenaContext:
    hero_character: str
    gear_tier: str
    foe_kind: str | None
    arena_phase: str
    arena_progress: float
    is_running: bool
    trial_kind: str | None
    overall_verdict: str | None
    passed_cases: int
    total_cases: int
    picked_card: int | str | None
    composer_open: bool


@dataclass(frozen=True)
class MapHitRoom:
    room_idx: int
    problem_id: str | None
    title: str
    status: str
    is_selected: bool


@dataclass(frozen=True)
class MapRegionContext:
    view_floor: int
    floor_depth_1based: int
    realm: str
    selected_room_idx: int | None
    hovered_room_idx: int | None
    hit_rooms: tuple[MapHitRoom, ...]


@dataclass(frozen=True)
class DebugWatchSnapshot:
    name: str
    current_value: str | None
    change_count: int


@dataclass(frozen=True)
class DebugHitMachine:
    role: str
    name: str
    value_kind: str
    current_value: str | None
    is_watched: bool
    screen_rect_pt: RectPt


@dataclass(frozen=True)
class DebugRegionContext:
    recording: bool
    trace_ending: str | None
    step_pos_1based: int | None
    step_count: int
    active_line_1based: int | None
    call_stack: tuple[str, ...]
    story: str | None
    watches: tuple[DebugWatchSnapshot, ...]
    hit_machines: tuple[DebugHitMachine, ...]


@dataclass(frozen=True)
class DomainSnapshot:
    view_mode: str
    prefs_open: bool
    theme: str
    language: str
    left_pane_open: bool
    right_pane_open: bool
    status_banner: str | None
    problem: ProblemContext | None
    editor: EditorRegionContext | None
    judge_arena: JudgeArenaContext | None
    map: MapRegionContext | None
    debug: DebugRegionContext | None


@dataclass(frozen=True)
class FeedbackBundle:
    schema_version: int
    bundle_id: str
    created_at_rfc3339: str
    comment: str
    crop_png: str
    screen_png: str
    geometry: RegionGeometry
    candidate_source_files: tuple[str, ...]
    panes: tuple[PaneAttribution, ...]
    visible_texts: tuple[TextAttribution, ...]
    domain: DomainSnapshot
    bundle_dir: pathlib.Path
    context_path: pathlib.Path
    crop_path: pathlib.Path
    screen_path: pathlib.Path
    input_sha256: str


@dataclass(frozen=True)
class ReviewReceipt:
    bundle_id: str
    reviewed_at_rfc3339: str
    status: str
    input_sha256: str
    model: str | None
    approval_mode: str
    exit_code: int
    markdown_file: str
    stderr_tail: str

    def to_json_dict(self) -> dict[str, Any]:
        return {
            "bundle_id": self.bundle_id,
            "reviewed_at_rfc3339": self.reviewed_at_rfc3339,
            "status": self.status,
            "input_sha256": self.input_sha256,
            "model": self.model,
            "approval_mode": self.approval_mode,
            "exit_code": self.exit_code,
            "markdown_file": self.markdown_file,
            "stderr_tail": self.stderr_tail,
        }


@dataclass(frozen=True)
class ReviewConfig:
    feedback_dir: pathlib.Path = DEFAULT_FEEDBACK_DIR
    root: pathlib.Path = ROOT
    gemini_bin: str = DEFAULT_GEMINI_BIN
    model: str | None = None
    apply: bool = False
    interactive: bool = False
    force: bool = False
    dry_run: bool = False
    timeout_sec: float = 300.0


@dataclass(frozen=True)
class ReviewOutcome:
    bundle: FeedbackBundle
    action: str
    exit_code: int
    receipt: ReviewReceipt | None = None


def compute_input_sha256(context_bytes: bytes, crop_bytes: bytes, screen_bytes: bytes) -> str:
    digest = hashlib.sha256()
    for part in (PROMPT_TEMPLATE_VERSION.encode("utf-8"), context_bytes, crop_bytes, screen_bytes):
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return digest.hexdigest()


def _req_mapping(value: Any, field: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise BundleError(f"{field} must be a JSON object")
    return value


def _req_str(obj: Mapping[str, Any], key: str, ctx: str) -> str:
    val = obj.get(key)
    if not isinstance(val, str):
        raise BundleError(f"{ctx}.{key} must be a string")
    return val


def _opt_str(obj: Mapping[str, Any], key: str, ctx: str) -> str | None:
    val = obj.get(key)
    if val is None:
        return None
    if not isinstance(val, str):
        raise BundleError(f"{ctx}.{key} must be a string or null")
    return val


def _req_bool(obj: Mapping[str, Any], key: str, ctx: str) -> bool:
    val = obj.get(key)
    if not isinstance(val, bool):
        raise BundleError(f"{ctx}.{key} must be a boolean")
    return val


def _req_int(obj: Mapping[str, Any], key: str, ctx: str) -> int:
    val = obj.get(key)
    if not isinstance(val, int) or isinstance(val, bool):
        raise BundleError(f"{ctx}.{key} must be an integer")
    return val


def _opt_int(obj: Mapping[str, Any], key: str, ctx: str) -> int | None:
    val = obj.get(key)
    if val is None:
        return None
    if not isinstance(val, int) or isinstance(val, bool):
        raise BundleError(f"{ctx}.{key} must be an integer or null")
    return val


def _req_float(obj: Mapping[str, Any], key: str, ctx: str) -> float:
    val = obj.get(key)
    if not isinstance(val, (int, float)) or isinstance(val, bool):
        raise BundleError(f"{ctx}.{key} must be a number")
    num = float(val)
    if math.isnan(num) or math.isinf(num):
        raise BundleError(f"{ctx}.{key} must be finite")
    return num


def _opt_list(obj: Mapping[str, Any], key: str, ctx: str) -> list[Any]:
    val = obj.get(key)
    if val is None:
        return []
    if not isinstance(val, list):
        raise BundleError(f"{ctx}.{key} must be an array")
    return val


def _parse_str_tuple(values: Sequence[Any], ctx: str) -> tuple[str, ...]:
    out: list[str] = []
    for idx, item in enumerate(values):
        if not isinstance(item, str):
            raise BundleError(f"{ctx}[{idx}] must be a string")
        out.append(item)
    return tuple(out)


def _validate_bundle_id(bundle_id: str) -> str:
    if not bundle_id or "\x00" in bundle_id or "/" in bundle_id or "\\" in bundle_id or bundle_id in (".", ".."):
        raise BundleError(f"invalid bundle_id: {bundle_id!r}")
    return bundle_id


def _validate_bundle_rel_path(raw: str, bundle_dir: pathlib.Path, field: str) -> pathlib.Path:
    if not raw or "\x00" in raw or "\\" in raw:
        raise BundleError(f"{field} must be a safe relative path inside bundle_dir")
    rel = pathlib.Path(raw)
    if rel.is_absolute() or ".." in rel.parts:
        raise BundleError(f"{field} escapes bundle_dir: {raw!r}")
    bundle_resolved = bundle_dir.resolve()
    target_resolved = (bundle_dir / rel).resolve()
    if target_resolved == bundle_resolved or not target_resolved.is_relative_to(bundle_resolved):
        raise BundleError(f"{field} escapes bundle_dir: {raw!r}")
    return target_resolved


def _validate_repo_rel_path(raw: str, root: pathlib.Path, field: str) -> str:
    if not raw or "\x00" in raw or "\\" in raw:
        raise BundleError(f"{field} must be a safe relative repository path")
    rel = pathlib.Path(raw)
    if rel.is_absolute() or ".." in rel.parts:
        raise BundleError(f"{field} escapes repository root: {raw!r}")
    root_resolved = root.resolve()
    target_resolved = (root / rel).resolve()
    if target_resolved == root_resolved or not target_resolved.is_relative_to(root_resolved):
        raise BundleError(f"{field} escapes repository root: {raw!r}")
    return rel.as_posix()


def _read_png_bytes(path: pathlib.Path, field: str) -> bytes:
    try:
        if not path.is_file():
            raise BundleError(f"{field} does not exist: {path}")
        data = path.read_bytes()
    except OSError as exc:
        raise BundleError(f"unable to read {field} at {path}: {exc}") from exc
    if len(data) < len(PNG_SIGNATURE) or data[: len(PNG_SIGNATURE)] != PNG_SIGNATURE:
        raise BundleError(f"{field} does not have a valid 8-byte PNG signature: {path.name}")
    return data


def _parse_rect_pt(raw: Any, ctx: str, *, require_positive: bool = False) -> RectPt:
    obj = _req_mapping(raw, ctx)
    rect = RectPt(
        x=_req_float(obj, "x", ctx),
        y=_req_float(obj, "y", ctx),
        w=_req_float(obj, "w", ctx),
        h=_req_float(obj, "h", ctx),
    )
    if require_positive and (rect.w <= 0.0 or rect.h <= 0.0):
        raise BundleError(f"{ctx} width and height must be positive")
    if rect.w < 0.0 or rect.h < 0.0:
        raise BundleError(f"{ctx} width and height cannot be negative")
    return rect


def _parse_rect_px(raw: Any, ctx: str) -> RectPx:
    obj = _req_mapping(raw, ctx)
    rect = RectPx(
        x=_req_int(obj, "x", ctx),
        y=_req_int(obj, "y", ctx),
        w=_req_int(obj, "w", ctx),
        h=_req_int(obj, "h", ctx),
    )
    if rect.w <= 0 or rect.h <= 0:
        raise BundleError(f"{ctx} width and height must be positive")
    return rect


def _parse_geometry(raw: Any) -> RegionGeometry:
    obj = _req_mapping(raw, "geometry")
    window_w_pt = _req_float(obj, "window_w_pt", "geometry")
    window_h_pt = _req_float(obj, "window_h_pt", "geometry")
    backing_scale = _req_float(obj, "backing_scale", "geometry")
    window_w_px = _req_int(obj, "window_w_px", "geometry")
    window_h_px = _req_int(obj, "window_h_px", "geometry")
    if window_w_pt <= 0.0 or window_h_pt <= 0.0 or backing_scale <= 0.0 or window_w_px <= 0 or window_h_px <= 0:
        raise BundleError("geometry window dimensions and backing_scale must be positive")
    return RegionGeometry(
        window_w_pt=window_w_pt,
        window_h_pt=window_h_pt,
        backing_scale=backing_scale,
        window_w_px=window_w_px,
        window_h_px=window_h_px,
        logical_pt=_parse_rect_pt(obj.get("logical_pt"), "geometry.logical_pt", require_positive=True),
        pixel_px=_parse_rect_px(obj.get("pixel_px"), "geometry.pixel_px"),
    )


def _parse_pane(raw: Any, idx: int, root: pathlib.Path) -> PaneAttribution:
    ctx = f"panes[{idx}]"
    obj = _req_mapping(raw, ctx)
    raw_files = _parse_str_tuple(_opt_list(obj, "source_files", ctx), f"{ctx}.source_files")
    source_files = tuple(
        _validate_repo_rel_path(path, root, f"{ctx}.source_files[{i}]") for i, path in enumerate(raw_files)
    )
    return PaneAttribution(
        pane=_req_str(obj, "pane", ctx),
        rect_pt=_parse_rect_pt(obj.get("rect_pt"), f"{ctx}.rect_pt"),
        overlap_share=_req_float(obj, "overlap_share", ctx),
        is_modal=_req_bool(obj, "is_modal", ctx),
        source_files=source_files,
    )


def _parse_visible_text(raw: Any, idx: int) -> TextAttribution:
    ctx = f"visible_texts[{idx}]"
    obj = _req_mapping(raw, ctx)
    return TextAttribution(
        text=_req_str(obj, "text", ctx),
        rect_pt=_parse_rect_pt(obj.get("rect_pt"), f"{ctx}.rect_pt"),
        size_pt=_req_float(obj, "size_pt", ctx),
        face_kind=_req_str(obj, "face_kind", ctx),
        is_overlay=_req_bool(obj, "is_overlay", ctx),
    )


def _parse_problem(raw: Any) -> ProblemContext:
    ctx = "domain.problem"
    obj = _req_mapping(raw, ctx)
    return ProblemContext(
        room_idx=_req_int(obj, "room_idx", ctx),
        id=_req_str(obj, "id", ctx),
        tag=_req_str(obj, "tag", ctx),
        title=_req_str(obj, "title", ctx),
        realm=_req_str(obj, "realm", ctx),
        chapter_title=_req_str(obj, "chapter_title", ctx),
        status=_req_str(obj, "status", ctx),
        time_limit_ms=_req_int(obj, "time_limit_ms", ctx),
        memory_limit_mb=_req_int(obj, "memory_limit_mb", ctx),
    )


def _parse_diagnostic(raw: Any, idx: int) -> EditorDiagnostic:
    ctx = f"domain.editor.diagnostics[{idx}]"
    obj = _req_mapping(raw, ctx)
    return EditorDiagnostic(
        line_1based=_req_int(obj, "line_1based", ctx),
        col_1based=_req_int(obj, "col_1based", ctx),
        severity=_req_str(obj, "severity", ctx),
        message=_req_str(obj, "message", ctx),
    )


def _parse_editor(raw: Any) -> EditorRegionContext:
    ctx = "domain.editor"
    obj = _req_mapping(raw, ctx)
    diagnostics = tuple(
        _parse_diagnostic(item, idx) for idx, item in enumerate(_opt_list(obj, "diagnostics", ctx))
    )
    overlapped_lines = _parse_str_tuple(_opt_list(obj, "overlapped_lines", ctx), f"{ctx}.overlapped_lines")
    source_excerpt = _opt_str(obj, "source_excerpt", ctx) or ""
    return EditorRegionContext(
        file_name=_req_str(obj, "file_name", ctx),
        language=_req_str(obj, "language", ctx),
        save_status=_req_str(obj, "save_status", ctx),
        cursor_line_1based=_req_int(obj, "cursor_line_1based", ctx),
        cursor_col_1based=_req_int(obj, "cursor_col_1based", ctx),
        scroll_x=_req_float(obj, "scroll_x", ctx),
        scroll_y=_req_float(obj, "scroll_y", ctx),
        overlapped_line_start_1based=_opt_int(obj, "overlapped_line_start_1based", ctx),
        overlapped_line_end_1based=_opt_int(obj, "overlapped_line_end_1based", ctx),
        overlapped_lines=overlapped_lines,
        source_excerpt=source_excerpt,
        diagnostics=diagnostics,
    )


def _parse_judge_arena(raw: Any) -> JudgeArenaContext:
    ctx = "domain.judge_arena"
    obj = _req_mapping(raw, ctx)
    picked_raw = obj.get("picked_card")
    if picked_raw is not None:
        if isinstance(picked_raw, bool) or not isinstance(picked_raw, (int, str)):
            raise BundleError(f"{ctx}.picked_card must be an integer, string, or null")
    return JudgeArenaContext(
        hero_character=_req_str(obj, "hero_character", ctx),
        gear_tier=_req_str(obj, "gear_tier", ctx),
        foe_kind=_opt_str(obj, "foe_kind", ctx),
        arena_phase=_req_str(obj, "arena_phase", ctx),
        arena_progress=_req_float(obj, "arena_progress", ctx),
        is_running=_req_bool(obj, "is_running", ctx),
        trial_kind=_opt_str(obj, "trial_kind", ctx),
        overall_verdict=_opt_str(obj, "overall_verdict", ctx),
        passed_cases=_req_int(obj, "passed_cases", ctx),
        total_cases=_req_int(obj, "total_cases", ctx),
        picked_card=picked_raw,
        composer_open=_req_bool(obj, "composer_open", ctx),
    )


def _parse_map_hit_room(raw: Any, idx: int) -> MapHitRoom:
    ctx = f"domain.map.hit_rooms[{idx}]"
    obj = _req_mapping(raw, ctx)
    return MapHitRoom(
        room_idx=_req_int(obj, "room_idx", ctx),
        problem_id=_opt_str(obj, "problem_id", ctx),
        title=_req_str(obj, "title", ctx),
        status=_req_str(obj, "status", ctx),
        is_selected=_req_bool(obj, "is_selected", ctx),
    )


def _parse_map(raw: Any) -> MapRegionContext:
    ctx = "domain.map"
    obj = _req_mapping(raw, ctx)
    hit_rooms = tuple(_parse_map_hit_room(item, idx) for idx, item in enumerate(_opt_list(obj, "hit_rooms", ctx)))
    return MapRegionContext(
        view_floor=_req_int(obj, "view_floor", ctx),
        floor_depth_1based=_req_int(obj, "floor_depth_1based", ctx),
        realm=_req_str(obj, "realm", ctx),
        selected_room_idx=_opt_int(obj, "selected_room_idx", ctx),
        hovered_room_idx=_opt_int(obj, "hovered_room_idx", ctx),
        hit_rooms=hit_rooms,
    )


def _parse_debug_watch(raw: Any, idx: int) -> DebugWatchSnapshot:
    ctx = f"domain.debug.watches[{idx}]"
    obj = _req_mapping(raw, ctx)
    return DebugWatchSnapshot(
        name=_req_str(obj, "name", ctx),
        current_value=_opt_str(obj, "current_value", ctx),
        change_count=_req_int(obj, "change_count", ctx),
    )


def _parse_debug_machine(raw: Any, idx: int) -> DebugHitMachine:
    ctx = f"domain.debug.hit_machines[{idx}]"
    obj = _req_mapping(raw, ctx)
    return DebugHitMachine(
        role=_req_str(obj, "role", ctx),
        name=_req_str(obj, "name", ctx),
        value_kind=_req_str(obj, "value_kind", ctx),
        current_value=_opt_str(obj, "current_value", ctx),
        is_watched=_req_bool(obj, "is_watched", ctx),
        screen_rect_pt=_parse_rect_pt(obj.get("screen_rect_pt"), f"{ctx}.screen_rect_pt"),
    )


def _parse_debug(raw: Any) -> DebugRegionContext:
    ctx = "domain.debug"
    obj = _req_mapping(raw, ctx)
    call_stack = _parse_str_tuple(_opt_list(obj, "call_stack", ctx), f"{ctx}.call_stack")
    watches = tuple(_parse_debug_watch(item, idx) for idx, item in enumerate(_opt_list(obj, "watches", ctx)))
    hit_machines = tuple(
        _parse_debug_machine(item, idx) for idx, item in enumerate(_opt_list(obj, "hit_machines", ctx))
    )
    return DebugRegionContext(
        recording=_req_bool(obj, "recording", ctx),
        trace_ending=_opt_str(obj, "trace_ending", ctx),
        step_pos_1based=_opt_int(obj, "step_pos_1based", ctx),
        step_count=_req_int(obj, "step_count", ctx),
        active_line_1based=_opt_int(obj, "active_line_1based", ctx),
        call_stack=call_stack,
        story=_opt_str(obj, "story", ctx),
        watches=watches,
        hit_machines=hit_machines,
    )


def _parse_domain(raw: Any) -> DomainSnapshot:
    ctx = "domain"
    obj = _req_mapping(raw, ctx)
    problem_raw = obj.get("problem")
    editor_raw = obj.get("editor")
    judge_raw = obj.get("judge_arena")
    map_raw = obj.get("map")
    debug_raw = obj.get("debug")
    return DomainSnapshot(
        view_mode=_req_str(obj, "view_mode", ctx),
        prefs_open=_req_bool(obj, "prefs_open", ctx),
        theme=_req_str(obj, "theme", ctx),
        language=_req_str(obj, "language", ctx),
        left_pane_open=_req_bool(obj, "left_pane_open", ctx),
        right_pane_open=_req_bool(obj, "right_pane_open", ctx),
        status_banner=_opt_str(obj, "status_banner", ctx),
        problem=_parse_problem(problem_raw) if problem_raw is not None else None,
        editor=_parse_editor(editor_raw) if editor_raw is not None else None,
        judge_arena=_parse_judge_arena(judge_raw) if judge_raw is not None else None,
        map=_parse_map(map_raw) if map_raw is not None else None,
        debug=_parse_debug(debug_raw) if debug_raw is not None else None,
    )


def load_bundle(bundle_dir: pathlib.Path, root: pathlib.Path = ROOT) -> FeedbackBundle:
    context_path = bundle_dir / "context.json"
    try:
        if not context_path.is_file():
            raise BundleError(f"missing context.json in {bundle_dir}")
        context_bytes = context_path.read_bytes()
    except OSError as exc:
        raise BundleError(f"unable to read {context_path}: {exc}") from exc

    try:
        payload = json.loads(context_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BundleError(f"invalid UTF-8 JSON in {context_path}: {exc}") from exc

    obj = _req_mapping(payload, "context")
    schema_version = _req_int(obj, "schema_version", "context")
    if schema_version != SCHEMA_VERSION:
        raise BundleError(f"unsupported schema_version {schema_version}; expected {SCHEMA_VERSION}")

    bundle_id = _validate_bundle_id(_req_str(obj, "bundle_id", "context"))
    created_at_rfc3339 = _req_str(obj, "created_at_rfc3339", "context")
    comment = _req_str(obj, "comment", "context")
    crop_png = _req_str(obj, "crop_png", "context")
    screen_png = _req_str(obj, "screen_png", "context")

    crop_path = _validate_bundle_rel_path(crop_png, bundle_dir, "crop_png")
    screen_path = _validate_bundle_rel_path(screen_png, bundle_dir, "screen_png")
    crop_bytes = _read_png_bytes(crop_path, "crop_png")
    screen_bytes = _read_png_bytes(screen_path, "screen_png")

    geometry = _parse_geometry(obj.get("geometry"))
    raw_candidates = _parse_str_tuple(
        _opt_list(obj, "candidate_source_files", "context"),
        "context.candidate_source_files",
    )
    candidate_source_files = tuple(
        _validate_repo_rel_path(path, root, f"candidate_source_files[{i}]")
        for i, path in enumerate(raw_candidates)
    )
    panes = tuple(_parse_pane(item, idx, root) for idx, item in enumerate(_opt_list(obj, "panes", "context")))
    visible_texts = tuple(
        _parse_visible_text(item, idx) for idx, item in enumerate(_opt_list(obj, "visible_texts", "context"))
    )
    domain = _parse_domain(obj.get("domain"))
    input_sha256 = compute_input_sha256(context_bytes, crop_bytes, screen_bytes)

    return FeedbackBundle(
        schema_version=schema_version,
        bundle_id=bundle_id,
        created_at_rfc3339=created_at_rfc3339,
        comment=comment,
        crop_png=crop_png,
        screen_png=screen_png,
        geometry=geometry,
        candidate_source_files=candidate_source_files,
        panes=panes,
        visible_texts=visible_texts,
        domain=domain,
        bundle_dir=bundle_dir.resolve(),
        context_path=context_path.resolve(),
        crop_path=crop_path,
        screen_path=screen_path,
        input_sha256=input_sha256,
    )


def _natural_sort_key(text: str) -> tuple[tuple[int, int | str], ...]:
    parts: list[tuple[int, int | str]] = []
    for token in re.split(r"(\d+)", text):
        if not token:
            continue
        if token.isdigit():
            parts.append((0, int(token)))
        else:
            parts.append((1, token))
    return tuple(parts)


def _bundle_sort_key(bundle: FeedbackBundle) -> tuple[str, tuple[tuple[int, int | str], ...]]:
    return (bundle.created_at_rfc3339, _natural_sort_key(bundle.bundle_id))


def scan_bundles(
    feedback_dir: pathlib.Path,
    root: pathlib.Path = ROOT,
) -> tuple[list[FeedbackBundle], list[tuple[pathlib.Path, BundleError]]]:
    if not feedback_dir.is_dir():
        return ([], [])

    bundles: list[FeedbackBundle] = []
    errors: list[tuple[pathlib.Path, BundleError]] = []
    for child in sorted(feedback_dir.iterdir(), key=lambda p: p.name):
        if not child.is_dir():
            continue
        if not (child / "context.json").exists():
            continue
        try:
            bundles.append(load_bundle(child, root=root))
        except BundleError as exc:
            errors.append((child, exc))

    bundles.sort(key=_bundle_sort_key)
    return (bundles, errors)


def discover_bundles(
    feedback_dir: pathlib.Path,
    root: pathlib.Path = ROOT,
    err_stream: TextIO | None = None,
) -> list[FeedbackBundle]:
    bundles, errors = scan_bundles(feedback_dir, root=root)
    if err_stream is not None:
        for folder, exc in errors:
            print(f"warning: skipping invalid bundle {folder.name}: {exc}", file=err_stream)
    return bundles


def load_receipt(bundle_dir: pathlib.Path) -> ReviewReceipt | None:
    receipt_path = bundle_dir / "review.json"
    if not receipt_path.is_file():
        return None
    try:
        raw = json.loads(receipt_path.read_text(encoding="utf-8"))
        obj = _req_mapping(raw, "review")
        status = _req_str(obj, "status", "review")
        if status not in ("reviewed", "failed"):
            return None
        input_sha256 = _req_str(obj, "input_sha256", "review")
        if not re.fullmatch(r"[0-9a-f]{64}", input_sha256):
            return None
        markdown_file = _req_str(obj, "markdown_file", "review")
        _validate_bundle_rel_path(markdown_file, bundle_dir, "markdown_file")
        return ReviewReceipt(
            bundle_id=_req_str(obj, "bundle_id", "review"),
            reviewed_at_rfc3339=_req_str(obj, "reviewed_at_rfc3339", "review"),
            status=status,
            input_sha256=input_sha256,
            model=_opt_str(obj, "model", "review"),
            approval_mode=_req_str(obj, "approval_mode", "review"),
            exit_code=_req_int(obj, "exit_code", "review"),
            markdown_file=markdown_file,
            stderr_tail=_req_str(obj, "stderr_tail", "review"),
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, BundleError):
        return None


def is_bundle_fresh(
    bundle: FeedbackBundle,
    receipt: ReviewReceipt | None,
    model: str | None = None,
) -> bool:
    if receipt is None:
        return False
    if receipt.status != "reviewed" or receipt.exit_code != 0:
        return False
    if receipt.input_sha256 != bundle.input_sha256:
        return False
    if model is not None and receipt.model != model:
        return False
    md_path = bundle.bundle_dir / receipt.markdown_file
    return md_path.is_file()


def bundle_status(bundle: FeedbackBundle, model: str | None = None) -> str:
    receipt = load_receipt(bundle.bundle_dir)
    if is_bundle_fresh(bundle, receipt, model=model):
        return "reviewed"
    if receipt is not None and receipt.input_sha256 == bundle.input_sha256:
        if receipt.status == "failed" or receipt.exit_code != 0:
            return "failed"
    return "pending"


def select_bundles(
    bundles: Sequence[FeedbackBundle],
    *,
    bundle_ids: Sequence[str] = (),
    latest: bool = False,
) -> list[FeedbackBundle]:
    if latest and bundle_ids:
        raise BundleError("--latest cannot be combined with --id")
    if latest:
        if not bundles:
            raise BundleError("no committed feedback bundles found")
        return [bundles[-1]]
    if not bundle_ids:
        return list(bundles)

    selected: list[FeedbackBundle] = []
    seen: set[str] = set()
    for query in bundle_ids:
        exact = [b for b in bundles if b.bundle_id == query or b.bundle_dir.name == query]
        if len(exact) == 1:
            match = exact[0]
        else:
            prefix = [b for b in bundles if b.bundle_id.startswith(query)]
            if not prefix:
                raise BundleError(f"no bundle matches id {query!r}")
            if len(prefix) > 1:
                names = ", ".join(b.bundle_id for b in prefix)
                raise BundleError(f"ambiguous bundle id prefix {query!r} matches: {names}")
            match = prefix[0]
        if match.bundle_id not in seen:
            seen.add(match.bundle_id)
            selected.append(match)
    return selected


def _collapse_comment(comment: str, limit: int = 64) -> str:
    single = " ".join(comment.split())
    if len(single) <= limit:
        return single
    return single[: limit - 3] + "..."


def format_bundle_table(bundles: Sequence[FeedbackBundle], *, model: str | None = None) -> str:
    headers = ("BUNDLE_ID", "STATUS", "VIEW", "PROBLEM", "PANES", "COMMENT")
    rows: list[tuple[str, str, str, str, str, str]] = []
    for bundle in bundles:
        view = f"{bundle.domain.view_mode}+prefs" if bundle.domain.prefs_open else bundle.domain.view_mode
        problem = bundle.domain.problem.id if bundle.domain.problem is not None else "-"
        panes = ",".join(p.pane for p in bundle.panes) or "-"
        rows.append(
            (
                bundle.bundle_id,
                bundle_status(bundle, model=model),
                view,
                problem,
                panes,
                _collapse_comment(bundle.comment),
            )
        )

    widths = [
        max(len(headers[col]), *(len(row[col]) for row in rows)) if rows else len(headers[col])
        for col in range(len(headers))
    ]

    def fmt_row(cols: Sequence[str]) -> str:
        padded = [cols[i].ljust(widths[i]) if i < len(cols) - 1 else cols[i] for i in range(len(cols))]
        return "  ".join(padded).rstrip()

    lines = [fmt_row(headers)]
    lines.extend(fmt_row(row) for row in rows)
    return "\n".join(lines)


def format_prompt_path(path: pathlib.Path, root: pathlib.Path = ROOT) -> str:
    resolved = path.resolve()
    root_resolved = root.resolve()
    if resolved.is_relative_to(root_resolved):
        return resolved.relative_to(root_resolved).as_posix()
    return resolved.as_posix()


def _owning_package(rel_path: str) -> str | None:
    matches = [pkg for pkg in ALLOWED_DEPS if rel_path == pkg or rel_path.startswith(pkg + "/")]
    return max(matches, key=len) if matches else None


def _collect_attributed_sources(bundle: FeedbackBundle) -> tuple[str, ...]:
    ordered: list[str] = []
    seen: set[str] = set()
    for path in bundle.candidate_source_files:
        if path not in seen:
            seen.add(path)
            ordered.append(path)
    for pane in bundle.panes:
        for path in pane.source_files:
            if path not in seen:
                seen.add(path)
                ordered.append(path)
    return tuple(ordered)


def build_prompt(bundle: FeedbackBundle, *, apply: bool = False, root: pathlib.Path = ROOT) -> str:
    crop_ref = format_prompt_path(bundle.crop_path, root=root)
    screen_ref = format_prompt_path(bundle.screen_path, root=root)
    all_sources = _collect_attributed_sources(bundle)
    existing_sources = [rel for rel in all_sources if (root / rel).is_file()]
    missing_sources = [rel for rel in all_sources if not (root / rel).is_file()]

    geom = bundle.geometry
    lpt = geom.logical_pt
    ppx = geom.pixel_px
    dom = bundle.domain

    lines: list[str] = []
    if apply:
        lines.append(
            "Inspect this rippope developer feedback bundle, identify the root cause in Blood source, "
            "and apply the minimal fix directly in the workspace."
        )
    else:
        lines.append(
            "Inspect this rippope developer feedback bundle, identify the root cause in Blood source, "
            "and propose the minimal fix without editing files."
        )
    lines.append("")

    lines.append("## Attached artifacts and attributed source files")
    lines.append(f"- Selected region crop (native Retina RGBA): @{crop_ref}")
    lines.append(f"- Full window with exterior callout border: @{screen_ref}")
    for rel in existing_sources:
        lines.append(f"- Attributed Blood source: @{rel}")
    for rel in missing_sources:
        lines.append(f"- Attributed Blood source (not found on disk): `{rel}`")
    lines.append("")

    lines.append("## Developer comment")
    lines.append("```text")
    lines.append(bundle.comment)
    lines.append("```")
    lines.append("")

    lines.append("## Bundle and selection geometry")
    lines.append(f"- Bundle ID: `{bundle.bundle_id}`")
    lines.append(f"- Created at: `{bundle.created_at_rfc3339}`")
    lines.append(
        f"- Window: {geom.window_w_pt:.1f} x {geom.window_h_pt:.1f} pt "
        f"(scale {geom.backing_scale:.2f}x, {geom.window_w_px} x {geom.window_h_px} px)"
    )
    lines.append(f"- Selection logical points: x={lpt.x:.1f}, y={lpt.y:.1f}, w={lpt.w:.1f}, h={lpt.h:.1f} pt")
    lines.append(f"- Selection Retina pixels: x={ppx.x}, y={ppx.y}, w={ppx.w}, h={ppx.h} px")
    lines.append("")

    lines.append("## Overlapping UI panes")
    if bundle.panes:
        for pane in bundle.panes:
            pr = pane.rect_pt
            srcs = ", ".join(f"`{s}`" for s in pane.source_files) if pane.source_files else "none"
            lines.append(
                f"- `{pane.pane}`: overlap={pane.overlap_share * 100.0:.1f}%, "
                f"rect=({pr.x:.1f}, {pr.y:.1f}, {pr.w:.1f}, {pr.h:.1f}) pt, "
                f"modal={str(pane.is_modal).lower()}, sources={srcs}"
            )
    else:
        lines.append("- None recorded")
    lines.append("")

    lines.append("## Visible paint_text runs in region")
    if bundle.visible_texts:
        for run in bundle.visible_texts:
            tr = run.rect_pt
            lines.append(
                f"- {json.dumps(run.text, ensure_ascii=False)} "
                f"[face={run.face_kind}, size={run.size_pt:.1f}pt, "
                f"rect=({tr.x:.1f}, {tr.y:.1f}, {tr.w:.1f}, {tr.h:.1f})pt, "
                f"overlay={str(run.is_overlay).lower()}]"
            )
    else:
        lines.append("- None recorded")
    lines.append("")

    lines.append("## Domain snapshot")
    lines.append(
        f"- Shell: view_mode=`{dom.view_mode}`, prefs_open={str(dom.prefs_open).lower()}, "
        f"theme=`{dom.theme}`, language=`{dom.language}`, "
        f"left_pane_open={str(dom.left_pane_open).lower()}, right_pane_open={str(dom.right_pane_open).lower()}, "
        f"status_banner={json.dumps(dom.status_banner, ensure_ascii=False)}"
    )

    if dom.problem is not None:
        prob = dom.problem
        lines.append(
            f"- Problem: `{prob.id}` ({prob.tag}: {prob.title}), room_idx={prob.room_idx}, "
            f"realm=`{prob.realm}`, chapter=`{prob.chapter_title}`, status=`{prob.status}`, "
            f"time_limit_ms={prob.time_limit_ms}, memory_limit_mb={prob.memory_limit_mb}"
        )

    if dom.editor is not None:
        ed = dom.editor
        lines.append(
            f"- Editor: file=`{ed.file_name}`, language=`{ed.language}`, save_status=`{ed.save_status}`, "
            f"cursor={ed.cursor_line_1based}:{ed.cursor_col_1based}, "
            f"scroll=({ed.scroll_x:.1f}, {ed.scroll_y:.1f})"
        )
        if ed.overlapped_line_start_1based is not None or ed.overlapped_line_end_1based is not None:
            lines.append(
                f"- Editor overlapped line span: "
                f"{ed.overlapped_line_start_1based}..{ed.overlapped_line_end_1based}"
            )
        if ed.overlapped_lines:
            lines.append("- Editor overlapped lines:")
            for line_text in ed.overlapped_lines:
                lines.append(f"  - {json.dumps(line_text, ensure_ascii=False)}")
        if ed.diagnostics:
            lines.append("- Editor diagnostics:")
            for diag in ed.diagnostics:
                lines.append(
                    f"  - line {diag.line_1based}, col {diag.col_1based} [{diag.severity}]: {diag.message}"
                )
        if ed.source_excerpt:
            lines.append("- Editor source excerpt:")
            lines.append("```text")
            lines.append(ed.source_excerpt)
            lines.append("```")

    if dom.judge_arena is not None:
        ja = dom.judge_arena
        lines.append(
            f"- Judge arena: hero=`{ja.hero_character}`, gear=`{ja.gear_tier}`, "
            f"foe={json.dumps(ja.foe_kind, ensure_ascii=False)}, phase=`{ja.arena_phase}`, "
            f"progress={ja.arena_progress:.2f}, running={str(ja.is_running).lower()}, "
            f"trial_kind={json.dumps(ja.trial_kind, ensure_ascii=False)}, "
            f"verdict={json.dumps(ja.overall_verdict, ensure_ascii=False)}, "
            f"cases={ja.passed_cases}/{ja.total_cases}, "
            f"picked_card={json.dumps(ja.picked_card, ensure_ascii=False)}, "
            f"composer_open={str(ja.composer_open).lower()}"
        )

    if dom.map is not None:
        mp = dom.map
        lines.append(
            f"- Map: view_floor={mp.view_floor}, floor_depth_1based={mp.floor_depth_1based}, "
            f"realm=`{mp.realm}`, selected_room_idx={mp.selected_room_idx}, "
            f"hovered_room_idx={mp.hovered_room_idx}"
        )
        if mp.hit_rooms:
            lines.append("- Map hit rooms in selection:")
            for room in mp.hit_rooms:
                lines.append(
                    f"  - room_idx={room.room_idx}, problem_id={json.dumps(room.problem_id, ensure_ascii=False)}, "
                    f"title={json.dumps(room.title, ensure_ascii=False)}, status=`{room.status}`, "
                    f"selected={str(room.is_selected).lower()}"
                )

    if dom.debug is not None:
        dbg = dom.debug
        stack = " -> ".join(dbg.call_stack) if dbg.call_stack else "empty"
        lines.append(
            f"- Debugger: recording={str(dbg.recording).lower()}, "
            f"trace_ending={json.dumps(dbg.trace_ending, ensure_ascii=False)}, "
            f"step={dbg.step_pos_1based}/{dbg.step_count}, "
            f"active_line_1based={dbg.active_line_1based}, call_stack=`{stack}`, "
            f"story={json.dumps(dbg.story, ensure_ascii=False)}"
        )
        if dbg.watches:
            lines.append("- Debugger watches:")
            for watch in dbg.watches:
                lines.append(
                    f"  - `{watch.name}` = {json.dumps(watch.current_value, ensure_ascii=False)} "
                    f"(changes={watch.change_count})"
                )
        if dbg.hit_machines:
            lines.append("- Debugger hit factory machines in selection:")
            for mach in dbg.hit_machines:
                mr = mach.screen_rect_pt
                lines.append(
                    f"  - role=`{mach.role}`, name=`{mach.name}`, kind=`{mach.value_kind}`, "
                    f"value={json.dumps(mach.current_value, ensure_ascii=False)}, "
                    f"watched={str(mach.is_watched).lower()}, "
                    f"rect=({mr.x:.1f}, {mr.y:.1f}, {mr.w:.1f}, {mr.h:.1f})pt"
                )
    lines.append("")

    lines.append("## Repository package boundaries (`tools/check.py` `ALLOWED`)")
    lines.append(
        "- Feature packages (`app/rippope/map`, `app/rippope/prefs`, `app/rippope/debug`, "
        "`app/rippope/run`, `app/rippope/edit`, and `app/rippope/dev`) may import `app/rippope` "
        "and their declared `pkg/*` packages, never one another."
    )
    lines.append(
        "- Core `pkg/*` packages cannot import `app/*`, and any dependency change must match "
        "`package.blood` and `ALLOWED` in `tools/check.py`."
    )
    touched_pkgs: list[str] = []
    for src in all_sources:
        pkg = _owning_package(src)
        if pkg is not None and pkg not in touched_pkgs:
            touched_pkgs.append(pkg)
    for pkg in touched_pkgs:
        allowed_list = ", ".join(f"`{dep}`" for dep in ALLOWED_DEPS[pkg]) or "none"
        lines.append(f"- Allowed imports for `{pkg}`: {allowed_list}")
    lines.append("")

    lines.append("## Required output")
    lines.append(
        "1. Compare the attached crop image and full-window callout image against "
        "the developer comment, visible text runs, and domain snapshot."
    )
    lines.append("2. State the root cause with exact `path/to/file.blood:line` citations.")
    if apply:
        lines.append(
            "3. Apply the minimal Blood fix within `tools/check.py` `ALLOWED` boundaries and summarize the diff."
        )
    else:
        lines.append(
            "3. Propose the minimal Blood fix as a concrete patch within `tools/check.py` `ALLOWED` boundaries."
        )
    lines.append(
        "4. Name the exact verification command (`python3 tools/check.py types deps tests` "
        "or a targeted `blood test` invocation)."
    )
    return "\n".join(lines)


def build_gemini_command(
    bundle: FeedbackBundle,
    config: ReviewConfig,
    prompt: str | None = None,
) -> list[str]:
    resolved_prompt = (
        prompt if prompt is not None else build_prompt(bundle, apply=config.apply, root=config.root)
    )
    approval_mode = "auto_edit" if config.apply else "default"
    include_dir = str(bundle.bundle_dir.parent.resolve())

    cmd = [config.gemini_bin]
    if config.model:
        cmd.extend(["--model", config.model])
    cmd.extend(["--approval-mode", approval_mode])
    cmd.extend(["--include-directories", include_dir])
    if config.interactive:
        cmd.extend(["--prompt-interactive", resolved_prompt])
    else:
        cmd.extend(["--prompt", resolved_prompt])
    return cmd


def write_atomic_bytes(path: pathlib.Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def _utc_now_rfc3339() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _as_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _tail_text(text: str, limit: int = STDERR_TAIL_LIMIT) -> str:
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[-limit:]


def write_review_sidecars(
    bundle: FeedbackBundle,
    *,
    markdown: str | None,
    receipt: ReviewReceipt,
) -> None:
    md_path = _validate_bundle_rel_path(receipt.markdown_file, bundle.bundle_dir, "markdown_file")
    if markdown is not None:
        normalized_md = markdown if markdown.endswith("\n") else markdown + "\n"
        write_atomic_bytes(md_path, normalized_md.encode("utf-8"))
    elif receipt.status == "failed":
        md_path.unlink(missing_ok=True)

    receipt_bytes = (json.dumps(receipt.to_json_dict(), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    write_atomic_bytes(bundle.bundle_dir / "review.json", receipt_bytes)


def _format_dry_run(bundle: FeedbackBundle, cmd: Sequence[str], prompt: str) -> str:
    display_argv = [*cmd[:-1], "<PROMPT>"]
    return "\n".join(
        [
            f"=== Bundle: {bundle.bundle_id} ===",
            f"Command: {shlex.join(display_argv)}",
            "--- Prompt ---",
            prompt,
        ]
    )


def review_bundle(
    bundle: FeedbackBundle,
    config: ReviewConfig,
    *,
    out_stream: TextIO = sys.stdout,
    err_stream: TextIO = sys.stderr,
) -> ReviewOutcome:
    prompt = build_prompt(bundle, apply=config.apply, root=config.root)
    cmd = build_gemini_command(bundle, config, prompt=prompt)

    if config.dry_run:
        print(_format_dry_run(bundle, cmd, prompt), file=out_stream)
        return ReviewOutcome(bundle=bundle, action="dry_run", exit_code=0)

    if config.interactive:
        try:
            proc = subprocess.run(cmd, cwd=config.root, check=False)
        except OSError as exc:
            print(f"error: unable to launch {config.gemini_bin}: {exc}", file=err_stream)
            return ReviewOutcome(bundle=bundle, action="failed", exit_code=127)
        return ReviewOutcome(
            bundle=bundle,
            action="interactive" if proc.returncode == 0 else "failed",
            exit_code=proc.returncode,
        )

    existing_receipt = load_receipt(bundle.bundle_dir)
    if not config.force and is_bundle_fresh(bundle, existing_receipt, model=config.model):
        print(f"skip  {bundle.bundle_id} (already reviewed)", file=out_stream)
        return ReviewOutcome(bundle=bundle, action="skipped", exit_code=0, receipt=existing_receipt)

    approval_mode = "auto_edit" if config.apply else "default"
    try:
        proc = subprocess.run(
            cmd,
            cwd=config.root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=config.timeout_sec,
            check=False,
        )
        exit_code = proc.returncode
        stdout_text = proc.stdout
        stderr_tail = _tail_text(proc.stderr)
    except subprocess.TimeoutExpired as exc:
        exit_code = 124
        stdout_text = _as_text(exc.stdout)
        timeout_note = f"gemini timed out after {config.timeout_sec:g}s"
        raw_err = _as_text(exc.stderr)
        stderr_tail = _tail_text(f"{raw_err}\n{timeout_note}" if raw_err else timeout_note)
    except OSError as exc:
        exit_code = 127
        stdout_text = ""
        stderr_tail = _tail_text(str(exc))

    succeeded = exit_code == 0 and bool(stdout_text.strip())
    if exit_code == 0 and not stdout_text.strip() and not stderr_tail:
        stderr_tail = "gemini exited 0 with empty stdout"

    status = "reviewed" if succeeded else "failed"
    markdown_payload = stdout_text if stdout_text.strip() else None
    receipt = ReviewReceipt(
        bundle_id=bundle.bundle_id,
        reviewed_at_rfc3339=_utc_now_rfc3339(),
        status=status,
        input_sha256=bundle.input_sha256,
        model=config.model,
        approval_mode=approval_mode,
        exit_code=exit_code if succeeded else (exit_code or 1),
        markdown_file="review.md",
        stderr_tail=stderr_tail,
    )
    write_review_sidecars(bundle, markdown=markdown_payload, receipt=receipt)

    if succeeded:
        print(f"ok    {bundle.bundle_id} -> {bundle.bundle_dir / receipt.markdown_file}", file=out_stream)
        return ReviewOutcome(bundle=bundle, action="reviewed", exit_code=0, receipt=receipt)

    detail = f": {stderr_tail}" if stderr_tail else ""
    print(f"FAIL  {bundle.bundle_id} (exit {receipt.exit_code}){detail}", file=err_stream)
    return ReviewOutcome(bundle=bundle, action="failed", exit_code=receipt.exit_code, receipt=receipt)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tools/review_feedback.py",
        description="Validate rippope --dev feedback bundles and ingest them with Gemini CLI.",
    )
    parser.add_argument(
        "--dir",
        type=pathlib.Path,
        default=DEFAULT_FEEDBACK_DIR,
        help="Feedback root directory (default: build/feedback).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Print a table of discovered bundles without calling Gemini.",
    )
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Select only the newest committed bundle.",
    )
    parser.add_argument(
        "--id",
        dest="bundle_ids",
        action="append",
        default=[],
        metavar="BUNDLE_ID",
        help="Select a bundle by exact ID or unique prefix. Repeatable.",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Run Gemini in --prompt-interactive mode attached to the terminal for one bundle.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Use --approval-mode auto_edit instead of read-only default mode.",
    )
    parser.add_argument(
        "-m",
        "--model",
        default=None,
        help="Pass --model MODEL to Gemini.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-run review even when a matching review.json and review.md already exist.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the resolved Gemini command and prompt without running Gemini or writing sidecars.",
    )
    parser.add_argument(
        "--gemini-bin",
        default=DEFAULT_GEMINI_BIN,
        metavar="PATH",
        help="Path to the Gemini CLI executable.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=300.0,
        metavar="SECONDS",
        help="Batch subprocess timeout in seconds (default: 300).",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    root: pathlib.Path = ROOT,
    out_stream: TextIO = sys.stdout,
    err_stream: TextIO = sys.stderr,
) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.timeout <= 0:
        print("error: --timeout must be positive", file=err_stream)
        return 2

    feedback_dir = args.dir.expanduser().resolve()
    bundles, errors = scan_bundles(feedback_dir, root=root)
    for folder, exc in errors:
        print(f"warning: skipping invalid bundle {folder.name}: {exc}", file=err_stream)

    try:
        selected = select_bundles(bundles, bundle_ids=args.bundle_ids, latest=args.latest)
    except BundleError as exc:
        print(f"error: {exc}", file=err_stream)
        return 1

    if args.list:
        print(format_bundle_table(selected, model=args.model), file=out_stream)
        return 0

    if not selected:
        if errors:
            return 1
        print(f"No committed feedback bundles found in {feedback_dir}.", file=out_stream)
        return 0

    if args.interactive and len(selected) != 1:
        print(
            "error: --interactive requires a single bundle; pass --latest or --id BUNDLE_ID",
            file=err_stream,
        )
        return 2

    config = ReviewConfig(
        feedback_dir=feedback_dir,
        root=root,
        gemini_bin=args.gemini_bin,
        model=args.model,
        apply=args.apply,
        interactive=args.interactive,
        force=args.force,
        dry_run=args.dry_run,
        timeout_sec=args.timeout,
    )

    failed = False
    for index, bundle in enumerate(selected):
        if config.dry_run and index > 0:
            print("", file=out_stream)
        outcome = review_bundle(bundle, config, out_stream=out_stream, err_stream=err_stream)
        if outcome.exit_code != 0:
            failed = True
        if config.interactive:
            return outcome.exit_code

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

import copy
from dataclasses import FrozenInstanceError
import io
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zlib

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import check as repo_check
import review_feedback as rf


def make_1x1_rgba_png() -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    idat = zlib.compress(b"\x00\x14\x0e\x1c\xff")
    return rf.PNG_SIGNATURE + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def golden_editor_payload(bundle_id: str = "20261224T193000Z_12345_1_editor") -> dict:
    return {
        "schema_version": 1,
        "bundle_id": bundle_id,
        "created_at_rfc3339": "2026-12-24T19:30:00Z",
        "comment": "The code gutter line numbers look too close to the left border.",
        "crop_png": "crop.png",
        "screen_png": "screen.png",
        "geometry": {
            "window_w_pt": 1320.0,
            "window_h_pt": 840.0,
            "backing_scale": 2.0,
            "window_w_px": 2640,
            "window_h_px": 1680,
            "logical_pt": {"x": 320.0, "y": 90.0, "w": 180.0, "h": 140.0},
            "pixel_px": {"x": 640, "y": 180, "w": 360, "h": 280},
        },
        "candidate_source_files": [
            "app/rippope/edit/viewport.blood",
            "app/rippope/edit/edit.blood",
            "pkg/editor/editor.blood",
        ],
        "panes": [
            {
                "pane": "code_viewport",
                "rect_pt": {"x": 320.0, "y": 84.0, "w": 640.0, "h": 720.0},
                "overlap_share": 1.0,
                "is_modal": False,
                "source_files": [
                    "app/rippope/edit/viewport.blood",
                    "app/rippope/edit/edit.blood",
                    "pkg/editor/editor.blood",
                ],
            }
        ],
        "visible_texts": [
            {
                "text": "1",
                "rect_pt": {"x": 328.0, "y": 96.0, "w": 18.0, "h": 20.0},
                "size_pt": 14.0,
                "face_kind": "code",
                "is_overlay": False,
            },
            {
                "text": "#include <bits/stdc++.h>",
                "rect_pt": {"x": 364.0, "y": 96.0, "w": 216.0, "h": 20.0},
                "size_pt": 14.0,
                "face_kind": "code",
                "is_overlay": False,
            },
        ],
        "domain": {
            "view_mode": "editor",
            "prefs_open": False,
            "theme": "Lantern Vault",
            "language": "C++20",
            "left_pane_open": True,
            "right_pane_open": True,
            "status_banner": "Saved",
            "problem": {
                "room_idx": 0,
                "id": "cses/1068",
                "tag": "CSES 1068",
                "title": "Weird Algorithm",
                "realm": "Introductory Problems",
                "chapter_title": "Introductory Problems",
                "status": "available",
                "time_limit_ms": 1000,
                "memory_limit_mb": 512,
            },
            "editor": {
                "file_name": "cses/1068.cpp",
                "language": "C++20",
                "save_status": "saved",
                "cursor_line_1based": 1,
                "cursor_col_1based": 1,
                "scroll_x": 0.0,
                "scroll_y": 0.0,
                "overlapped_line_start_1based": 1,
                "overlapped_line_end_1based": 6,
                "overlapped_lines": [
                    "#include <bits/stdc++.h>",
                    "using namespace std;",
                ],
                "source_excerpt": "#include <bits/stdc++.h>\nusing namespace std;\n...",
                "diagnostics": [
                    {
                        "line_1based": 7,
                        "col_1based": 13,
                        "severity": "error",
                        "message": "use of undeclared identifier 'missing_var'",
                    }
                ],
            },
            "judge_arena": {
                "hero_character": "Ca++erine",
                "gear_tier": "Scribe",
                "foe_kind": "Cinder Imp",
                "arena_phase": "rest",
                "arena_progress": 0.0,
                "is_running": False,
                "trial_kind": "official",
                "overall_verdict": None,
                "passed_cases": 0,
                "total_cases": 0,
                "picked_card": None,
                "composer_open": False,
            },
            "map": None,
            "debug": None,
        },
    }


def golden_map_payload(bundle_id: str = "20261224T193100Z_12345_2_map") -> dict:
    payload = golden_editor_payload(bundle_id)
    payload["created_at_rfc3339"] = "2026-12-24T19:31:00Z"
    payload["comment"] = "The selected dungeon room torch overlaps the bridge curb."
    payload["candidate_source_files"] = ["app/rippope/map/draw.blood", "app/rippope/map/map.blood"]
    payload["panes"] = [
        {
            "pane": "dungeon_map",
            "rect_pt": {"x": 0.0, "y": 48.0, "w": 1320.0, "h": 792.0},
            "overlap_share": 1.0,
            "is_modal": False,
            "source_files": ["app/rippope/map/draw.blood", "app/rippope/map/map.blood"],
        }
    ]
    payload["visible_texts"] = [
        {
            "text": "Weird Algorithm",
            "rect_pt": {"x": 510.0, "y": 320.0, "w": 140.0, "h": 22.0},
            "size_pt": 15.0,
            "face_kind": "ui",
            "is_overlay": False,
        }
    ]
    payload["domain"]["view_mode"] = "map"
    payload["domain"]["editor"] = None
    payload["domain"]["judge_arena"] = None
    payload["domain"]["map"] = {
        "view_floor": 0,
        "floor_depth_1based": 1,
        "realm": "Introductory Problems",
        "selected_room_idx": 0,
        "hovered_room_idx": None,
        "hit_rooms": [
            {
                "room_idx": 0,
                "problem_id": "cses/1068",
                "title": "Weird Algorithm",
                "status": "available",
                "is_selected": True,
            }
        ],
    }
    return payload


def golden_debug_payload(bundle_id: str = "20261224T193200Z_12345_3_debug") -> dict:
    payload = golden_editor_payload(bundle_id)
    payload["created_at_rfc3339"] = "2026-12-24T19:32:00Z"
    payload["comment"] = "Watched scalar badge clips against the machine header."
    payload["candidate_source_files"] = [
        "app/rippope/debug/draw.blood",
        "app/rippope/debug/factory.blood",
        "app/rippope/debug/debug.blood",
    ]
    payload["panes"] = [
        {
            "pane": "debug_factory",
            "rect_pt": {"x": 400.0, "y": 84.0, "w": 920.0, "h": 720.0},
            "overlap_share": 0.85,
            "is_modal": False,
            "source_files": ["app/rippope/debug/draw.blood", "app/rippope/debug/factory.blood"],
        }
    ]
    payload["domain"]["view_mode"] = "debug"
    payload["domain"]["debug"] = {
        "recording": False,
        "trace_ending": "completed",
        "step_pos_1based": 3,
        "step_count": 12,
        "active_line_1based": 9,
        "call_stack": ["main"],
        "story": "n becomes 3",
        "watches": [{"name": "n", "current_value": "3", "change_count": 2}],
        "hit_machines": [
            {
                "role": "var",
                "name": "n",
                "value_kind": "scalar",
                "current_value": "3",
                "is_watched": True,
                "screen_rect_pt": {"x": 420.0, "y": 140.0, "w": 160.0, "h": 92.0},
            }
        ],
    }
    return payload


def golden_prefs_payload(bundle_id: str = "20261224T193300Z_12345_4_prefs") -> dict:
    payload = golden_editor_payload(bundle_id)
    payload["created_at_rfc3339"] = "2026-12-24T19:33:00Z"
    payload["comment"] = "Theme swatch label wraps onto two lines inside preferences."
    payload["candidate_source_files"] = ["app/rippope/prefs/prefs.blood"]
    payload["panes"] = [
        {
            "pane": "prefs_modal",
            "rect_pt": {"x": 380.0, "y": 160.0, "w": 560.0, "h": 480.0},
            "overlap_share": 1.0,
            "is_modal": True,
            "source_files": ["app/rippope/prefs/prefs.blood"],
        }
    ]
    payload["domain"]["prefs_open"] = True
    del payload["domain"]["map"]
    del payload["domain"]["debug"]
    return payload


def write_bundle(
    feedback_dir: pathlib.Path,
    payload: dict,
    *,
    folder_name: str | None = None,
    crop_bytes: bytes = rf.PNG_SIGNATURE,
    screen_bytes: bytes | None = None,
    write_context: bool = True,
) -> pathlib.Path:
    bundle_dir = feedback_dir / (folder_name or payload["bundle_id"])
    bundle_dir.mkdir(parents=True, exist_ok=True)
    (bundle_dir / "crop.png").write_bytes(crop_bytes)
    (bundle_dir / "screen.png").write_bytes(screen_bytes if screen_bytes is not None else make_1x1_rgba_png())
    if write_context:
        (bundle_dir / "context.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return bundle_dir


class TestBundleParsingAndDiscovery(unittest.TestCase):
    def test_parses_golden_editor_map_debug_and_prefs_shapes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fb_dir = pathlib.Path(tmp)
            ed_dir = write_bundle(fb_dir, golden_editor_payload())
            mp_dir = write_bundle(fb_dir, golden_map_payload())
            dbg_dir = write_bundle(fb_dir, golden_debug_payload())
            pf_dir = write_bundle(fb_dir, golden_prefs_payload())

            ed = rf.load_bundle(ed_dir)
            self.assertEqual(ed.schema_version, 1)
            self.assertEqual(ed.domain.view_mode, "editor")
            self.assertFalse(ed.domain.prefs_open)
            self.assertIsNotNone(ed.domain.editor)
            assert ed.domain.editor is not None
            self.assertEqual(ed.domain.editor.diagnostics[0].line_1based, 7)
            self.assertEqual(len(ed.input_sha256), 64)
            with self.assertRaises(FrozenInstanceError):
                setattr(ed, "comment", "mutated")

            mp = rf.load_bundle(mp_dir)
            self.assertEqual(mp.domain.view_mode, "map")
            self.assertIsNone(mp.domain.editor)
            self.assertIsNotNone(mp.domain.map)
            assert mp.domain.map is not None
            self.assertIsNone(mp.domain.map.hovered_room_idx)
            self.assertEqual(mp.domain.map.hit_rooms[0].problem_id, "cses/1068")

            dbg = rf.load_bundle(dbg_dir)
            self.assertEqual(dbg.domain.view_mode, "debug")
            self.assertIsNotNone(dbg.domain.debug)
            assert dbg.domain.debug is not None
            self.assertEqual(dbg.domain.debug.story, "n becomes 3")
            self.assertEqual(dbg.domain.debug.watches[0].name, "n")
            self.assertEqual(dbg.domain.debug.hit_machines[0].value_kind, "scalar")

            pf = rf.load_bundle(pf_dir)
            self.assertTrue(pf.domain.prefs_open)
            self.assertTrue(pf.panes[0].is_modal)
            self.assertIsNone(pf.domain.map)
            self.assertIsNone(pf.domain.debug)

    def test_skips_uncommitted_folders_and_orders_committed_bundles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fb_dir = pathlib.Path(tmp)
            p2 = golden_editor_payload("20261224T193000Z_12345_2_editor")
            p10 = golden_editor_payload("20261224T193000Z_12345_10_editor")
            write_bundle(fb_dir, p10)
            write_bundle(fb_dir, p2)
            write_bundle(fb_dir, golden_map_payload("in_flight_capture"), write_context=False)

            err = io.StringIO()
            bundles, errors = rf.scan_bundles(fb_dir)
            self.assertEqual(errors, [])
            self.assertEqual(
                [b.bundle_id for b in bundles],
                ["20261224T193000Z_12345_2_editor", "20261224T193000Z_12345_10_editor"],
            )
            discovered = rf.discover_bundles(fb_dir, err_stream=err)
            self.assertEqual(len(discovered), 2)
            self.assertEqual(err.getvalue(), "")

    def test_rejects_traversal_bad_schema_and_non_png(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fb_dir = pathlib.Path(tmp)
            (fb_dir / "evil.png").write_bytes(rf.PNG_SIGNATURE)

            bad_schema = golden_editor_payload("bad_schema")
            bad_schema["schema_version"] = 99
            d_schema = write_bundle(fb_dir, bad_schema)
            with self.assertRaisesRegex(rf.BundleError, "schema_version"):
                rf.load_bundle(d_schema)

            bool_schema = golden_editor_payload("bool_schema")
            bool_schema["schema_version"] = True
            d_bool = write_bundle(fb_dir, bool_schema)
            with self.assertRaisesRegex(rf.BundleError, "integer"):
                rf.load_bundle(d_bool)

            bad_crop = golden_editor_payload("traversal_crop")
            bad_crop["crop_png"] = "../evil.png"
            d_crop = write_bundle(fb_dir, bad_crop)
            with self.assertRaisesRegex(rf.BundleError, "escapes bundle_dir"):
                rf.load_bundle(d_crop)

            d_symlink = write_bundle(fb_dir, golden_editor_payload("symlink_crop"))
            (d_symlink / "crop.png").unlink()
            (d_symlink / "crop.png").symlink_to(fb_dir / "evil.png")
            with self.assertRaisesRegex(rf.BundleError, "escapes bundle_dir"):
                rf.load_bundle(d_symlink)

            bad_source = golden_editor_payload("traversal_source")
            bad_source["candidate_source_files"] = ["../outside.blood"]
            d_source = write_bundle(fb_dir, bad_source)
            with self.assertRaisesRegex(rf.BundleError, "escapes repository root"):
                rf.load_bundle(d_source)

            bad_pane_src = golden_editor_payload("traversal_pane")
            bad_pane_src["panes"][0]["source_files"] = ["../../outside.blood"]
            d_pane = write_bundle(fb_dir, bad_pane_src)
            with self.assertRaisesRegex(rf.BundleError, "escapes repository root"):
                rf.load_bundle(d_pane)

            d_non_png = write_bundle(
                fb_dir,
                golden_editor_payload("non_png_crop"),
                crop_bytes=b"NOT_A_PNG_HEADER",
            )
            with self.assertRaisesRegex(rf.BundleError, "PNG signature"):
                rf.load_bundle(d_non_png)

            write_bundle(fb_dir, golden_editor_payload("valid_bundle"))
            err = io.StringIO()
            valid = rf.discover_bundles(fb_dir, err_stream=err)
            self.assertEqual([b.bundle_id for b in valid], ["valid_bundle"])
            self.assertIn("skipping invalid bundle", err.getvalue())


class TestListAndSelection(unittest.TestCase):
    def test_list_table_shows_pending_reviewed_and_failed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fb_dir = pathlib.Path(tmp)
            ed_dir = write_bundle(fb_dir, golden_editor_payload())
            mp_dir = write_bundle(fb_dir, golden_map_payload())
            write_bundle(fb_dir, golden_prefs_payload())

            out = io.StringIO()
            err = io.StringIO()
            code = rf.main(["--dir", str(fb_dir), "--list"], out_stream=out, err_stream=err)
            self.assertEqual(code, 0)
            lines = out.getvalue().strip().splitlines()
            self.assertEqual(len(lines), 4)
            self.assertIn("BUNDLE_ID", lines[0])
            self.assertIn("STATUS", lines[0])
            self.assertTrue(all("pending" in line for line in lines[1:]))
            self.assertIn("editor+prefs", lines[3])

            ed_bundle = rf.load_bundle(ed_dir)
            rf.write_review_sidecars(
                ed_bundle,
                markdown="# Diagnosis\nRoot cause in viewport.blood:42\n",
                receipt=rf.ReviewReceipt(
                    bundle_id=ed_bundle.bundle_id,
                    reviewed_at_rfc3339="2026-12-24T19:35:00Z",
                    status="reviewed",
                    input_sha256=ed_bundle.input_sha256,
                    model=None,
                    approval_mode="default",
                    exit_code=0,
                    markdown_file="review.md",
                    stderr_tail="",
                ),
            )
            mp_bundle = rf.load_bundle(mp_dir)
            rf.write_review_sidecars(
                mp_bundle,
                markdown=None,
                receipt=rf.ReviewReceipt(
                    bundle_id=mp_bundle.bundle_id,
                    reviewed_at_rfc3339="2026-12-24T19:35:10Z",
                    status="failed",
                    input_sha256=mp_bundle.input_sha256,
                    model=None,
                    approval_mode="default",
                    exit_code=1,
                    markdown_file="review.md",
                    stderr_tail="rate limited",
                ),
            )

            out_after = io.StringIO()
            self.assertEqual(rf.main(["--dir", str(fb_dir), "--list"], out_stream=out_after), 0)
            rows = out_after.getvalue().strip().splitlines()
            self.assertIn("reviewed", rows[1])
            self.assertIn("failed", rows[2])
            self.assertIn("pending", rows[3])

    def test_selection_supports_exact_prefix_and_latest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fb_dir = pathlib.Path(tmp)
            write_bundle(fb_dir, golden_editor_payload("20261224T193000Z_100_1_editor"))
            write_bundle(fb_dir, golden_map_payload("20261224T193100Z_100_2_map"))
            bundles = rf.discover_bundles(fb_dir)

            latest = rf.select_bundles(bundles, latest=True)
            self.assertEqual([b.bundle_id for b in latest], ["20261224T193100Z_100_2_map"])

            by_prefix = rf.select_bundles(bundles, bundle_ids=["20261224T193000Z"])
            self.assertEqual([b.bundle_id for b in by_prefix], ["20261224T193000Z_100_1_editor"])

            with self.assertRaisesRegex(rf.BundleError, "ambiguous"):
                rf.select_bundles(bundles, bundle_ids=["20261224T193"])

            with self.assertRaisesRegex(rf.BundleError, "no bundle matches"):
                rf.select_bundles(bundles, bundle_ids=["does_not_exist"])

            with self.assertRaisesRegex(rf.BundleError, "cannot be combined"):
                rf.select_bundles(bundles, bundle_ids=["20261224T193000Z"], latest=True)


class TestPromptAndCommandConstruction(unittest.TestCase):
    def test_command_and_dry_run_include_required_attachments_and_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fb_dir = pathlib.Path(tmp) / "feedback"
            ed_payload = golden_editor_payload()
            ed_payload["candidate_source_files"].append("app/rippope/edit/not_on_disk.blood")
            ed_dir = write_bundle(fb_dir, ed_payload)
            mp_dir = write_bundle(fb_dir, golden_map_payload())
            dbg_dir = write_bundle(fb_dir, golden_debug_payload())

            ed_bundle = rf.load_bundle(ed_dir)
            default_cfg = rf.ReviewConfig(feedback_dir=fb_dir, gemini_bin="/opt/homebrew/bin/gemini")
            cmd = rf.build_gemini_command(ed_bundle, default_cfg)

            self.assertEqual(cmd[0], "/opt/homebrew/bin/gemini")
            self.assertIn("--include-directories", cmd)
            inc_idx = cmd.index("--include-directories")
            self.assertEqual(cmd[inc_idx + 1], str(fb_dir.resolve()))
            self.assertIn("--approval-mode", cmd)
            self.assertEqual(cmd[cmd.index("--approval-mode") + 1], "default")
            self.assertEqual(cmd[-2], "--prompt")

            prompt = cmd[-1]
            self.assertIn(f"@{ed_bundle.crop_path.resolve().as_posix()}", prompt)
            self.assertIn(f"@{ed_bundle.screen_path.resolve().as_posix()}", prompt)
            self.assertIn("@app/rippope/edit/viewport.blood", prompt)
            self.assertIn("@app/rippope/edit/edit.blood", prompt)
            self.assertIn("@pkg/editor/editor.blood", prompt)
            self.assertNotIn("@app/rippope/edit/not_on_disk.blood", prompt)
            self.assertIn("`app/rippope/edit/not_on_disk.blood`", prompt)
            self.assertIn('"#include <bits/stdc++.h>"', prompt)
            self.assertIn("use of undeclared identifier 'missing_var'", prompt)
            self.assertIn("Allowed imports for `app/rippope/edit`", prompt)

            apply_cfg = rf.ReviewConfig(
                feedback_dir=fb_dir,
                gemini_bin="/opt/homebrew/bin/gemini",
                model="gemini-2.5-pro",
                apply=True,
                interactive=True,
            )
            apply_cmd = rf.build_gemini_command(ed_bundle, apply_cfg)
            self.assertEqual(apply_cmd[apply_cmd.index("--approval-mode") + 1], "auto_edit")
            self.assertEqual(apply_cmd[apply_cmd.index("--model") + 1], "gemini-2.5-pro")
            self.assertEqual(apply_cmd[-2], "--prompt-interactive")

            mp_prompt = rf.build_prompt(rf.load_bundle(mp_dir))
            self.assertIn("Map hit rooms in selection", mp_prompt)
            self.assertIn('"cses/1068"', mp_prompt)

            dbg_prompt = rf.build_prompt(rf.load_bundle(dbg_dir))
            self.assertIn("Debugger hit factory machines in selection", dbg_prompt)
            self.assertIn('"n becomes 3"', dbg_prompt)
            self.assertIn("role=`var`, name=`n`, kind=`scalar`", dbg_prompt)

            out = io.StringIO()
            err = io.StringIO()
            rc = rf.main(
                ["--dir", str(fb_dir), "--id", ed_bundle.bundle_id, "--apply", "--dry-run"],
                out_stream=out,
                err_stream=err,
            )
            self.assertEqual(rc, 0)
            dry_text = out.getvalue()
            self.assertIn("--approval-mode auto_edit", dry_text)
            self.assertIn("--include-directories", dry_text)
            self.assertIn("@app/rippope/edit/viewport.blood", dry_text)
            self.assertFalse((ed_dir / "review.md").exists())
            self.assertFalse((ed_dir / "review.json").exists())

    def test_prompt_uses_repo_relative_paths_when_bundle_is_under_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_root_str:
            fake_root = pathlib.Path(tmp_root_str)
            src_file = fake_root / "app" / "rippope" / "edit" / "viewport.blood"
            src_file.parent.mkdir(parents=True, exist_ok=True)
            src_file.write_text("namespace rippope.edit\n", encoding="utf-8")

            fb_dir = fake_root / "build" / "feedback"
            b_dir = write_bundle(fb_dir, golden_editor_payload())
            bundle = rf.load_bundle(b_dir, root=fake_root)
            prompt = rf.build_prompt(bundle, root=fake_root)
            self.assertIn("@build/feedback/" + bundle.bundle_id + "/crop.png", prompt)
            self.assertIn("@build/feedback/" + bundle.bundle_id + "/screen.png", prompt)
            self.assertIn("@app/rippope/edit/viewport.blood", prompt)

    def test_allowed_deps_table_matches_tools_check_py(self) -> None:
        expected = {pkg: tuple(deps) for pkg, deps in repo_check.ALLOWED.items()}
        self.assertEqual(rf.ALLOWED_DEPS, expected)


class TestBatchExecutionAndIdempotency(unittest.TestCase):
    def _make_fake_gemini(
        self,
        directory: pathlib.Path,
        calls_path: pathlib.Path,
        last_args_path: pathlib.Path,
        state_path: pathlib.Path,
    ) -> pathlib.Path:
        script = directory / "fake_gemini.sh"
        script.write_text(
            "#!/bin/sh\n"
            f'CALLS="{calls_path}"\n'
            f'LAST_ARGS="{last_args_path}"\n'
            f'STATE="{state_path}"\n'
            'printf "%s\\n" "$(pwd)" >> "$CALLS"\n'
            'printf "%s\\n" "$@" > "$LAST_ARGS"\n'
            'MODE=$(cat "$STATE" 2>/dev/null || echo "ok")\n'
            'if [ "$MODE" = "fail_once" ]; then\n'
            '  echo "ok" > "$STATE"\n'
            '  echo "quota limit exceeded" >&2\n'
            '  exit 42\n'
            'fi\n'
            'if [ "$MODE" = "sleep" ]; then\n'
            '  sleep 5\n'
            '  exit 0\n'
            'fi\n'
            'printf "# Root cause\\nAdjust gutter padding in app/rippope/edit/viewport.blood:88.\\n"\n',
            encoding="utf-8",
        )
        script.chmod(0o755)
        return script

    def test_batch_review_writes_atomic_sidecars_skips_fresh_and_reruns_on_change_or_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            fb_dir = tmp_path / "feedback"
            calls_path = tmp_path / "calls.log"
            last_args_path = tmp_path / "last_args.log"
            state_path = tmp_path / "mode.txt"
            fake_bin = self._make_fake_gemini(tmp_path, calls_path, last_args_path, state_path)

            bundle_dir = write_bundle(fb_dir, golden_editor_payload())
            ctx_path = bundle_dir / "context.json"
            os.utime(ctx_path, ns=(1_700_000_000_000_000_000, 1_700_000_000_000_000_000))
            before_bytes = ctx_path.read_bytes()
            before_mtime = ctx_path.stat().st_mtime_ns

            replace_targets: list[pathlib.Path] = []
            real_replace = os.replace

            def record_replace(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
                replace_targets.append(pathlib.Path(dst))
                real_replace(src, dst)

            with mock.patch("review_feedback.os.replace", side_effect=record_replace):
                rc1 = rf.main(
                    ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                    out_stream=io.StringIO(),
                    err_stream=io.StringIO(),
                )
            self.assertEqual(rc1, 0)
            self.assertEqual(
                replace_targets,
                [bundle_dir.resolve() / "review.md", bundle_dir.resolve() / "review.json"],
            )
            calls = calls_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(calls, [str(rf.ROOT.resolve())])
            self.assertEqual(ctx_path.read_bytes(), before_bytes)
            self.assertEqual(ctx_path.stat().st_mtime_ns, before_mtime)
            self.assertTrue((bundle_dir / "review.md").is_file())
            self.assertTrue((bundle_dir / "review.json").is_file())
            self.assertEqual([p.name for p in bundle_dir.glob("*.tmp")], [])

            receipt1 = rf.load_receipt(bundle_dir)
            self.assertIsNotNone(receipt1)
            assert receipt1 is not None
            self.assertEqual(receipt1.status, "reviewed")
            self.assertEqual(receipt1.exit_code, 0)
            self.assertIsNone(receipt1.model)

            out_skip = io.StringIO()
            rc2 = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                out_stream=out_skip,
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc2, 0)
            self.assertIn("already reviewed", out_skip.getvalue())
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 1)

            rc_model = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin), "-m", "gemini-2.5-pro"],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc_model, 0)
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 2)
            receipt_model = rf.load_receipt(bundle_dir)
            assert receipt_model is not None
            self.assertEqual(receipt_model.model, "gemini-2.5-pro")

            rc_same_model = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin), "-m", "gemini-2.5-pro"],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc_same_model, 0)
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 2)

            rc_default_model = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc_default_model, 0)
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 2)

            rc_force = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin), "--force"],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc_force, 0)
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 3)

            edited = copy.deepcopy(golden_editor_payload())
            edited["comment"] = "Updated comment: gutter numbers also misalign on 3-digit lines."
            ctx_path.write_text(json.dumps(edited, indent=2) + "\n", encoding="utf-8")
            rc_edited = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc_edited, 0)
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 4)

            (bundle_dir / "review.json").write_text("{corrupt-json", encoding="utf-8")
            rc_heal = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc_heal, 0)
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 5)

            (bundle_dir / "review.md").unlink()
            rc_missing_md = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc_missing_md, 0)
            self.assertTrue((bundle_dir / "review.md").is_file())
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 6)

            (bundle_dir / "crop.png").write_bytes(make_1x1_rgba_png())
            rc_new_crop = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc_new_crop, 0)
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 7)

    def test_nonzero_exit_records_failed_receipt_and_retries_via_shebang_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            fb_dir = tmp_path / "feedback"
            calls_path = tmp_path / "calls.log"
            last_args_path = tmp_path / "last_args.log"
            state_path = tmp_path / "mode.txt"
            state_path.write_text("fail_once\n", encoding="utf-8")
            fake_bin = self._make_fake_gemini(tmp_path, calls_path, last_args_path, state_path)

            bundle_dir = write_bundle(fb_dir, golden_editor_payload())
            cli_script = rf.ROOT / "tools" / "review_feedback.py"

            first = subprocess.run(
                [str(cli_script), "--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                cwd=rf.ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(first.returncode, 1)
            failed_receipt = rf.load_receipt(bundle_dir)
            self.assertIsNotNone(failed_receipt)
            assert failed_receipt is not None
            self.assertEqual(failed_receipt.status, "failed")
            self.assertEqual(failed_receipt.exit_code, 42)
            self.assertIn("quota limit exceeded", failed_receipt.stderr_tail)

            second = subprocess.run(
                [str(cli_script), "--dir", str(fb_dir), "--gemini-bin", str(fake_bin)],
                cwd=rf.ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(second.returncode, 0)
            passed_receipt = rf.load_receipt(bundle_dir)
            self.assertIsNotNone(passed_receipt)
            assert passed_receipt is not None
            self.assertEqual(passed_receipt.status, "reviewed")
            self.assertEqual(passed_receipt.exit_code, 0)
            self.assertIn("viewport.blood:88", (bundle_dir / "review.md").read_text(encoding="utf-8"))
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 2)

    def test_interactive_mode_requires_single_bundle_and_passes_prompt_interactive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            fb_dir = tmp_path / "feedback"
            calls_path = tmp_path / "calls.log"
            last_args_path = tmp_path / "last_args.log"
            state_path = tmp_path / "mode.txt"
            fake_bin = self._make_fake_gemini(tmp_path, calls_path, last_args_path, state_path)

            write_bundle(fb_dir, golden_editor_payload())
            write_bundle(fb_dir, golden_map_payload())

            err_multi = io.StringIO()
            rc_multi = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin), "-i"],
                out_stream=io.StringIO(),
                err_stream=err_multi,
            )
            self.assertEqual(rc_multi, 2)
            self.assertIn("single bundle", err_multi.getvalue())
            self.assertFalse(calls_path.exists())

            proc = subprocess.run(
                [
                    sys.executable,
                    str(rf.ROOT / "tools" / "review_feedback.py"),
                    "--dir",
                    str(fb_dir),
                    "--gemini-bin",
                    str(fake_bin),
                    "-i",
                    "--latest",
                ],
                cwd=rf.ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(len(calls_path.read_text(encoding="utf-8").splitlines()), 1)
            self.assertIn("--prompt-interactive", last_args_path.read_text(encoding="utf-8"))

    def test_timeout_records_failed_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            fb_dir = tmp_path / "feedback"
            calls_path = tmp_path / "calls.log"
            last_args_path = tmp_path / "last_args.log"
            state_path = tmp_path / "mode.txt"
            state_path.write_text("sleep\n", encoding="utf-8")
            fake_bin = self._make_fake_gemini(tmp_path, calls_path, last_args_path, state_path)

            bundle_dir = write_bundle(fb_dir, golden_editor_payload())
            rc = rf.main(
                ["--dir", str(fb_dir), "--gemini-bin", str(fake_bin), "--timeout", "0.1"],
                out_stream=io.StringIO(),
                err_stream=io.StringIO(),
            )
            self.assertEqual(rc, 1)
            receipt = rf.load_receipt(bundle_dir)
            self.assertIsNotNone(receipt)
            assert receipt is not None
            self.assertEqual(receipt.status, "failed")
            self.assertEqual(receipt.exit_code, 124)
            self.assertIn("timed out", receipt.stderr_tail)


if __name__ == "__main__":
    unittest.main()

"""The public build publishes no manager data (gaffer.privacy)."""

from __future__ import annotations

import json
import sqlite3

from gaffer import config, privacy
from gaffer.export import artifacts
from gaffer.store import persist


def _meta(tmp_path, **over):
    meta = {"build_mode": "generic", "entry_id": None, "league_ids": []}
    meta.update(over)
    (tmp_path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


def test_a_clean_generic_directory_passes(tmp_path):
    _meta(tmp_path)
    assert privacy.check_data_dir(tmp_path) == []


def test_every_manager_artifact_fails_the_check(tmp_path):
    _meta(tmp_path)
    for name in privacy.MANAGER_ARTIFACTS:
        (tmp_path / name).write_text("{}", encoding="utf-8")
    (tmp_path / "state").mkdir()
    for name in privacy.MANAGER_STATE:
        (tmp_path / "state" / name).write_text("", encoding="utf-8")
    problems = privacy.check_data_dir(tmp_path)
    assert len(problems) == len(privacy.MANAGER_ARTIFACTS) + len(privacy.MANAGER_STATE)


def test_a_personalised_or_identifying_meta_fails_the_check(tmp_path):
    _meta(tmp_path, build_mode="personalised", entry_id=999999,
          league_ids=[111111], entry_name="Someone", bank="5")
    problems = " ".join(privacy.check_data_dir(tmp_path))
    for needle in ("build_mode", "entry_id", "league_ids", "'entry_name'", "'bank'"):
        assert needle in problems


def test_a_missing_meta_fails_the_check(tmp_path):
    assert privacy.check_data_dir(tmp_path)


def test_the_gitignore_covers_every_forbidden_path():
    ignored = set((config.REPO_ROOT / ".gitignore").read_text(encoding="utf-8").split())
    assert not [p for p in privacy.forbidden_paths() if p not in ignored]


def test_no_manager_file_is_tracked():
    assert privacy.check_tracked(config.REPO_ROOT) == []


def test_generic_meta_nulls_every_personal_field(conn):
    for key in privacy.PERSONAL_META_FIELDS:
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                     (key, "leak"))
    meta = artifacts.build_meta(conn, "test-1", settings=config.Settings())
    assert meta["build_mode"] == "generic"
    assert meta["entry_id"] is None and meta["league_ids"] == []
    for key in privacy.PERSONAL_META_FIELDS:
        assert meta[key] is None, key


def test_personalised_meta_is_unchanged(conn):
    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('entry_name', 'Mine')")
    meta = artifacts.build_meta(
        conn, "test-1", settings=config.Settings(entry_id=999999, league_ids=[111111]))
    assert meta["entry_name"] == "Mine"
    assert meta["league_ids"] == [111111]


def test_a_generic_dump_skips_the_per_entry_tables(tmp_path):
    conn = sqlite3.connect(":memory:")
    for spec in persist.SPECS:
        conn.execute(f"CREATE TABLE {spec.table} (season TEXT, x TEXT)")
    out = persist.dump(conn, tmp_path, include_manager_state=False)
    assert "projections.ndjson" in out
    for name in privacy.MANAGER_STATE:
        assert name not in out
        assert not (persist.state_dir(tmp_path) / name).exists()
    out = persist.dump(conn, tmp_path)
    assert set(privacy.MANAGER_STATE) <= set(out)

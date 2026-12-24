"""The default data root: usable on a machine that is not the author's."""

from __future__ import annotations

from pathlib import Path

from personal_llm import config


def test_data_root_defaults_to_the_users_home_when_the_ecosystem_dir_is_absent(tmp_path, monkeypatch):
    monkeypatch.delenv("NEXUS_DATA_DIR", raising=False)
    monkeypatch.setattr(config, "ECOSYSTEM_DATA_ROOT", tmp_path / "absent", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")

    settings = config.Settings(_env_file=None)

    assert settings.data_root == tmp_path / "home" / ".personal-llm"


def test_data_root_keeps_the_ecosystem_dir_where_it_exists(tmp_path, monkeypatch):
    monkeypatch.delenv("NEXUS_DATA_DIR", raising=False)
    monkeypatch.setattr(config, "ECOSYSTEM_DATA_ROOT", tmp_path)

    assert config.Settings(_env_file=None).data_root == tmp_path

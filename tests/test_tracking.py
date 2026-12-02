from src import tracking


def test_git_info_from_repository():
    info = tracking.git_info()
    assert info["git_dirty"] in {"true", "false", "unknown"}
    assert info["git_commit"]


def test_git_info_falls_back_to_build_args(monkeypatch):
    """Inside the pipeline image there is no git: use the commit baked in at build time."""
    monkeypatch.setattr(tracking, "_git", lambda *args: None)
    monkeypatch.setenv("GIT_COMMIT", "abc1234")
    monkeypatch.setenv("GIT_DIRTY", "false")
    assert tracking.git_info() == {"git_commit": "abc1234", "git_dirty": "false"}
    monkeypatch.delenv("GIT_COMMIT")
    monkeypatch.delenv("GIT_DIRTY")
    assert tracking.git_info() == {"git_commit": "unknown", "git_dirty": "unknown"}


def test_report_changes_do_not_make_a_run_dirty(tmp_path, monkeypatch):
    """Generated reports change after every run; only code/config changes make a run dirty."""
    import subprocess

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "t")
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "r.md").write_text("v1")
    (tmp_path / "src.py").write_text("x = 1")
    git("add", ".")
    git("commit", "-qm", "init")
    monkeypatch.setattr(tracking, "PROJECT_ROOT", tmp_path)

    assert tracking.git_info()["git_dirty"] == "false"
    (tmp_path / "reports" / "r.md").write_text("v2")
    info = tracking.git_info()
    assert info["git_dirty"] == "false" and info["git_dirty_reports"] == "true"
    (tmp_path / "src.py").write_text("x = 2")
    assert tracking.git_info()["git_dirty"] == "true"

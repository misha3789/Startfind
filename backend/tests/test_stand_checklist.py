"""Offline checks for the local part of the stand checklist."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "stand_checklist.sh"
GIT = shutil.which("git")
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(
    GIT is None or BASH is None,
    reason="offline stand-checklist tests require git and bash",
)


def git(repo: Path, *args: str) -> None:
    assert GIT is not None
    subprocess.run([GIT, "-C", str(repo), *args], check=True, capture_output=True, text=True)  # noqa: S603


def make_repo(path: Path) -> Path:
    path.mkdir()
    git(path, "init", "--quiet")
    git(path, "config", "user.name", "Startfind QA")
    git(path, "config", "user.email", "qa@example.invalid")
    (path / ".gitignore").write_text(".env\n", encoding="utf-8")
    (path / "README.md").write_text("test repository\n", encoding="utf-8")
    git(path, "add", ".gitignore", "README.md")
    git(path, "commit", "--quiet", "-m", "fixture")
    return path


def run_checklist(repo: Path) -> subprocess.CompletedProcess[str]:
    assert BASH is not None
    env = os.environ.copy()
    env.pop("STAND_URL", None)
    env.pop("PG_DUMP_CMD", None)
    env["REPO_DIR"] = str(repo)
    return subprocess.run(  # noqa: S603
        [BASH, str(SCRIPT)],
        cwd=repo,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )


def test_stand_checklist_runs_local_checks_without_stand_url(tmp_path):
    repo = make_repo(tmp_path / "repo")
    env_file = repo / ".env"
    env_file.write_text("BOT_TOKEN=placeholder-for-test\n", encoding="utf-8")
    env_file.chmod(0o600)

    result = run_checklist(repo)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "[SKIP] сетевые проверки стенда: STAND_URL не задан" in result.stdout
    assert ".env не отслеживается git" in result.stdout
    assert ".env в .gitignore" in result.stdout
    assert "права на .env: 600" in result.stdout


def test_stand_checklist_detects_tracked_env_file(tmp_path):
    repo = make_repo(tmp_path / "repo")
    env_file = repo / ".env"
    env_file.write_text("BOT_TOKEN=placeholder-for-test\n", encoding="utf-8")
    env_file.chmod(0o600)
    git(repo, "add", "-f", ".env")
    git(repo, "commit", "--quiet", "-m", "bad fixture")

    result = run_checklist(repo)

    assert result.returncode == 1
    assert ".env попал в репозиторий" in result.stdout


def test_stand_checklist_detects_permissive_env_permissions(tmp_path):
    repo = make_repo(tmp_path / "repo")
    env_file = repo / ".env"
    env_file.write_text("BOT_TOKEN=placeholder-for-test\n", encoding="utf-8")
    env_file.chmod(0o644)

    result = run_checklist(repo)

    assert result.returncode == 1
    assert "права на .env слишком широкие" in result.stdout

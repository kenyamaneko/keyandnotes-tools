import os
import subprocess
from pathlib import Path

TOOLS_ROOT = Path(__file__).resolve().parent.parent


def build_isolated_environment():
    """実行するマシンの Git の設定とフックが効かない環境変数を返す。"""
    environment = dict(os.environ)
    environment.pop("GIT_DIR", None)
    environment.pop("GIT_WORK_TREE", None)
    environment.pop("GIT_INDEX_FILE", None)
    environment.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="テスト利用者",
        GIT_AUTHOR_EMAIL="test@example.com",
        GIT_COMMITTER_NAME="テスト利用者",
        GIT_COMMITTER_EMAIL="test@example.com",
        PYTHONPATH=str(TOOLS_ROOT),
    )
    return environment


def run_git(repository, *arguments):
    """一時的なリポジトリで Git のコマンドを実行し、標準出力を返す。"""
    completed = subprocess.run(
        ["git", *arguments],
        cwd=repository,
        env=build_isolated_environment(),
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()

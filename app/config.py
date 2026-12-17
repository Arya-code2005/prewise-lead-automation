"""Project environment loading with process-environment precedence."""

from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ENV_FILE = PROJECT_ROOT / ".env"


def load_project_env(env_file: Path | None = None) -> None:
    """Load the project .env without overriding explicitly configured variables."""
    load_dotenv(dotenv_path=env_file or PROJECT_ENV_FILE, override=False)


# Load once when application configuration is imported, before modules read os.environ.
load_project_env()

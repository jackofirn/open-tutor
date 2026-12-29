"""Settings, read from environment variables (or a `.env` file in the folder you start from)."""
from __future__ import annotations

import json
import os
from pathlib import Path

BUILTIN_COURSES = Path(__file__).parent / "courses"


def load_dotenv(path: Path | None = None) -> None:
    """Read OPEN_TUTOR_* lines from .env. Variables that are already set win."""
    path = path or Path.cwd() / ".env"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        name, eq, value = line.strip().partition("=")
        if eq and name.strip().startswith("OPEN_TUTOR_"):
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


AI = ("PROVIDER", "API_KEY", "BASE_URL", "MODEL")


def ai_from_outside() -> bool:
    """Is the AI set with environment variables or .env? Then those count, and the page can't change it."""
    return any(os.environ.get(f"OPEN_TUTOR_{k}", "").strip() for k in AI)


def saved_ai() -> dict[str, str]:
    """What the AI page saved."""
    try:
        data = json.loads((data_dir() / "ai.json").read_text(encoding="utf-8"))
        return {k: str(data.get(k, "")) for k in AI}
    except (OSError, ValueError, AttributeError):
        return dict.fromkeys(AI, "")


def save_ai(values: dict[str, str]) -> None:
    """Keep the AI settings in a file only your account can read."""
    path = data_dir() / "ai.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_name("ai.json.new")
    fresh.unlink(missing_ok=True)
    with open(os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        json.dump({k: values.get(k, "") for k in AI}, f)
    os.replace(fresh, path)


def get(name: str, default: str = "") -> str:
    if name in AI and not ai_from_outside():
        return saved_ai()[name].strip() or default
    return os.environ.get(f"OPEN_TUTOR_{name}", "").strip() or default


def data_dir() -> Path:
    return Path(get("DATA", str(Path.home() / ".open-tutor"))).expanduser()


def course_dirs() -> list[Path]:
    """Folders that hold courses: the samples that ship with the app, then your own."""
    return [BUILTIN_COURSES, Path(get("COURSES", str(data_dir() / "courses"))).expanduser()]

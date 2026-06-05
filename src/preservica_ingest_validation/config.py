import os

from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


@dataclass(frozen=True)
class PreservicaConfig:
    server: str
    username: str
    password: str
    tenant: str | None
    target_folder_id: str
    security_descriptor: str | None


def find_project_root(start_path: Path | None = None) -> Path:
    start = Path(start_path or Path.cwd()).resolve()

    for path in [start, *start.parents]:
        if (path / ".env").exists() or (path / ".env.example").exists():
            return path

    raise FileNotFoundError("Could not find project root containing .env or .env.example")


def load_preservica_config(project_root: Path | None = None) -> PreservicaConfig:
    root = project_root or find_project_root()
    env_path = root / ".env"

    load_dotenv(env_path)

    required_env_vars = [
        "PRESERVICA_SERVER",
        "PRESERVICA_USERNAME",
        "PRESERVICA_PASSWORD",
        "PRESERVICA_TARGET_FOLDER_ID",
    ]

    missing_env_vars = [
        name
        for name in required_env_vars
        if not os.getenv(name)
    ]

    if missing_env_vars:
        raise RuntimeError(f"Missing required environment variables: {missing_env_vars}")

    return PreservicaConfig(
        server=os.environ["PRESERVICA_SERVER"],
        username=os.environ["PRESERVICA_USERNAME"],
        password=os.environ["PRESERVICA_PASSWORD"],
        tenant=os.getenv("PRESERVICA_TENANT"),
        target_folder_id=os.environ["PRESERVICA_TARGET_FOLDER_ID"],
        security_descriptor=os.getenv("PRESERVICA_SECURITY_DESCRIPTOR"),
    )


def safe_config_summary(config: PreservicaConfig) -> dict:
    return {
        "PRESERVICA_SERVER": config.server,
        "PRESERVICA_USERNAME": config.username,
        "PRESERVICA_TENANT": config.tenant,
        "PRESERVICA_TARGET_FOLDER_ID": config.target_folder_id,
        "PRESERVICA_SECURITY_DESCRIPTOR": config.security_descriptor,
        "PRESERVICA_PASSWORD_SET": bool(config.password),
    }

@dataclass(frozen=True)
class IngestValidationConfig:
    source_subtree: Path
    preservica_folder_path: list[str]
    expected_file_count: int | None
    batch_target_file_count: int
    work_root: Path
    results_dir: Path


def _optional_int(value: str | None) -> int | None:
    if value is None or value.strip() == "":
        return None

    return int(value)


def _required_env(name: str) -> str:
    value = os.getenv(name)

    if value is None or value.strip() == "":
        raise ValueError(f"Missing required environment variable: {name}")

    return value


def _folder_path_from_env(value: str) -> list[str]:
    parts = [part.strip() for part in value.split("|")]

    return [part for part in parts if part]


def load_ingest_validation_config(project_root: Path) -> IngestValidationConfig:
    load_dotenv(project_root / ".env")

    source_subtree = Path(_required_env("SOURCE_SUBTREE")).expanduser().resolve()
    preservica_folder_path = _folder_path_from_env(_required_env("PRESERVICA_FOLDER_PATH"))

    expected_file_count = _optional_int(os.getenv("EXPECTED_FILE_COUNT"))

    batch_target_file_count = int(os.getenv("BATCH_TARGET_FILE_COUNT", "100"))

    work_root = Path(os.getenv("WORK_ROOT", "tmp/preservica-opex-work"))
    results_dir = Path(os.getenv("RESULTS_DIR", "results"))

    if not work_root.is_absolute():
        work_root = project_root / work_root

    if not results_dir.is_absolute():
        results_dir = project_root / results_dir

    return IngestValidationConfig(
        source_subtree=source_subtree,
        preservica_folder_path=preservica_folder_path,
        expected_file_count=expected_file_count,
        batch_target_file_count=batch_target_file_count,
        work_root=work_root,
        results_dir=results_dir,
    )
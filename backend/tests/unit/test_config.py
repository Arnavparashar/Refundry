from pathlib import Path

import pytest
from pydantic import ValidationError

from refundry.core.config import OwnerSettings, Settings


@pytest.fixture(autouse=True)
def env_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / ".env"
    path.write_text(
        "DB_NAME=from_file\nDB_APP_PASSWORD=app-secret\nDB_OWNER_PASSWORD=owner-secret\n"
        "ALLOWED_ORIGINS=http://a.test/, http://b.test\n",
        encoding="utf-8",
    )
    for name in ("DB_NAME", "DB_APP_PASSWORD", "DB_OWNER_PASSWORD", "ALLOWED_ORIGINS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setitem(Settings.model_config, "env_file", path)
    monkeypatch.setitem(OwnerSettings.model_config, "env_file", path)
    return path


def test_environment_wins_over_the_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert Settings().db_name == "from_file"
    monkeypatch.setenv("DB_NAME", "from_environment")
    assert Settings().db_name == "from_environment"
    assert Settings().allowed_origins == {"http://a.test", "http://b.test"}


def test_the_api_settings_do_not_hold_the_owner_password() -> None:
    settings = Settings()
    assert "owner" not in str(settings.model_dump())
    assert settings.database_url.username == "refundry_app"
    assert OwnerSettings().database_url.password == "owner-secret"


def test_secrets_stay_out_of_text(env_file: Path) -> None:
    assert "app-secret" not in repr(Settings()) + str(Settings().database_url)
    env_file.write_text("DB_APP_PASSWORD=\nDB_PORT=app-secret\n", encoding="utf-8")
    with pytest.raises(ValidationError) as error:
        Settings()
    assert "app-secret" not in str(error.value)

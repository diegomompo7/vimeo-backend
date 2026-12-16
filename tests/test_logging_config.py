import logging

import pytest

from vimeo_backend.core import logging_config


def test_configure_logging_sets_format_and_app_level(monkeypatch: pytest.MonkeyPatch) -> None:
    basic_config_calls: list[dict[str, object]] = []
    levels: list[str] = []
    monkeypatch.setattr(logging, "basicConfig", lambda **kwargs: basic_config_calls.append(kwargs))
    monkeypatch.setattr(logging.getLogger(logging_config.APP_LOGGER), "setLevel", levels.append)

    logging_config.configure_logging("DEBUG")

    assert basic_config_calls == [{"format": logging_config.LOG_FORMAT}]
    assert levels == ["DEBUG"]
    assert logging_config.__name__.startswith(logging_config.APP_LOGGER + ".")

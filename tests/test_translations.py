"""Tests that the English and Dutch texts cover the same keys and every entity and action."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from homeassistant.helpers.entity import EntityDescription
from homeassistant.util.yaml import load_yaml_dict

from custom_components.ovenbird.binary_sensor import BINARY_SENSORS, CONNECTIVITY
from custom_components.ovenbird.button import BUTTONS
from custom_components.ovenbird.sensor import (
    CONTROL_MODES,
    DECISION_REASONS,
    NOTIFICATION_STATES,
    SENSORS,
)
from custom_components.ovenbird.services import SERVICES
from custom_components.ovenbird.switch import SWITCHES

INTEGRATION = Path(__file__).parent.parent / "custom_components" / "ovenbird"


def _load(language: str) -> dict[str, Any]:
    """Return one translation file."""
    data: dict[str, Any] = json.loads(
        (INTEGRATION / "translations" / f"{language}.json").read_text()
    )
    return data


def _keys(tree: Any, prefix: str = "") -> set[str]:
    """Return every leaf path of a nested mapping."""
    if not isinstance(tree, dict):
        return {prefix}
    paths: set[str] = set()
    for key, value in tree.items():
        paths |= _keys(value, f"{prefix}.{key}" if prefix else key)
    return paths


def test_dutch_matches_english() -> None:
    """The Dutch file has exactly the keys of the English one."""
    assert _keys(_load("nl")) == _keys(_load("en"))


def test_every_entity_is_named() -> None:
    """Every entity description has a name in the translations."""
    entity = _load("en")["entity"]
    platforms: dict[str, list[EntityDescription]] = {
        "binary_sensor": [CONNECTIVITY, *BINARY_SENSORS],
        "sensor": list(SENSORS),
        "switch": list(SWITCHES),
        "button": list(BUTTONS),
    }
    for platform, descriptions in platforms.items():
        for description in descriptions:
            assert description.translation_key in entity[platform], description.key
            assert entity[platform][description.translation_key]["name"]
        assert set(entity[platform]) == {d.translation_key for d in descriptions}


def test_enum_states_are_translated() -> None:
    """Every option of the enum sensors has a text."""
    sensor = _load("en")["entity"]["sensor"]
    assert set(sensor["control_mode"]["state"]) == set(CONTROL_MODES)
    assert set(sensor["decision_reason"]["state"]) == set(DECISION_REASONS)
    assert set(sensor["notification_status"]["state"]) == set(NOTIFICATION_STATES)


def test_actions_are_described() -> None:
    """Every action and field in services.yaml has a name and description."""
    described = load_yaml_dict(INTEGRATION / "services.yaml")
    texts = _load("en")["services"]
    icons = json.loads((INTEGRATION / "icons.json").read_text())["services"]
    assert set(described) == {name for name, _handler, _schema in SERVICES}
    assert set(texts) == set(described)
    assert set(icons) == set(described)
    for name, spec in described.items():
        assert texts[name]["name"]
        assert texts[name]["description"]
        assert set(texts[name]["fields"]) == set(spec["fields"])

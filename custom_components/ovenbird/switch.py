"""Switches of the ovenbird integration: boost and wood-stove mode with their defaults."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import JsonObject, OvenbirdClient
from .calls import async_call
from .coordinator import OvenbirdConfigEntry
from .entity import OvenbirdEntity
from .models import OvenbirdData, as_object, as_time

PARALLEL_UPDATES = 1


def _feature_enabled(part: str) -> Callable[[OvenbirdData], bool]:
    """Return a reader telling whether a control feature is switched on in ovenbird."""

    def read(data: OvenbirdData) -> bool:
        """Read ``enabled`` of the feature."""
        status = data.control_part(part)
        return status is not None and status.get("enabled") is True

    return read


def _boost_on(data: OvenbirdData) -> bool | None:
    """Whether a boost runs."""
    boost = data.control_part("boost")
    return None if boost is None else boost.get("active") is True


def _boost_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Defaults and details of the boost."""
    boost = data.control_part("boost") or {}
    request = as_object(boost.get("request")) or {}
    return {
        "target_temperature": boost.get("target_c"),
        "until": request.get("until"),
        "paused_by": boost.get("paused"),
        "default_offset": boost.get("default_k"),
        "default_duration_s": boost.get("default_s"),
    }


def _stove_on(data: OvenbirdData) -> bool:
    """Whether wood-stove mode runs or a manual start is waiting for the next tick."""
    stove = data.control_part("stove") or {}
    if stove.get("active") is True:
        return True
    request = as_object(stove.get("request"))
    if request is None or request.get("on") is not True:
        return False
    until = as_time(request.get("until"))
    return until is not None and until > dt_util.utcnow()


def _stove_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Details of wood-stove mode."""
    stove = data.control_part("stove") or {}
    request = as_object(stove.get("request")) or {}
    return {
        "source": stove.get("source"),
        "trigger": stove.get("trigger"),
        "since": stove.get("since"),
        "automatic": stove.get("auto"),
        "blocked": stove.get("blocked"),
        "request_on": request.get("on"),
        "request_until": request.get("until"),
    }


@dataclass(frozen=True, kw_only=True)
class OvenbirdSwitchDescription(SwitchEntityDescription):
    """Describes an ovenbird switch."""

    is_on_fn: Callable[[OvenbirdData], bool | None]
    enabled_fn: Callable[[OvenbirdData], bool]
    attributes_fn: Callable[[OvenbirdData], dict[str, Any]]
    turn_on_fn: Callable[[OvenbirdClient], Awaitable[JsonObject]]
    turn_off_fn: Callable[[OvenbirdClient], Awaitable[JsonObject]]


SWITCHES: tuple[OvenbirdSwitchDescription, ...] = (
    OvenbirdSwitchDescription(
        key="boost",
        translation_key="boost",
        is_on_fn=_boost_on,
        enabled_fn=_feature_enabled("boost"),
        attributes_fn=_boost_attributes,
        turn_on_fn=lambda client: client.start_boost(),
        turn_off_fn=lambda client: client.end_boost(),
    ),
    OvenbirdSwitchDescription(
        key="wood_stove",
        translation_key="wood_stove",
        is_on_fn=_stove_on,
        enabled_fn=_feature_enabled("stove"),
        attributes_fn=_stove_attributes,
        turn_on_fn=lambda client: client.wood_stove(on=True),
        turn_off_fn=lambda client: client.wood_stove(on=False),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OvenbirdConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the switches of one ovenbird."""
    coordinator = entry.runtime_data
    async_add_entities(OvenbirdSwitch(coordinator, description) for description in SWITCHES)


class OvenbirdSwitch(OvenbirdEntity, SwitchEntity):
    """Starts or ends a feature of ovenbird with the service defaults."""

    entity_description: OvenbirdSwitchDescription

    @property
    def available(self) -> bool:
        """Available while ovenbird can be read and the feature is switched on there."""
        data = self.data
        return super().available and data is not None and self.entity_description.enabled_fn(data)

    @property
    def is_on(self) -> bool | None:
        """Whether the feature runs."""
        data = self.data
        return None if data is None else self.entity_description.is_on_fn(data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Details of the feature."""
        data = self.data
        return None if data is None else self.entity_description.attributes_fn(data)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start the feature with the defaults of ovenbird."""
        client = self.coordinator.client
        await async_call(self.coordinator, lambda: self.entity_description.turn_on_fn(client))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """End the feature now."""
        client = self.coordinator.client
        await async_call(self.coordinator, lambda: self.entity_description.turn_off_fn(client))

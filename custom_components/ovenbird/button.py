"""Buttons of the ovenbird integration: pause control and test the notifications."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .calls import async_call
from .const import DOMAIN
from .coordinator import OvenbirdConfigEntry, OvenbirdCoordinator
from .entity import OvenbirdEntity
from .models import OvenbirdData, as_object

PARALLEL_UPDATES = 1


def _can_pause(data: OvenbirdData) -> bool:
    """Whether ovenbird runs a control loop that may be paused (configured ``auto``)."""
    control = data.control
    return control is not None and control.get("configured_mode") == "auto"


def _has_notifier(data: OvenbirdData) -> bool:
    """Whether at least one notification channel is configured."""
    status = data.notifications
    return status is None or status.get("configured") is not False


async def async_pause(coordinator: OvenbirdCoordinator, reason: str | None = None) -> None:
    """Pause control in ovenbird.

    Parameters
    ----------
    coordinator
        Coordinator of the config entry.
    reason
        Optional note for the audit trail.
    """
    client = coordinator.client
    await async_call(coordinator, lambda: client.pause(reason))


async def async_send_test_notification(coordinator: OvenbirdCoordinator) -> None:
    """Send a test notification and fail when a channel did not accept it.

    Parameters
    ----------
    coordinator
        Coordinator of the config entry.

    Raises
    ------
    HomeAssistantError
        When ovenbird refused the test or a channel failed.
    """
    client = coordinator.client
    result = await async_call(coordinator, client.test_notification)
    test = as_object(result.get("test")) or {}
    if test.get("ok") is not True:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="test_failed",
            translation_placeholders={"error": str(test.get("error") or "")},
        )


@dataclass(frozen=True, kw_only=True)
class OvenbirdButtonDescription(ButtonEntityDescription):
    """Describes an ovenbird button."""

    press_fn: Callable[[OvenbirdCoordinator], Awaitable[None]]
    usable_fn: Callable[[OvenbirdData], bool]


BUTTONS: tuple[OvenbirdButtonDescription, ...] = (
    OvenbirdButtonDescription(
        key="pause",
        translation_key="pause",
        press_fn=async_pause,
        usable_fn=_can_pause,
    ),
    OvenbirdButtonDescription(
        key="test_notification",
        translation_key="test_notification",
        entity_category=EntityCategory.DIAGNOSTIC,
        press_fn=async_send_test_notification,
        usable_fn=_has_notifier,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OvenbirdConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons of one ovenbird."""
    coordinator = entry.runtime_data
    async_add_entities(OvenbirdButton(coordinator, description) for description in BUTTONS)


class OvenbirdButton(OvenbirdEntity, ButtonEntity):
    """Runs one operate action of ovenbird."""

    entity_description: OvenbirdButtonDescription

    @property
    def available(self) -> bool:
        """Available while ovenbird can be read and the action makes sense there."""
        data = self.data
        return super().available and data is not None and self.entity_description.usable_fn(data)

    async def async_press(self) -> None:
        """Run the action."""
        await self.entity_description.press_fn(self.coordinator)

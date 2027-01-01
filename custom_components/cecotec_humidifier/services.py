import logging

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

ATTR_DEVICE_ID = "device_id"

ACTIONS = (
    "gentle_mist",
    "max_mist",
    "ambient_light",
    "turn_off_all",
)

ACTION_SCHEMA = vol.Schema({
    vol.Required(ATTR_DEVICE_ID): str,
})


def _get_entities(hass: HomeAssistant, device_id: str) -> dict:
    """Resolve entities belonging to a Cecotec device."""

    device_registry = dr.async_get(hass)
    device = device_registry.async_get(device_id)

    if device is None:
        raise HomeAssistantError("Device not found")

    if not any(
        entry.domain == DOMAIN
        for entry in (
            hass.config_entries.async_get_entry(entry_id)
            for entry_id in device.config_entries
        )
        if entry is not None
    ):
        raise HomeAssistantError("Device does not belong to Cecotec Humidifier")

    registry = er.async_get(hass)

    entities = {}

    for entry in er.async_entries_for_device(registry, device_id):
        if entry.platform != DOMAIN:
            continue

        if entry.disabled_by is not None:
            continue

        if entry.domain in ("fan", "light", "select", "switch"):
            entities[entry.domain] = entry.entity_id

    return entities


async def _call(
    hass: HomeAssistant,
    domain: str,
    service: str,
    entity_id: str,
    **data,
):
    """Execute an existing Home Assistant entity action."""

    state = hass.states.get(entity_id)

    if state is None or state.state in ("unavailable", "unknown"):
        raise HomeAssistantError(
            f"Entity {entity_id} is not available"
        )

    await hass.services.async_call(
        domain,
        service,
        {
            "entity_id": entity_id,
            **data,
        },
        blocking=True,
    )


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register predefined Cecotec actions."""

    async def handle_action(call: ServiceCall):
        device_id = call.data[ATTR_DEVICE_ID]
        action = call.service

        entities = _get_entities(hass, device_id)

        _LOGGER.debug(
            "Executing Cecotec action %s for device %s",
            action,
            device_id,
        )

        async def execute(domain, service, **data):
            entity_id = entities.get(domain)

            if not entity_id:
                raise HomeAssistantError(
                    f"Required {domain} entity not found"
                )

            await _call(
                hass,
                domain,
                service,
                entity_id,
                **data,
            )

        if action == "gentle_mist":
            await execute("light", "turn_off")
            await execute("fan", "turn_on")
            await execute(
                "fan",
                "set_preset_mode",
                preset_mode="low",
            )
            await execute(
                "select",
                "select_option",
                option="2h",
            )
            await execute("switch", "turn_on")

        elif action == "max_mist":
            await execute("fan", "turn_on")
            await execute(
                "fan",
                "set_preset_mode",
                preset_mode="high",
            )
            await execute("switch", "turn_on")
            await execute("light", "turn_off")

        elif action == "ambient_light":
            await execute("fan", "turn_off")
            await execute(
                "light",
                "turn_on",
                rgb_color=[255, 255, 255],
                brightness=128,
            )

        elif action == "turn_off_all":
            await execute("fan", "turn_off")
            await execute("light", "turn_off")

    for action in ACTIONS:
        hass.services.async_register(
            DOMAIN,
            action,
            handle_action,
            schema=ACTION_SCHEMA,
        )
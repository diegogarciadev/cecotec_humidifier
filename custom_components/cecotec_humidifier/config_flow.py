"""Bluetooth discovery configuration flow for Cecotec/Youngdo humidifiers."""
import logging

from homeassistant import config_entries
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak

from .const import (
    DOMAIN,
    BLE_NAME_PATTERN_AROMA,
    BLE_NAME_PATTERN_YOUNGDO_BLE,
    BLE_NAME_PATTERN_YOUNGDO_AROMA,
    YOUNGDO_MANUFACTURER,
    AROMA_MANUFACTURER,
    CECOTEC_MANUFACTURER,
    GENERIC_MANUFACTURER,
)

_LOGGER = logging.getLogger(__name__)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Confirm a humidifier discovered through Home Assistant Bluetooth."""

    VERSION = 1

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak):
        """Handle Bluetooth discovery."""
        name = discovery_info.name or ""
        address = discovery_info.address
        _LOGGER.debug("Bluetooth discovery: name=%s address=%s", name, address)

        patterns = (
            BLE_NAME_PATTERN_AROMA,
            BLE_NAME_PATTERN_YOUNGDO_BLE,
            BLE_NAME_PATTERN_YOUNGDO_AROMA,
        )
        if not any(pattern.lower() in name.lower() for pattern in patterns):
            return self.async_abort(reason="not_supported")

        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()

        if YOUNGDO_MANUFACTURER.lower() in name.lower():
            manufacturer = YOUNGDO_MANUFACTURER
        elif AROMA_MANUFACTURER.lower() == name.lower():
            manufacturer = CECOTEC_MANUFACTURER
        else:
            manufacturer = GENERIC_MANUFACTURER

        self._device_name = f"{name} ({address})"
        self._entry_title = manufacturer
        self._entry_data = {"address": address, "name": name}
        self.context["title_placeholders"] = {"name": self._device_name}
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(self, user_input=None):
        """Ask for confirmation before adding the discovered device."""
        if user_input is not None:
            return self.async_create_entry(
                title=self._entry_title,
                data=self._entry_data,
            )

        self._set_confirm_only()
        return self.async_show_form(
            step_id="discovery_confirm",
            description_placeholders={
                "name": self._device_name,
                "address": self._entry_data["address"],
                "manufacturer": self._entry_title,
            },
        )

    async def async_step_user(self, user_input=None):
        """This integration currently requires Bluetooth discovery."""
        return self.async_abort(reason="bluetooth_only")

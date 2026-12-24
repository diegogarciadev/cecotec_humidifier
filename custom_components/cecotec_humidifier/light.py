import logging
from homeassistant.components.light import (
    LightEntity,
    LightEntityFeature,
    ColorMode,
)
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .coordinator import BLECoordinator
from .const import DOMAIN, DEVICE_LIGHT_EFFECT_LIST, BLE_NAME_PATTERN_YOUNGDO_AROMA

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator: BLECoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    async_add_entities([
        CecotecHumidifierLight(coordinator)
    ])

class CecotecHumidifierLight(CoordinatorEntity, LightEntity):
    """Youngdo/Cecotec humidifier light control"""

    _attr_translation_key = "humidifier_light"
    _attr_has_entity_name = True
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB

    def __init__(self, coordinator: BLECoordinator):
        super().__init__(coordinator)
        self.coordinator = coordinator
        self._attr_unique_id = f"{coordinator.address}_light"

    @property
    def is_on(self) -> bool:
        return self.coordinator._light_on

    @property
    def brightness(self) -> int:
        return self.coordinator._brightness

    @property
    def rgb_color(self) -> tuple[int, int, int]:
        return self.coordinator._rgb_color

    @property
    def effect(self) -> str | None:
        return self.coordinator._effect

    @property
    def effect_list(self) -> list[str]:
        return DEVICE_LIGHT_EFFECT_LIST

    @property
    def available(self) -> bool:
        return self.coordinator.is_available and self.coordinator.is_connected

    @property
    def device_info(self) -> DeviceInfo:
        return self.coordinator.device_info
    
    async def async_turn_on(self, **kwargs):
      _LOGGER.debug("Light arguments: %s", kwargs)

      if not self.coordinator._light_on:
        await self.coordinator.send_command(
          bytes.fromhex("AAF60100000000000000FF73")
        )
        self.coordinator._light_on = True
        self.coordinator.update_state()

      if "effect" in kwargs:
        effect = kwargs["effect"]

        effect_commands = {
          "red": ("AAFC0000000000000000FF73", (255, 0, 0)),
          "pink": ("AAFC0100000000000000FF73", (255, 0, 255)),
          "blue": ("AAFC0200000000000000FF73", (0, 0, 255)),
          "cyan": ("AAFC0300000000000000FF73", (0, 255, 255)),
          "green": ("AAFC0400000000000000FF73", (0, 255, 0)),
          "yellow": ("AAFC0500000000000000FF73", (255, 255, 0)),
          "white": ("AAFC0600000000000000FF73", (255, 255, 255)),
        }

        if effect in effect_commands:
          command_hex, rgb = effect_commands[effect]
          command = bytes.fromhex(command_hex)

          await self.coordinator.send_command(command)

          self.coordinator._effect = effect
          self.coordinator._rgb_color = rgb
          self.coordinator._light_selection = "preset"

        elif effect == "changing":
          if self.coordinator.name == BLE_NAME_PATTERN_YOUNGDO_AROMA:
            command = bytes.fromhex("AAFC0700000000000000FF73")
          else:
            command = bytes.fromhex("AAFA0000000000000000FF73")

          await self.coordinator.send_command(command)

          self.coordinator._effect = effect
          self.coordinator._light_selection = "changing"

        elif effect == "rhythm":
          command = bytes.fromhex("AAF80100000000000000FF73")
          await self.coordinator.send_command(command)
          self.coordinator._effect = effect
          self.coordinator._light_selection = None

        else:
          _LOGGER.warning("Unknown light effect: %s", effect)

        self.coordinator.update_state()

      if "brightness" in kwargs:
        brightness = kwargs["brightness"]
        command = bytes.fromhex(
          f"AAFB{brightness:02X}00000000000000FF73"
        )
        await self.coordinator.send_command(command)
        self.coordinator._brightness = brightness
        self.coordinator.update_state()

      if "rgb_color" in kwargs:
        rgb = kwargs["rgb_color"]
        r, g, b = rgb

        command = bytes([
          0xAA, 0xF7, r, g, b,
          0, 0, 0, 0, 0, 0xFF, 0x73
        ])

        await self.coordinator.send_command(command)

        self.coordinator._rgb_color = rgb
        self.coordinator._effect = None
        self.coordinator._light_selection = "rgb"

        self.coordinator.update_state()

      self.async_write_ha_state()

      # Query actual light state
      await self.coordinator.send_command(
        bytes.fromhex("AAF90000000000000000FF73")
      )

    async def async_turn_off(self, **kwargs):
      command = bytes.fromhex("AAF60000000000000000FF73")
      await self.coordinator.send_command(command)

      self.coordinator._light_on = False
      self.coordinator_effect = None

      self.coordinator.update_state()
      self.async_write_ha_state()

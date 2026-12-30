import asyncio
import logging
import math
from datetime import datetime, timedelta
from bleak_retry_connector import (
    establish_connection,
    BleakClientWithServiceCache,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.components.bluetooth import (
    async_ble_device_from_address,
    BluetoothChange,
    async_register_callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from .const import (
    DOMAIN, 
    DEVICE_MAX_BRIGHT, 
    DEVICE_LIGHT_COLORS, 
    DEVICE_DEFAULT_FAN_MODE,
    YOUNGDO_MANUFACTURER,
    AROMA_MANUFACTURER,
    CECOTEC_MANUFACTURER,
    GENERIC_MANUFACTURER,
    DEVICE_FAN_MODE_LOW,
    DEVICE_FAN_MODE_MEDIUM,
    DEVICE_FAN_MODE_HIGH,
    DEVICE_LIGHT_EFFECT_CHANGING
)

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(seconds=60)

LIGHT_PRESET_RGB = {
  "00": (255, 0, 0),
  "01": (255, 0, 255),
  "02": (0, 0, 255),
  "03": (0, 255, 255),
  "04": (0, 255, 0),
  "05": (255, 255, 0),
  "06": (255, 255, 255),
}

class BLECoordinator(DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant, address, name, uuid_notify, uuid_write):
        super().__init__(
            hass,
            _LOGGER,
            name="Cecotec Humidifier BLE",
            update_interval=None,
        )
        self.hass = hass
        self.address = address
        self.name = name
        self.uuid_notify = uuid_notify
        self.uuid_write = uuid_write
        self.client = None
        self.manufacturer = None
        self.model = None
        self.max_bright = DEVICE_MAX_BRIGHT.get(self.name, 255)
        self.data = {
           "fan_on": False,
           "preset_mode": DEVICE_DEFAULT_FAN_MODE,
           "continuous": True,
           "timer_hours": None,
           "remaining_timer_minutes": 0,
           "light_on": False,
           "rgb_color": (255, 255, 255),
           "brightness": self.max_bright,
           "effect": None,
        }
        self._timer_hours = None
        self._remaining_timer_minutes = 0
        self._fan_on = False
        self._preset_mode = DEVICE_DEFAULT_FAN_MODE
        self._continuous = True
        self._light_on = False
        self._rgb_color = (255, 255, 255)
        self._brightness = self.max_bright
        self._effect = None
        self._light_selection = None
        self._connected = False
        self._available = False
        self._reconnect_task = None
        self._connect_lock = asyncio.Lock()
        self._shutting_down = False
        self._polling_unsub = None
        self._unsub_bluetooth = None
        self._device_info = self._detect_device_info()

        self._unsub_bluetooth = async_register_callback(
            hass,
            self._async_ble_changed,
            {"address": self.address},
            BluetoothChange.ADVERTISEMENT,
        )             

        _LOGGER.debug("BLE connection UUID's: %s - %s", uuid_notify, uuid_write)

    @property
    def device_info(self) -> DeviceInfo:
      return self._device_info
    
    @property
    def is_connected(self):
        return self._connected
    
    @property
    def is_available(self):
        return self._available
    
    def update_state(self):
      self.data = {
        "fan_on": self._fan_on,
        "preset_mode": getattr(self, "_preset_mode", DEVICE_DEFAULT_FAN_MODE),
        "continuous": self._continuous,
        "timer_hours": self._timer_hours,
        "remaining_timer_minutes": self._remaining_timer_minutes,
        "light_on": self._light_on,
        "rgb_color": self._rgb_color,
        "brightness": self._brightness,
        "effect": self._effect,
      }
      self.async_set_updated_data(self.data)
    
    def _detect_device_info(self) -> DeviceInfo:
      if YOUNGDO_MANUFACTURER.upper() in self.name.upper():
        self.manufacturer = YOUNGDO_MANUFACTURER
      elif AROMA_MANUFACTURER.upper() == self.name.upper():
        self.manufacturer = CECOTEC_MANUFACTURER
      else:
        self.manufacturer = GENERIC_MANUFACTURER

      mac_suffix = self.address.replace(":", "")[-4:].upper()

      return DeviceInfo(
        identifiers={(DOMAIN, self.address)},
        connections={("bluetooth", self.address)},
        manufacturer=self.manufacturer,
        model=self.name,
        name=f"{self.manufacturer} {self.name} {mac_suffix}"
      )

    async def connect(self):
      async with self._connect_lock:
          if self._shutting_down:
              _LOGGER.debug("Skipping BLE connection during shutdown")
              return

          if self.client and self.client.is_connected:
              _LOGGER.debug("BLE humidifier already connected")
              self._connected = True
              return

          device = async_ble_device_from_address(
              self.hass, self.address, connectable=True
          )

          if device is None:
              _LOGGER.debug(
                  "No BLE device found with address %s",
                  self.address
              )
              self._connected = False
              return

          def _create_client(*args, **kwargs):
              return BleakClientWithServiceCache(device, **kwargs)

          _LOGGER.debug(
              "BLEDevice address=%s name=%s metadata=%s details=%s",
              device.address,
              getattr(device, "name", None),
              getattr(device, "metadata", None),
              getattr(device, "details", None)
          )

          _LOGGER.info("Connecting via HA Bluetooth...")

          if self.client:
            try:
                if self.client.is_connected:
                    await self.client.disconnect()
            except Exception:
                _LOGGER.exception(
                    "Error cleaning up previous BLE client %s",
                    self.address
                )
            finally:
                self.client = None

          try:
              client = await establish_connection(
                  _create_client,
                  device,
                  name=device.name,
                  timeout=20,
              )

              if self._shutting_down:
                  if client.is_connected:
                      await client.disconnect()
                  return

              if not client.is_connected:
                _LOGGER.warning("BLE humidifier not connected")
                self._connected = False
                self._available = False

                try:
                    await client.disconnect()
                except Exception:
                    _LOGGER.exception(
                        "Error cleaning up disconnected BLE client %s",
                        self.address
                    )

                return

              self.client = client
              self._available = True
              self._connected = True

              await self.client.start_notify(
                  self.uuid_notify,
                  self._notification_handler
              )

              now = datetime.now()
              fecha = now.strftime("%Y-%m-%d %H:%M:%S")
              _LOGGER.debug("Date to send to device: %s", fecha)

              command = bytes.fromhex(
                  f"AAE1{now.year:04X}{now.month:02X}{now.day:02X}"
                  f"{now.hour:02X}{now.minute:02X}{now.second:02X}00FF73"
              )
              await self.send_command(command)

              await self.send_command(
                  bytes.fromhex("AAF50000000000000000FF73")
              )

              await self.send_command(
                  bytes.fromhex("AAF90000000000000000FF73")
              )

              self._start_polling()
              _LOGGER.info("Connected to BLE humidifier %s", self.address)

          except asyncio.CancelledError:
            _LOGGER.debug("BLE connection cancelled: %s", self.address)

            if self.client:
                try:
                    if self.client.is_connected:
                        await self.client.disconnect()
                except Exception:
                    _LOGGER.exception(
                        "Error cleaning up cancelled BLE connection %s",
                        self.address
                    )
                finally:
                    self.client = None

            self._connected = False
            self._available = False
            raise

          except Exception:
              _LOGGER.exception(
                  "Failed to initialize BLE connection to %s",
                  self.address
              )
              self._connected = False

              if self.client:
                  try:
                      if self.client.is_connected:
                          await self.client.disconnect()
                  except Exception:
                      _LOGGER.exception(
                          "Error cleaning up failed BLE connection"
                      )
                  finally:
                      self.client = None

              raise

    def _start_polling(self):
        _LOGGER.debug("Starting polling")
        if self._polling_unsub is None:
            self._polling_unsub = async_track_time_interval(
                self.hass, self._async_check_availability, SCAN_INTERVAL
            )

    def _stop_polling(self):
        _LOGGER.debug("Stopping polling")
        if self._polling_unsub:
            self._polling_unsub()  # esto cancela el track
            self._polling_unsub = None

    def _notification_handler(self, sender, data: bytearray):
      command = data.hex().upper()

      _LOGGER.debug("Notification received: %s", command)

      # Validate minimum packet length
      if len(data) < 9:
        _LOGGER.warning(
          "Ignoring incomplete Bluetooth notification: %s",
          command
        )
        return

      # Validate supported notification types
      if command[:4] not in ("BBF5", "BBF9"):
        _LOGGER.debug(
          "Ignoring unknown Bluetooth notification: %s",
          command
        )
        return

      if command[0:4] == "BBF5":
        _LOGGER.debug("Fog message")
        #ON-OFF
        _LOGGER.debug("ON-OFF: %s", command[4:6])
        if command[4:6] == "01":
            self._fan_on = True
        elif command[4:6] == "00":
            self._fan_on = False
        #TIME
        _LOGGER.debug("TIME: %s", command[6:10])
        self._remaining_timer_minutes = int(command[6:10], 16)
        hours_left = self._remaining_timer_minutes // 60
        _LOGGER.debug("REMAINING MIN: %s", self._remaining_timer_minutes)
        if self._remaining_timer_minutes == 0:
            self._timer_hours = None
        else:
            self._timer_hours = math.ceil(self._remaining_timer_minutes / 60)
        _LOGGER.debug("HOURS LEFT: %s", self._timer_hours)
        #FOG WORK MODE
        _LOGGER.debug("FOG WORK MODE: %s", command[10:12])
        if command[10:12] == "01":
            self._continuous = True
        elif command[10:12] == "02":
            self._continuous = False
        #FOG MODEL
        _LOGGER.debug("FOG MODEL: %s", command[12:14])
        if command[12:14] == "01":
            self._preset_mode = DEVICE_FAN_MODE_LOW
        elif command[12:14] == "02":
            self._preset_mode = DEVICE_FAN_MODE_MEDIUM
        elif command[12:14] == "03":
            self._preset_mode = DEVICE_FAN_MODE_HIGH
      elif command[0:4] == "BBF9":
        #_LOGGER.debug("Light message")
        #ON-OFF
        #_LOGGER.debug("ON-OFF: %s", command[4:6])
        if command[4:6] == "01":
            self._light_on = True
        elif command[4:6] == "00":
            self._light_on = False
        #RGB
        #_LOGGER.debug("RGB: %s", command[6:12])
        self._rgb_color = (int(command[6:8], 16), int(command[8:10], 16), int(command[10:12], 16))
        #LIGHT MODE
        #_LOGGER.debug("LIGHT MODE: %s", int(command[12:14], 16))
        light_mode = int(command[12:14], 16)
        #BRIGHTNESS
        #_LOGGER.debug("BRIGHTNESS: %s", int(command[14:16], 16))
        self._brightness = int(command[14:16], 16)
        #LIGHT SEQUENCE
        #_LOGGER.debug("LIGHT SEQUENCE: %s", int(command[16:18], 16))
        #_LOGGER.debug("LIGHT EFFECT: %s", DEVICE_LIGHT_COLORS[command[16:18]])
        sequence = command[16:18]

        if not self._light_on:
          self._effect = None

        elif light_mode == 1:
          self._rgb_color = (255, 255, 255)
          self._effect = DEVICE_LIGHT_EFFECT_CHANGING

        elif light_mode == 0:
          if self._light_selection == "rgb":
            # Custom RGB selected during this session.
            self._effect = None
          else:
            expected_rgb = LIGHT_PRESET_RGB.get(sequence)

            if expected_rgb is not None and self._rgb_color == expected_rgb:
              self._effect = DEVICE_LIGHT_COLORS.get(sequence)
            else:
              self._effect = None

              _LOGGER.debug(
                "RGB does not match preset: sequence=%s, rgb=%s",
                sequence,
                self._rgb_color
              )

        else:
          self._effect = None
          _LOGGER.debug("Unhandled light mode: %s", light_mode)

      else:
        _LOGGER.debug("Data: %s", command[0:4])
      self.update_state()

    async def send_command(self, command: bytes):
      command_hex = command.hex().upper()

      _LOGGER.debug("BLE TX requested: %s", command_hex)

      if not self.client or not self.client.is_connected:
        _LOGGER.warning(
          "BLE TX skipped (device disconnected): %s",
          command_hex
        )
        raise HomeAssistantError(
          "Cannot send command: Bluetooth device is disconnected"
        )

      try:
        await self.client.write_gatt_char(
          self.uuid_write,
          command,
          response=False
        )
        _LOGGER.debug("BLE TX completed: %s", command_hex)
      except Exception:
        _LOGGER.exception(
          "BLE TX failed: %s",
          command_hex
        )
        raise

    @callback
    def _async_check_availability(self, now):
        device = async_ble_device_from_address(self.hass, self.address)
        if device:
          _LOGGER.debug("Device exist")
          if not self._available:
            _LOGGER.info("Humidifier %s detected again", self.address)
          self._available = True
        else:
          _LOGGER.debug("Device not exist")

          if self.client and self.client.is_connected:
              _LOGGER.debug(
                  "Humidifier %s connected despite missing advertisements",
                  self.address
              )
              self._available = True
          else:
              if self._available:
                  _LOGGER.warning(
                      "Humidifier %s out of BT range",
                      self.address
                  )

              self._available = False
              self._connected = False
              self._stop_polling()

        if self.client is None or not self.client.is_connected:
          self._connected = False

          if self._available:
            _LOGGER.debug(
                "Humidifier %s detected but disconnected, trying to reconnect...",
                self.address
            )
            self._schedule_reconnect()
          else:
            _LOGGER.debug(
                "Humidifier %s not detected, waiting for Bluetooth advertisement",
                self.address
            )
        else:
          _LOGGER.debug(
              "Humidifier %s still connected",
              self.address
          )
          self._connected = True

        _LOGGER.debug("States: available - connected: %s - %s", self._available, self._connected)
        self.async_set_updated_data(self.data)

    @callback
    def _async_ble_changed(self, device, change):
        if self._shutting_down:
            return

        _LOGGER.debug("BLE device: %s", device)
        _LOGGER.debug("BLE change: %s", change)

        if change == BluetoothChange.ADVERTISEMENT:
            _LOGGER.debug("BLE humidifier detected: %s", device.address)

            self._available = True
            self._start_polling()

            if self.client is None or not self.client.is_connected:
                self._connected = False
                self._schedule_reconnect()

        self.async_set_updated_data(self.data)

    def _schedule_reconnect(self):
      if self._shutting_down:
        return

      if self._connected:
        return

      if self._reconnect_task and not self._reconnect_task.done():
        return

      self._reconnect_task = self.hass.async_create_task(
        self._async_reconnect()
      )

    async def _async_reconnect(self):
      if self._connected:
        _LOGGER.debug("Already connected, canceling reconnection...")
        return

      try:
        await self.connect()
      except Exception as err:
        _LOGGER.warning(
          "Can't connect to humidifier %s: %s",
          self.address,
          err
        )
        self._connected = False

      if self._connected:
        _LOGGER.info(
          "Successfully reconnected to humidifier %s",
          self.address
        )
      else:
        _LOGGER.warning(
          "Reconnection unsuccessful for humidifier %s",
          self.address
        )

      self.async_set_updated_data(self.data)

    async def async_shutdown(self):
      self._shutting_down = True

      # Stop availability polling
      self._stop_polling()

      # Unregister Bluetooth callback
      if self._unsub_bluetooth:
          self._unsub_bluetooth()
          self._unsub_bluetooth = None

      # Cancel pending reconnection
      if self._reconnect_task and not self._reconnect_task.done():
          self._reconnect_task.cancel()

          try:
              await self._reconnect_task
          except asyncio.CancelledError:
              pass

      self._reconnect_task = None

      async with self._connect_lock:
          if self.client:
              try:
                  if self.client.is_connected:
                      await self.client.disconnect()
              except Exception:
                  _LOGGER.exception(
                      "Error disconnecting humidifier %s",
                      self.address
                  )
              finally:
                  self.client = None

          self._connected = False
          self._available = False

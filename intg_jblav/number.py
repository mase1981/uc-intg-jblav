"""
JBL AV Receiver number entities for treble and bass EQ (Remote firmware 2.14.0+).

:copyright: (c) 2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

import logging
from typing import Any
from ucapi import StatusCodes, number
from ucapi_framework import NumberEntity
from intg_jblav.config import JBLAVConfig
from intg_jblav.device import JBLAV

_LOG = logging.getLogger(__name__)

EQ_MIN, EQ_MAX = -6, 6


class JBLAVEQNumber(NumberEntity):
    """Treble or bass EQ level in dB."""

    def __init__(self, device_config: JBLAVConfig, device: JBLAV, which: str, label: str):
        self._device = device
        self._which = which
        super().__init__(
            f"number.{device_config.identifier}.{which}",
            f"{device_config.name} {label}",
            [],
            {number.Attributes.STATE: number.States.UNKNOWN, number.Attributes.VALUE: None},
            options={
                number.Options.MIN: EQ_MIN,
                number.Options.MAX: EQ_MAX,
                number.Options.STEP: 1,
                number.Options.DECIMALS: 0,
                number.Options.UNIT: "dB",
                number.Options.DISPLAY_MODE: number.DisplayMode.SLIDER,
            },
            cmd_handler=self._handle_command,
        )
        self.subscribe_to_device(device)

    def _current(self) -> int | None:
        return getattr(self._device, self._which)

    async def sync_state(self) -> None:
        if not self._device.is_connected:
            self.update({number.Attributes.STATE: number.States.UNAVAILABLE})
            return
        self.update(
            {
                number.Attributes.STATE: number.States.ON,
                number.Attributes.VALUE: self._current(),
            }
        )

    async def _handle_command(self, entity: Any, cmd_id: str, params: dict | None = None, *_a: Any) -> StatusCodes:
        params = params or {}
        current = self._current() or 0
        step = params.get("step") or 1
        try:
            match cmd_id:
                case number.Commands.SET_VALUE if "value" in params:
                    target = float(params["value"])
                case number.Commands.INCREMENT:
                    target = current + step
                case number.Commands.DECREMENT:
                    target = current - step
                case _:
                    return StatusCodes.NOT_IMPLEMENTED
            level = max(EQ_MIN, min(EQ_MAX, round(target)))
        except (TypeError, ValueError):
            return StatusCodes.BAD_REQUEST
        if self._which == "treble_eq":
            ok = await self._device.set_treble_eq(level)
        else:
            ok = await self._device.set_bass_eq(level)
        return StatusCodes.OK if ok else StatusCodes.SERVER_ERROR


def create_numbers(device_config: JBLAVConfig, device: JBLAV) -> list[NumberEntity]:
    return [
        JBLAVEQNumber(device_config, device, "treble_eq", "Treble"),
        JBLAVEQNumber(device_config, device, "bass_eq", "Bass"),
    ]

"""IR Remote Manager – JSON database store."""
from __future__ import annotations

import copy
import json
import logging
import os

_LOGGER = logging.getLogger(__name__)

_EMPTY_DB: dict = {"remotes": {}, "zigbee_devices": {}}


class IrStore:
    """Read / write the ir_codes.json file asynchronously."""

    def __init__(self, hass) -> None:
        self.hass = hass
        # Always stored at /config/ir_codes.json
        self.db_file: str = hass.config.path("ir_codes.json")

    # ── public async API ──────────────────────────────────────────────────────

    async def async_load(self) -> dict:
        """Load database from disk (executor thread)."""
        return await self.hass.async_add_executor_job(self._load)

    async def async_save(self, db: dict) -> None:
        """Save database to disk (executor thread, deep-copied to avoid races)."""
        await self.hass.async_add_executor_job(self._save, copy.deepcopy(db))

    # ── private sync helpers ──────────────────────────────────────────────────

    def _load(self) -> dict:
        if not os.path.exists(self.db_file):
            return copy.deepcopy(_EMPTY_DB)
        try:
            with open(self.db_file, "r", encoding="utf-8") as fh:
                db = json.load(fh)
            db.setdefault("remotes", {})
            db.setdefault("zigbee_devices", {})
            # Legacy: zigbee_devices was once a list
            if isinstance(db["zigbee_devices"], list):
                db["zigbee_devices"] = {v: v for v in db["zigbee_devices"]}
            return db
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("Failed to load IR database from %s: %s", self.db_file, err)
            return copy.deepcopy(_EMPTY_DB)

    def _save(self, db: dict) -> None:
        try:
            with open(self.db_file, "w", encoding="utf-8") as fh:
                json.dump(db, fh, indent=2, ensure_ascii=False)
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("Failed to save IR database to %s: %s", self.db_file, err)


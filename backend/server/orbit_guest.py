"""Temporary guest workspaces. The signed cookie is the only client-held key."""
from __future__ import annotations

import asyncio
from contextvars import ContextVar
from dataclasses import dataclass
import logging
import os
import re
import secrets
import shutil
import time
from pathlib import Path

from backend.server.report_store import ReportStore

CURRENT_GUEST: ContextVar[GuestSession | None] = ContextVar('orbit_guest', default=None)
GUEST_ROOT = Path(os.getenv('ORBIT_GUEST_DATA_DIR') or Path(__file__).resolve().parents[2] / 'data/orbit-guests').resolve()
GUEST_TTL = 24 * 60 * 60
SESSION_NAME = re.compile(r'(\d{10})-([0-9a-f]{64})')
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GuestSession:
    id: str
    expires_at: int

    @property
    def directory(self) -> Path:
        return GUEST_ROOT / f'{self.expires_at}-{self.id}'

    @classmethod
    def create(cls):
        return cls(secrets.token_hex(32), int(time.time()) + GUEST_TTL)

    @classmethod
    def from_signed_data(cls, data):
        guest_id = data.get('guest')
        expiry = data.get('expires')
        if not isinstance(guest_id, str) or not isinstance(expiry, int):
            return None
        if not SESSION_NAME.fullmatch(f'{expiry}-{guest_id}') or not time.time() < expiry <= time.time() + GUEST_TTL:
            return None
        return cls(guest_id, expiry)


class GuestWorkspaces:
    def __init__(self):
        self.stores = {}

    def reports(self, guest):
        store = self.stores.get(guest)
        if store is None:
            store = self.stores[guest] = ReportStore(guest.directory / 'reports.json')
        return store

    async def cleanup(self):
        while True:
            now = time.time()
            for guest in tuple(self.stores):
                if guest.expires_at + 1800 < now:
                    self.stores.pop(guest, None)
            await asyncio.to_thread(self._remove_expired, now)
            await asyncio.sleep(300)

    @staticmethod
    def _remove_expired(now):
        # Grace period lets in-flight requests unwind after their cookie expires.
        try:
            for path in GUEST_ROOT.iterdir():
                match = SESSION_NAME.fullmatch(path.name)
                if match and int(match[1]) + 1800 < now and path.is_dir() and not path.is_symlink():
                    shutil.rmtree(path)
        except FileNotFoundError:
            pass
        except OSError as exc:
            logger.warning('Temporary workspace cleanup interrupted (%s)', type(exc).__name__)

from __future__ import annotations

from collections.abc import Callable

from app.adapters.base import FirewallAdapter
from app.adapters.mock import MockAdapter
from app.adapters.panorama import PanoramaAdapter
from app.core.crypto import decrypt
from app.models.firewall import DeviceVendor, FirewallDevice

_REGISTRY: dict[str, Callable[[FirewallDevice], FirewallAdapter]] = {}


def register_adapter(vendor: str, factory: Callable[[FirewallDevice], FirewallAdapter]) -> None:
    _REGISTRY[vendor] = factory


def _mock_factory(device: FirewallDevice) -> FirewallAdapter:
    return MockAdapter(name=device.name)


def _panorama_factory(device: FirewallDevice) -> FirewallAdapter:
    if not device.encrypted_credentials:
        raise RuntimeError(f"device {device.name} has no credentials configured")
    creds = decrypt(device.encrypted_credentials, aad=device.id)
    # creds is JSON: {"api_key": "..."} or {"username":..,"password":..}
    import json as _json

    payload = _json.loads(creds)
    api_key = payload.get("api_key")
    if not api_key:
        raise RuntimeError(f"device {device.name} missing api_key")
    return PanoramaAdapter(hostname=device.hostname, api_key=api_key)


register_adapter(DeviceVendor.MOCK.value, _mock_factory)
register_adapter(DeviceVendor.PALO_ALTO.value, _panorama_factory)


def get_adapter(device: FirewallDevice) -> FirewallAdapter:
    factory = _REGISTRY.get(device.vendor)
    if factory is None:
        raise RuntimeError(f"no adapter for vendor {device.vendor!r}")
    return factory(device)

"""Compatibility import for integrations using the former module name."""
import sys

from backend.server import orbit

sys.modules[__name__] = orbit

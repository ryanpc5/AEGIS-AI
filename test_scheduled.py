import os
import copy

from unittest.mock import patch
from scheduled_runner import (
    load_configuration,
    authorized
)

settings = load_configuration()

print("Testing scheduled intelligence controls")

with patch.dict(os.environ, {}, clear=True):
    assert not authorized(settings)

print("1. Default disabled state: PASSED")

enabled = copy.deepcopy(settings)
enabled["scheduled_operations_enabled"] = True

with patch.dict(os.environ, {}, clear=True):
    assert not authorized(enabled)

print("2. Missing operator permission blocked: PASSED")

with patch.dict(
    os.environ,
    {"AEGIS_SCHEDULED_ENABLED": "true"}
):
    assert authorized(enabled)

print("3. Explicit authorization: PASSED")

unsafe = copy.deepcopy(enabled)
unsafe["automatic_internet_research"] = True

with patch.dict(
    os.environ,
    {"AEGIS_SCHEDULED_ENABLED": "true"}
):
    assert not authorized(unsafe)

print("4. Automatic research blocked: PASSED")

unsafe = copy.deepcopy(enabled)
unsafe["automatic_code_modification"] = True

with patch.dict(
    os.environ,
    {"AEGIS_SCHEDULED_ENABLED": "true"}
):
    assert not authorized(unsafe)

print("5. Automatic code modification blocked: PASSED")

unsafe = copy.deepcopy(enabled)
unsafe["human_oversight_required"] = False

with patch.dict(
    os.environ,
    {"AEGIS_SCHEDULED_ENABLED": "true"}
):
    assert not authorized(unsafe)

print("6. Human oversight required: PASSED")

print("ALL SCHEDULED INTELLIGENCE TESTS PASSED")

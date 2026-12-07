import re
import sys
from pathlib import Path

import pytest

from tests.runtime_cache import seed

seed()

CONTRACT = "contracts/recall_scope.py"
ROOT = Path(__file__).resolve().parents[1]

SUBJECT = "kettle-4b"
BRAND = "Northwind Kettle"
MODEL = "XR-100"
SKU = "NK-4421"
LOT = "4B"
MARKET = "US"
AS_OF = "2026-03-01"
URL = "https://bulletins.example.com/kettle-4b"

# Constructed bulletin. Not a real recall and not a real brand.
IN_SCOPE = (
    "Consumer warning. Northwind Kettle model XR-100 SKU NK-4421 lot 4B "
    "is recalled in the US as of 2026-03-01."
)
NORMALIZED = (
    "Product recall. Northwind Kettle model xr 100 sku nk4421 batch 4-B "
    "is withdrawn in the United States as of 2026-03-01."
)


def warp(vm, ts: str) -> None:
    vm.warp(ts)
    gl = sys.modules.get("genlayer.gl")
    if gl is not None and getattr(gl, "message_raw", None) is not None:
        gl.message_raw["datetime"] = ts


def load_module():
    for module in sys.modules.values():
        if getattr(module, "RecallScope", None) is not None and hasattr(module, "decide"):
            return module
    raise RuntimeError("contract module not found")


def page(body: str, status: int = 200) -> dict:
    return {"status": status, "body": body}


def account_hex(account) -> str:
    if hasattr(account, "as_hex"):
        value = account.as_hex
    elif isinstance(account, (bytes, bytearray)):
        value = "0x" + account.hex()
    else:
        value = str(account)
    return value.lower()


def pin_args(subject=SUBJECT, brand=BRAND, model=MODEL, sku=SKU, lot=LOT, market=MARKET, as_of=AS_OF):
    return (subject, brand, model, sku, lot, market, as_of)


@pytest.fixture
def vm(direct_vm):
    direct_vm.check_pickling = True
    warp(direct_vm, "2026-12-07T00:00:00Z")
    return direct_vm


@pytest.fixture
def mod(vm, direct_deploy, direct_alice):
    vm.sender = direct_alice
    direct_deploy(CONTRACT)
    return load_module()


@pytest.fixture
def rs(vm, direct_deploy, direct_alice):
    vm.sender = direct_alice
    contract = direct_deploy(CONTRACT)
    contract.pin_subject(*pin_args())
    return contract


def mock_bulletin(vm, url, body, status=200):
    vm.mock_llm(r".*RECALL_SCOPE_LOCATE.*", "{}")
    vm.mock_web(re.escape(url), page(body, status))

import ast
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = BACKEND_ROOT / "bisheng" / "agent_model" / "domain" / "services" / "registry.py"
ROUTER_PATH = BACKEND_ROOT / "bisheng" / "agent_model" / "api" / "router.py"

EXPECTED_ASYNC_METHODS = {
    "aregister",
    "aget",
    "aupdate",
    "aunregister",
    "asearch",
    "asearch_by_type",
    "alist_all",
    "acount",
}

EXPECTED_ROUTER_CALLS = {
    "aregister",
    "aget",
    "aupdate",
    "aunregister",
    "asearch",
    "alist_all",
}


def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def test_registry_exposes_async_persistence_methods():
    module = _parse(REGISTRY_PATH)
    class_defs = [node for node in module.body if isinstance(node, ast.ClassDef) and node.name == "CapabilityRegistry"]
    assert len(class_defs) == 1

    async_methods = {
        node.name
        for node in class_defs[0].body
        if isinstance(node, ast.AsyncFunctionDef)
    }

    assert EXPECTED_ASYNC_METHODS <= async_methods


def test_capability_router_uses_async_registry_methods():
    module = _parse(ROUTER_PATH)
    awaited_registry_calls = set()

    for node in ast.walk(module):
        if not isinstance(node, ast.Await):
            continue
        call = node.value
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
            continue
        if isinstance(call.func.value, ast.Name) and call.func.value.id == "registry":
            awaited_registry_calls.add(call.func.attr)

    assert EXPECTED_ROUTER_CALLS <= awaited_registry_calls

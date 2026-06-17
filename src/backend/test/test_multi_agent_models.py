import ast
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = BACKEND_ROOT / "bisheng" / "database" / "models" / "multi_agent.py"
MODEL_INIT_PATH = BACKEND_ROOT / "bisheng" / "database" / "models" / "__init__.py"
MIGRATION_PATH = (
    BACKEND_ROOT
    / "bisheng"
    / "core"
    / "database"
    / "alembic"
    / "versions"
    / "v2_3_0_beta2_b7a9d2c4e6f1.py"
)
SIMULATION_MIGRATION_PATH = (
    BACKEND_ROOT
    / "bisheng"
    / "core"
    / "database"
    / "alembic"
    / "versions"
    / "v2_3_0_beta3_c4d5e6f7a8b9.py"
)
SIMULATION_SERVICE_PATH = BACKEND_ROOT / "bisheng" / "arbitration" / "domain" / "services" / "simulation_session.py"
ARBITRATION_ROUTER_PATH = BACKEND_ROOT / "bisheng" / "arbitration" / "api" / "router.py"

BASE_TABLES = {
    "AgentType": "agent_type",
    "CapabilityDimension": "capability_dimension",
    "CapabilityVector": "capability_vector",
    "DeviceProfileTemplate": "device_profile_template",
    "SemanticMessageLog": "semantic_message_log",
    "PetriNetSnapshot": "petri_net_snapshot",
    "ConflictEvent": "conflict_event",
    "SelfHealingEvent": "self_healing_event",
    "MetricsRecord": "metrics_record",
}
SIMULATION_TABLES = {
    "MultiAgentSimulationSession": "multi_agent_simulation_session",
    "MultiAgentSimulationEvent": "multi_agent_simulation_event",
}
EXPECTED_TABLES = BASE_TABLES | SIMULATION_TABLES


def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _literal_string(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def test_multi_agent_models_define_expected_tables():
    module = _parse(MODEL_PATH)
    table_names = {}

    for node in module.body:
        if not isinstance(node, ast.ClassDef) or node.name not in EXPECTED_TABLES:
            continue

        for stmt in node.body:
            if (
                isinstance(stmt, ast.Assign)
                and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)
                and stmt.targets[0].id == "__tablename__"
            ):
                table_names[node.name] = _literal_string(stmt.value)

    assert table_names == EXPECTED_TABLES


def test_multi_agent_models_are_exported_for_metadata_registration():
    module = _parse(MODEL_INIT_PATH)
    imported_names = {
        alias.name
        for node in module.body
        if isinstance(node, ast.ImportFrom) and node.module == "bisheng.database.models.multi_agent"
        for alias in node.names
    }

    assert imported_names == set(EXPECTED_TABLES)


def test_multi_agent_migration_creates_and_drops_expected_tables():
    module = _parse(MIGRATION_PATH)
    created_tables = set()
    dropped_tables = set()

    for node in ast.walk(module):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Attribute):
            continue

        table_name = _literal_string(node.args[0]) if node.args else None
        if node.func.attr == "create_table" and table_name:
            created_tables.add(table_name)
        if node.func.attr == "drop_table" and table_name:
            dropped_tables.add(table_name)

    expected = set(BASE_TABLES.values())
    assert created_tables == expected
    assert dropped_tables == expected


def test_multi_agent_simulation_migration_creates_session_and_event_tables():
    module = _parse(SIMULATION_MIGRATION_PATH)
    created_tables = set()
    dropped_tables = set()

    for node in ast.walk(module):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Attribute):
            continue

        table_name = _literal_string(node.args[0]) if node.args else None
        if node.func.attr == "create_table" and table_name:
            created_tables.add(table_name)
        if node.func.attr == "drop_table" and table_name:
            dropped_tables.add(table_name)

    expected = set(SIMULATION_TABLES.values())
    assert created_tables == expected
    assert dropped_tables == expected


def test_simulation_service_persists_closed_loop_events_and_observability():
    module = _parse(SIMULATION_SERVICE_PATH)
    source = SIMULATION_SERVICE_PATH.read_text(encoding="utf-8")
    async_methods = {
        node.name
        for node in ast.walk(module)
        if isinstance(node, ast.AsyncFunctionDef)
    }

    assert {
        "create_session",
        "get_session",
        "reset_session",
        "recalculate_matching",
        "mesh_action",
        "simulate_arbitration",
    } <= async_methods
    assert "MultiAgentSimulationEvent" in source
    assert "PetriNetSnapshot" in source
    assert "MetricsRecord" in source
    assert "SemanticMessageLog" in source
    assert "SelfHealingEvent" in source
    assert {"discover", "semantic_broadcast", "offline_drill", "recover_sync"} <= {
        node.value
        for node in ast.walk(module)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


def test_arbitration_router_exposes_session_api_endpoints():
    module = _parse(ARBITRATION_ROUTER_PATH)
    routes = set()
    awaited_service_calls = set()

    for node in ast.walk(module):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in {"get", "post"} and node.args:
                route = _literal_string(node.args[0])
                if route:
                    routes.add(route)
        if not isinstance(node, ast.Await):
            continue
        call = node.value
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
            continue
        if isinstance(call.func.value, ast.Name) and call.func.value.id == "simulation_sessions":
            awaited_service_calls.add(call.func.attr)

    assert {
        "/acceptance/session",
        "/acceptance/session/{session_id}",
        "/acceptance/session/{session_id}/reset",
        "/acceptance/session/{session_id}/matching/recalculate",
        "/acceptance/session/{session_id}/mesh/action",
        "/acceptance/session/{session_id}/arbitration/simulate",
    } <= routes
    assert {
        "create_session",
        "get_session",
        "reset_session",
        "recalculate_matching",
        "mesh_action",
        "simulate_arbitration",
    } <= awaited_service_calls

"""Add multi-agent orchestration tables.

Revision ID: b7a9d2c4e6f1
Revises: 9ba42685e830
Create Date: 2026-05-18 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7a9d2c4e6f1"
down_revision: Union[str, Sequence[str], None] = "9ba42685e830"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _create_timestamp_columns() -> list[sa.Column]:
    return [
        sa.Column("create_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column(
            "update_time",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=True,
        ),
    ]


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "agent_type",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("brands", sa.JSON(), nullable=True),
        sa.Column("examples", sa.JSON(), nullable=True),
        sa.Column("extra_schema", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *_create_timestamp_columns(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("category"),
    )
    op.create_index("ix_agent_type_category", "agent_type", ["category"])
    op.create_index("ix_agent_type_is_active", "agent_type", ["is_active"])
    op.create_index("ix_agent_type_create_time", "agent_type", ["create_time"])

    op.create_table(
        "capability_dimension",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("dimension_key", sa.String(length=128), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("value_type", sa.String(length=32), nullable=False),
        sa.Column("min_value", sa.Float(), nullable=True),
        sa.Column("max_value", sa.Float(), nullable=True),
        sa.Column("unit", sa.String(length=32), nullable=True),
        sa.Column("enum_options", sa.JSON(), nullable=True),
        sa.Column("list_options", sa.JSON(), nullable=True),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_dynamic", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *_create_timestamp_columns(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dimension_key"),
    )
    op.create_index("ix_capability_dimension_category", "capability_dimension", ["category"])
    op.create_index("ix_capability_dimension_dimension_key", "capability_dimension", ["dimension_key"])
    op.create_index("ix_capability_dimension_value_type", "capability_dimension", ["value_type"])
    op.create_index("ix_capability_dimension_is_dynamic", "capability_dimension", ["is_dynamic"])
    op.create_index("ix_capability_dimension_is_active", "capability_dimension", ["is_active"])
    op.create_index("ix_capability_dimension_create_time", "capability_dimension", ["create_time"])

    op.create_table(
        "capability_vector",
        sa.Column("agent_id", sa.String(length=128), nullable=False),
        sa.Column("agent_name", sa.String(length=128), nullable=False),
        sa.Column("agent_type", sa.String(length=64), nullable=False),
        sa.Column("brand", sa.String(length=64), nullable=True),
        sa.Column("model", sa.String(length=128), nullable=True),
        sa.Column("protocol", sa.String(length=32), nullable=True),
        sa.Column("capability", sa.JSON(), nullable=False),
        sa.Column("normalized", sa.JSON(), nullable=True),
        sa.Column("numeric_vector", sa.JSON(), nullable=True),
        sa.Column("template_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("registered_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("agent_id"),
    )
    op.create_index("ix_capability_vector_agent_name", "capability_vector", ["agent_name"])
    op.create_index("ix_capability_vector_agent_type", "capability_vector", ["agent_type"])
    op.create_index("ix_capability_vector_brand", "capability_vector", ["brand"])
    op.create_index("ix_capability_vector_model", "capability_vector", ["model"])
    op.create_index("ix_capability_vector_protocol", "capability_vector", ["protocol"])
    op.create_index("ix_capability_vector_template_id", "capability_vector", ["template_id"])
    op.create_index("ix_capability_vector_status", "capability_vector", ["status"])
    op.create_index("ix_capability_vector_registered_at", "capability_vector", ["registered_at"])

    op.create_table(
        "device_profile_template",
        sa.Column("template_id", sa.String(length=64), nullable=False),
        sa.Column("template_name", sa.String(length=128), nullable=False),
        sa.Column("agent_type", sa.String(length=64), nullable=False),
        sa.Column("brand", sa.String(length=64), nullable=False),
        sa.Column("model", sa.String(length=128), nullable=False),
        sa.Column("protocol", sa.String(length=32), nullable=False),
        sa.Column("capability_template", sa.JSON(), nullable=False),
        sa.Column("raw_mapping", sa.JSON(), nullable=True),
        sa.Column("default_config", sa.JSON(), nullable=True),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *_create_timestamp_columns(),
        sa.PrimaryKeyConstraint("template_id"),
    )
    op.create_index("ix_device_profile_template_template_name", "device_profile_template", ["template_name"])
    op.create_index("ix_device_profile_template_agent_type", "device_profile_template", ["agent_type"])
    op.create_index("ix_device_profile_template_brand", "device_profile_template", ["brand"])
    op.create_index("ix_device_profile_template_model", "device_profile_template", ["model"])
    op.create_index("ix_device_profile_template_protocol", "device_profile_template", ["protocol"])
    op.create_index("ix_device_profile_template_is_active", "device_profile_template", ["is_active"])
    op.create_index("ix_device_profile_template_create_time", "device_profile_template", ["create_time"])

    op.create_table(
        "semantic_message_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("msg_id", sa.String(length=64), nullable=False),
        sa.Column("source_agent", sa.String(length=128), nullable=False),
        sa.Column("target_agent", sa.String(length=128), nullable=True),
        sa.Column("intent", sa.String(length=128), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=True),
        sa.Column("priority", sa.String(length=16), nullable=False),
        sa.Column("message", sa.JSON(), nullable=False),
        sa.Column("context", sa.JSON(), nullable=True),
        sa.Column("payload_size", sa.Integer(), nullable=True),
        sa.Column("compression_ratio", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("msg_id"),
    )
    op.create_index("ix_semantic_message_log_msg_id", "semantic_message_log", ["msg_id"])
    op.create_index("ix_semantic_message_log_source_agent", "semantic_message_log", ["source_agent"])
    op.create_index("ix_semantic_message_log_target_agent", "semantic_message_log", ["target_agent"])
    op.create_index("ix_semantic_message_log_intent", "semantic_message_log", ["intent"])
    op.create_index("ix_semantic_message_log_action", "semantic_message_log", ["action"])
    op.create_index("ix_semantic_message_log_priority", "semantic_message_log", ["priority"])
    op.create_index("ix_semantic_message_log_status", "semantic_message_log", ["status"])
    op.create_index("ix_semantic_message_log_created_at", "semantic_message_log", ["created_at"])
    op.create_index("ix_semantic_message_log_expires_at", "semantic_message_log", ["expires_at"])

    op.create_table(
        "petri_net_snapshot",
        sa.Column("snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("scenario_id", sa.String(length=128), nullable=True),
        sa.Column("places", sa.JSON(), nullable=False),
        sa.Column("transitions", sa.JSON(), nullable=False),
        sa.Column("arcs", sa.JSON(), nullable=False),
        sa.Column("marking", sa.JSON(), nullable=False),
        sa.Column("cytoscape", sa.JSON(), nullable=True),
        sa.Column("node_count", sa.Integer(), nullable=False),
        sa.Column("conflict_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("create_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("snapshot_id"),
    )
    op.create_index("ix_petri_net_snapshot_name", "petri_net_snapshot", ["name"])
    op.create_index("ix_petri_net_snapshot_scenario_id", "petri_net_snapshot", ["scenario_id"])
    op.create_index("ix_petri_net_snapshot_status", "petri_net_snapshot", ["status"])
    op.create_index("ix_petri_net_snapshot_create_time", "petri_net_snapshot", ["create_time"])

    op.create_table(
        "conflict_event",
        sa.Column("conflict_id", sa.String(length=64), nullable=False),
        sa.Column("conflict_type", sa.String(length=64), nullable=False),
        sa.Column("task_ids", sa.JSON(), nullable=False),
        sa.Column("agents_involved", sa.JSON(), nullable=True),
        sa.Column("resource_keys", sa.JSON(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("resolved", sa.Boolean(), nullable=False),
        sa.Column("resolution_strategy", sa.String(length=64), nullable=True),
        sa.Column("resolution_detail", sa.JSON(), nullable=True),
        sa.Column("detected_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("conflict_id"),
    )
    op.create_index("ix_conflict_event_conflict_type", "conflict_event", ["conflict_type"])
    op.create_index("ix_conflict_event_severity", "conflict_event", ["severity"])
    op.create_index("ix_conflict_event_resolved", "conflict_event", ["resolved"])
    op.create_index("ix_conflict_event_resolution_strategy", "conflict_event", ["resolution_strategy"])
    op.create_index("ix_conflict_event_detected_at", "conflict_event", ["detected_at"])
    op.create_index("ix_conflict_event_resolved_at", "conflict_event", ["resolved_at"])

    op.create_table(
        "self_healing_event",
        sa.Column("event_id", sa.String(length=64), nullable=False),
        sa.Column("fault_type", sa.String(length=64), nullable=False),
        sa.Column("agent_id", sa.String(length=128), nullable=False),
        sa.Column("task_id", sa.String(length=128), nullable=True),
        sa.Column("affected_tasks", sa.JSON(), nullable=True),
        sa.Column("phase", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=True),
        sa.Column("checkpoint", sa.JSON(), nullable=True),
        sa.Column("result", sa.Text(), nullable=True),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("fault_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("event_id"),
    )
    op.create_index("ix_self_healing_event_fault_type", "self_healing_event", ["fault_type"])
    op.create_index("ix_self_healing_event_agent_id", "self_healing_event", ["agent_id"])
    op.create_index("ix_self_healing_event_task_id", "self_healing_event", ["task_id"])
    op.create_index("ix_self_healing_event_phase", "self_healing_event", ["phase"])
    op.create_index("ix_self_healing_event_action", "self_healing_event", ["action"])
    op.create_index("ix_self_healing_event_success", "self_healing_event", ["success"])
    op.create_index("ix_self_healing_event_fault_time", "self_healing_event", ["fault_time"])
    op.create_index("ix_self_healing_event_resolved_at", "self_healing_event", ["resolved_at"])

    op.create_table(
        "metrics_record",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("metric_name", sa.String(length=128), nullable=False),
        sa.Column("metric_category", sa.String(length=64), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=True),
        sa.Column("labels", sa.JSON(), nullable=True),
        sa.Column("dimensions", sa.JSON(), nullable=True),
        sa.Column("experiment_group", sa.String(length=64), nullable=True),
        sa.Column("scenario_id", sa.String(length=128), nullable=True),
        sa.Column("recorded_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_metrics_record_metric_name", "metrics_record", ["metric_name"])
    op.create_index("ix_metrics_record_metric_category", "metrics_record", ["metric_category"])
    op.create_index("ix_metrics_record_experiment_group", "metrics_record", ["experiment_group"])
    op.create_index("ix_metrics_record_scenario_id", "metrics_record", ["scenario_id"])
    op.create_index("ix_metrics_record_recorded_at", "metrics_record", ["recorded_at"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_metrics_record_recorded_at", table_name="metrics_record")
    op.drop_index("ix_metrics_record_scenario_id", table_name="metrics_record")
    op.drop_index("ix_metrics_record_experiment_group", table_name="metrics_record")
    op.drop_index("ix_metrics_record_metric_category", table_name="metrics_record")
    op.drop_index("ix_metrics_record_metric_name", table_name="metrics_record")
    op.drop_table("metrics_record")

    op.drop_index("ix_self_healing_event_resolved_at", table_name="self_healing_event")
    op.drop_index("ix_self_healing_event_fault_time", table_name="self_healing_event")
    op.drop_index("ix_self_healing_event_success", table_name="self_healing_event")
    op.drop_index("ix_self_healing_event_action", table_name="self_healing_event")
    op.drop_index("ix_self_healing_event_phase", table_name="self_healing_event")
    op.drop_index("ix_self_healing_event_task_id", table_name="self_healing_event")
    op.drop_index("ix_self_healing_event_agent_id", table_name="self_healing_event")
    op.drop_index("ix_self_healing_event_fault_type", table_name="self_healing_event")
    op.drop_table("self_healing_event")

    op.drop_index("ix_conflict_event_resolved_at", table_name="conflict_event")
    op.drop_index("ix_conflict_event_detected_at", table_name="conflict_event")
    op.drop_index("ix_conflict_event_resolution_strategy", table_name="conflict_event")
    op.drop_index("ix_conflict_event_resolved", table_name="conflict_event")
    op.drop_index("ix_conflict_event_severity", table_name="conflict_event")
    op.drop_index("ix_conflict_event_conflict_type", table_name="conflict_event")
    op.drop_table("conflict_event")

    op.drop_index("ix_petri_net_snapshot_create_time", table_name="petri_net_snapshot")
    op.drop_index("ix_petri_net_snapshot_status", table_name="petri_net_snapshot")
    op.drop_index("ix_petri_net_snapshot_scenario_id", table_name="petri_net_snapshot")
    op.drop_index("ix_petri_net_snapshot_name", table_name="petri_net_snapshot")
    op.drop_table("petri_net_snapshot")

    op.drop_index("ix_semantic_message_log_expires_at", table_name="semantic_message_log")
    op.drop_index("ix_semantic_message_log_created_at", table_name="semantic_message_log")
    op.drop_index("ix_semantic_message_log_status", table_name="semantic_message_log")
    op.drop_index("ix_semantic_message_log_priority", table_name="semantic_message_log")
    op.drop_index("ix_semantic_message_log_action", table_name="semantic_message_log")
    op.drop_index("ix_semantic_message_log_intent", table_name="semantic_message_log")
    op.drop_index("ix_semantic_message_log_target_agent", table_name="semantic_message_log")
    op.drop_index("ix_semantic_message_log_source_agent", table_name="semantic_message_log")
    op.drop_index("ix_semantic_message_log_msg_id", table_name="semantic_message_log")
    op.drop_table("semantic_message_log")

    op.drop_index("ix_device_profile_template_create_time", table_name="device_profile_template")
    op.drop_index("ix_device_profile_template_is_active", table_name="device_profile_template")
    op.drop_index("ix_device_profile_template_protocol", table_name="device_profile_template")
    op.drop_index("ix_device_profile_template_model", table_name="device_profile_template")
    op.drop_index("ix_device_profile_template_brand", table_name="device_profile_template")
    op.drop_index("ix_device_profile_template_agent_type", table_name="device_profile_template")
    op.drop_index("ix_device_profile_template_template_name", table_name="device_profile_template")
    op.drop_table("device_profile_template")

    op.drop_index("ix_capability_vector_registered_at", table_name="capability_vector")
    op.drop_index("ix_capability_vector_status", table_name="capability_vector")
    op.drop_index("ix_capability_vector_template_id", table_name="capability_vector")
    op.drop_index("ix_capability_vector_protocol", table_name="capability_vector")
    op.drop_index("ix_capability_vector_model", table_name="capability_vector")
    op.drop_index("ix_capability_vector_brand", table_name="capability_vector")
    op.drop_index("ix_capability_vector_agent_type", table_name="capability_vector")
    op.drop_index("ix_capability_vector_agent_name", table_name="capability_vector")
    op.drop_table("capability_vector")

    op.drop_index("ix_capability_dimension_create_time", table_name="capability_dimension")
    op.drop_index("ix_capability_dimension_is_active", table_name="capability_dimension")
    op.drop_index("ix_capability_dimension_is_dynamic", table_name="capability_dimension")
    op.drop_index("ix_capability_dimension_value_type", table_name="capability_dimension")
    op.drop_index("ix_capability_dimension_dimension_key", table_name="capability_dimension")
    op.drop_index("ix_capability_dimension_category", table_name="capability_dimension")
    op.drop_table("capability_dimension")

    op.drop_index("ix_agent_type_create_time", table_name="agent_type")
    op.drop_index("ix_agent_type_is_active", table_name="agent_type")
    op.drop_index("ix_agent_type_category", table_name="agent_type")
    op.drop_table("agent_type")

"""Add schedule resource and dispatch tables.

Revision ID: d5e6f7a8b9c0
Revises: c4d5e6f7a8b9
Create Date: 2026-05-19 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d5e6f7a8b9c0"
down_revision: Union[str, Sequence[str], None] = "c4d5e6f7a8b9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("create_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column(
            "update_time",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "managed_resource",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=True),
        sa.Column("node_type", sa.String(length=32), nullable=True),
        sa.Column("device_type", sa.String(length=64), nullable=True),
        sa.Column("ip", sa.String(length=64), nullable=True),
        sa.Column("region", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=True),
        sa.Column("capabilities", sa.JSON(), nullable=True),
        sa.Column("cpu_usage", sa.Float(), nullable=True),
        sa.Column("gpu_usage", sa.Float(), nullable=True),
        sa.Column("memory_usage", sa.Float(), nullable=True),
        sa.Column("privacy_level", sa.Integer(), nullable=True),
        sa.Column("network_latency_ms", sa.Integer(), nullable=True),
        sa.Column("cache_keys", sa.JSON(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("last_seen", sa.DateTime(), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ["name", "node_type", "device_type", "ip", "region", "status", "privacy_level", "last_seen"]:
        op.create_index(f"ix_managed_resource_{col}", "managed_resource", [col])

    op.create_table(
        "dispatch_task",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("task_type", sa.String(length=64), nullable=True),
        sa.Column("urgency", sa.Integer(), nullable=True),
        sa.Column("privacy_level", sa.Integer(), nullable=True),
        sa.Column("required_capabilities", sa.JSON(), nullable=True),
        sa.Column("estimated_cpu", sa.Float(), nullable=True),
        sa.Column("estimated_gpu", sa.Float(), nullable=True),
        sa.Column("estimated_memory", sa.Float(), nullable=True),
        sa.Column("prefer_cache_keys", sa.JSON(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=True),
        sa.Column("result_ref", sa.String(length=512), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ["name", "task_type", "urgency", "privacy_level", "status", "user_id"]:
        op.create_index(f"ix_dispatch_task_{col}", "dispatch_task", [col])

    op.create_table(
        "dispatch_run",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("task_id", sa.String(length=64), nullable=True),
        sa.Column("resource_id", sa.String(length=64), nullable=True),
        sa.Column("resource_name", sa.String(length=128), nullable=True),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("decision", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("create_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ["task_id", "resource_id", "status"]:
        op.create_index(f"ix_dispatch_run_{col}", "dispatch_run", [col])

    op.create_table(
        "dispatch_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.String(length=64), nullable=True),
        sa.Column("run_id", sa.String(length=64), nullable=True),
        sa.Column("level", sa.String(length=16), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("detail", sa.JSON(), nullable=True),
        sa.Column("create_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ["task_id", "run_id", "level", "create_time"]:
        op.create_index(f"ix_dispatch_log_{col}", "dispatch_log", [col])

    op.create_table(
        "compute_job",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("required_cpu", sa.Float(), nullable=True),
        sa.Column("required_gpu", sa.Float(), nullable=True),
        sa.Column("required_memory", sa.Float(), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ["name", "priority", "status", "user_id"]:
        op.create_index(f"ix_compute_job_{col}", "compute_job", [col])

    op.create_table(
        "compute_allocation",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("job_id", sa.String(length=64), nullable=True),
        sa.Column("resource_id", sa.String(length=64), nullable=True),
        sa.Column("allocated_cpu", sa.Float(), nullable=True),
        sa.Column("allocated_gpu", sa.Float(), nullable=True),
        sa.Column("allocated_memory", sa.Float(), nullable=True),
        sa.Column("strategy", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=True),
        sa.Column("decision", sa.JSON(), nullable=True),
        sa.Column("create_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ["job_id", "resource_id", "status"]:
        op.create_index(f"ix_compute_allocation_{col}", "compute_allocation", [col])


def downgrade() -> None:
    for col in ["job_id", "resource_id", "status"]:
        op.drop_index(f"ix_compute_allocation_{col}", table_name="compute_allocation")
    op.drop_table("compute_allocation")

    for col in ["name", "priority", "status", "user_id"]:
        op.drop_index(f"ix_compute_job_{col}", table_name="compute_job")
    op.drop_table("compute_job")

    for col in ["task_id", "run_id", "level", "create_time"]:
        op.drop_index(f"ix_dispatch_log_{col}", table_name="dispatch_log")
    op.drop_table("dispatch_log")

    for col in ["task_id", "resource_id", "status"]:
        op.drop_index(f"ix_dispatch_run_{col}", table_name="dispatch_run")
    op.drop_table("dispatch_run")

    for col in ["name", "task_type", "urgency", "privacy_level", "status", "user_id"]:
        op.drop_index(f"ix_dispatch_task_{col}", table_name="dispatch_task")
    op.drop_table("dispatch_task")

    for col in ["name", "node_type", "device_type", "ip", "region", "status", "privacy_level", "last_seen"]:
        op.drop_index(f"ix_managed_resource_{col}", table_name="managed_resource")
    op.drop_table("managed_resource")

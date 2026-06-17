"""Add multi-agent simulation sessions.

Revision ID: c4d5e6f7a8b9
Revises: b7a9d2c4e6f1
Create Date: 2026-05-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4d5e6f7a8b9"
down_revision: Union[str, Sequence[str], None] = "b7a9d2c4e6f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "multi_agent_simulation_session",
        sa.Column("session_id", sa.String(length=64), nullable=False),
        sa.Column("scenario_name", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("network_mode", sa.String(length=32), nullable=False),
        sa.Column("current_weights", sa.JSON(), nullable=False),
        sa.Column("current_snapshot", sa.JSON(), nullable=False),
        sa.Column("event_seq", sa.Integer(), nullable=False),
        sa.Column("create_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column(
            "update_time",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("session_id"),
    )
    op.create_index(
        "ix_multi_agent_simulation_session_scenario_name",
        "multi_agent_simulation_session",
        ["scenario_name"],
    )
    op.create_index(
        "ix_multi_agent_simulation_session_status",
        "multi_agent_simulation_session",
        ["status"],
    )
    op.create_index(
        "ix_multi_agent_simulation_session_network_mode",
        "multi_agent_simulation_session",
        ["network_mode"],
    )
    op.create_index(
        "ix_multi_agent_simulation_session_create_time",
        "multi_agent_simulation_session",
        ["create_time"],
    )

    op.create_table(
        "multi_agent_simulation_event",
        sa.Column("event_id", sa.String(length=64), nullable=False),
        sa.Column("session_id", sa.String(length=64), nullable=False),
        sa.Column("event_seq", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=128), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("create_time", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("event_id"),
    )
    op.create_index(
        "ix_multi_agent_simulation_event_session_id",
        "multi_agent_simulation_event",
        ["session_id"],
    )
    op.create_index(
        "ix_multi_agent_simulation_event_event_seq",
        "multi_agent_simulation_event",
        ["event_seq"],
    )
    op.create_index(
        "ix_multi_agent_simulation_event_event_type",
        "multi_agent_simulation_event",
        ["event_type"],
    )
    op.create_index(
        "ix_multi_agent_simulation_event_create_time",
        "multi_agent_simulation_event",
        ["create_time"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_multi_agent_simulation_event_create_time", table_name="multi_agent_simulation_event")
    op.drop_index("ix_multi_agent_simulation_event_event_type", table_name="multi_agent_simulation_event")
    op.drop_index("ix_multi_agent_simulation_event_event_seq", table_name="multi_agent_simulation_event")
    op.drop_index("ix_multi_agent_simulation_event_session_id", table_name="multi_agent_simulation_event")
    op.drop_table("multi_agent_simulation_event")

    op.drop_index("ix_multi_agent_simulation_session_create_time", table_name="multi_agent_simulation_session")
    op.drop_index("ix_multi_agent_simulation_session_network_mode", table_name="multi_agent_simulation_session")
    op.drop_index("ix_multi_agent_simulation_session_status", table_name="multi_agent_simulation_session")
    op.drop_index("ix_multi_agent_simulation_session_scenario_name", table_name="multi_agent_simulation_session")
    op.drop_table("multi_agent_simulation_session")

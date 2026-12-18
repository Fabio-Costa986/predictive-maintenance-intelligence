"""Create the equipment table (Equipment Management).

Revision ID: 0001
Revises:
Create Date: 2026-12-18 09:02:44.914676
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "equipment",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tag", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "equipment_type",
            sa.Enum(
                "motor",
                "pump",
                "compressor",
                "fan",
                "gearbox",
                "turbine",
                "other",
                name="equipment_type",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column(
            "criticality",
            sa.Enum(
                "low",
                "medium",
                "high",
                name="criticality",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "active",
                "under_maintenance",
                "inactive",
                "decommissioned",
                name="status",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("location", sa.String(length=120), nullable=True),
        sa.Column("installed_on", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_equipment")),
        sa.UniqueConstraint("tag", name=op.f("uq_equipment_tag")),
    )
    op.create_index(op.f("ix_equipment_status"), "equipment", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_equipment_status"), table_name="equipment")
    op.drop_table("equipment")

"""Persist whether an exam was ever shared via assignment

Revision ID: 0026_exam_has_been_shared
Revises: 0025_appeal_ai
Create Date: 2026-12-02
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0026_exam_has_been_shared"
down_revision: Union[str, None] = "0025_appeal_ai"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "exams",
        sa.Column("has_been_shared", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.execute(
        """
        UPDATE exams
        SET has_been_shared = true
        WHERE id IN (
            SELECT DISTINCT exam_id FROM exam_assignments
            UNION
            SELECT DISTINCT exam_id FROM exam_group_assignments
        )
        """
    )
    op.alter_column("exams", "has_been_shared", server_default=None)


def downgrade() -> None:
    op.drop_column("exams", "has_been_shared")

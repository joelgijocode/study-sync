"""student added courses

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-02 20:36:16.309554
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0003'
down_revision: str | None = '0002'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('courses', sa.Column('is_verified', sa.Boolean(), server_default=sa.text('true'), nullable=False))
    op.add_column('courses', sa.Column('created_by', sa.UUID(), nullable=True))
    op.add_column('courses', sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index(op.f('ix_courses_created_by'), 'courses', ['created_by'], unique=False)
    op.create_foreign_key('fk_courses_created_by_profiles', 'courses', 'profiles', ['created_by'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('fk_courses_created_by_profiles', 'courses', type_='foreignkey')
    op.drop_index(op.f('ix_courses_created_by'), table_name='courses')
    op.drop_column('courses', 'created_at')
    op.drop_column('courses', 'created_by')
    op.drop_column('courses', 'is_verified')

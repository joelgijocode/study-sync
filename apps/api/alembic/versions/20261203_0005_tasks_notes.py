"""Group tasks (deadlines) and notes; task_assigned and group_invite notifications

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-03 20:13:40.235453
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0005'
down_revision: str | None = '0004'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('group_notes',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('group_id', sa.UUID(), nullable=False),
    sa.Column('author_id', sa.UUID(), nullable=True),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('body', sa.String(length=5000), nullable=False),
    sa.Column('pinned', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['author_id'], ['profiles.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['group_id'], ['study_groups.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_notes_group_created', 'group_notes', ['group_id', 'created_at'], unique=False)
    op.create_table('group_tasks',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('group_id', sa.UUID(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('due_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('assignee_id', sa.UUID(), nullable=True),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('done_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('done_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['assignee_id'], ['profiles.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['created_by'], ['profiles.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['done_by'], ['profiles.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['group_id'], ['study_groups.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_group_tasks_assignee_id'), 'group_tasks', ['assignee_id'], unique=False)
    op.create_index('ix_tasks_group_due', 'group_tasks', ['group_id', 'due_at'], unique=False)
    op.drop_constraint('ck_notifications_kind', 'notifications', type_='check')
    op.create_check_constraint('ck_notifications_kind', 'notifications', "kind IN ('request_received', 'request_accepted', 'group_joined', 'session_scheduled', 'session_cancelled', 'task_assigned', 'group_invite')")
    op.execute("""
    DO $$
    BEGIN
      IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'auth') THEN
        ALTER TABLE group_tasks ENABLE ROW LEVEL SECURITY;
        ALTER TABLE group_notes ENABLE ROW LEVEL SECURITY;
      END IF;
    END $$;
    """)


def downgrade() -> None:
    op.execute("DELETE FROM notifications WHERE kind IN ('task_assigned', 'group_invite')")
    op.drop_constraint('ck_notifications_kind', 'notifications', type_='check')
    op.create_check_constraint('ck_notifications_kind', 'notifications', "kind IN ('request_received', 'request_accepted', 'group_joined', 'session_scheduled', 'session_cancelled')")
    op.drop_index('ix_tasks_group_due', table_name='group_tasks')
    op.drop_index(op.f('ix_group_tasks_assignee_id'), table_name='group_tasks')
    op.drop_table('group_tasks')
    op.drop_index('ix_notes_group_created', table_name='group_notes')
    op.drop_table('group_notes')

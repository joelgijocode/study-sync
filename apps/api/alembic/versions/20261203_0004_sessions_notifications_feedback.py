"""sessions notifications feedback

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-03 19:47:13.790303
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0004'
down_revision: str | None = '0003'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('notifications',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('profile_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.String(length=32), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('body', sa.String(length=300), nullable=True),
    sa.Column('link', sa.String(length=200), nullable=True),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind IN ('request_received', 'request_accepted', 'group_joined', 'session_scheduled', 'session_cancelled')", name='ck_notifications_kind'),
    sa.ForeignKeyConstraint(['profile_id'], ['profiles.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_notifications_profile_created', 'notifications', ['profile_id', 'created_at'], unique=False)
    op.create_table('study_sessions',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('group_id', sa.UUID(), nullable=False),
    sa.Column('title', sa.String(length=100), nullable=False),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('mode', sa.String(length=10), nullable=False),
    sa.Column('location', sa.String(length=200), nullable=True),
    sa.Column('agenda', sa.String(length=1000), nullable=True),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("mode IN ('in_person', 'online')", name='ck_sessions_mode'),
    sa.CheckConstraint('ends_at > starts_at', name='ck_sessions_order'),
    sa.ForeignKeyConstraint(['created_by'], ['profiles.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['group_id'], ['study_groups.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_sessions_group_starts', 'study_sessions', ['group_id', 'starts_at'], unique=False)
    op.create_table('match_feedback',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('session_id', sa.UUID(), nullable=False),
    sa.Column('rater_id', sa.UUID(), nullable=False),
    sa.Column('ratee_id', sa.UUID(), nullable=False),
    sa.Column('helpful', sa.Boolean(), nullable=False),
    sa.Column('score_at_time', sa.Double(), nullable=True),
    sa.Column('config_version', sa.String(length=32), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('rater_id <> ratee_id', name='ck_feedback_not_self'),
    sa.ForeignKeyConstraint(['ratee_id'], ['profiles.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['rater_id'], ['profiles.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['session_id'], ['study_sessions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('session_id', 'rater_id', 'ratee_id')
    )
    op.create_index(op.f('ix_match_feedback_rater_id'), 'match_feedback', ['rater_id'], unique=False)
    op.create_table('session_attendance',
    sa.Column('session_id', sa.UUID(), nullable=False),
    sa.Column('profile_id', sa.UUID(), nullable=False),
    sa.Column('rsvp', sa.String(length=10), nullable=False),
    sa.Column('checked_in_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("rsvp IN ('going', 'maybe', 'not_going')", name='ck_attendance_rsvp'),
    sa.ForeignKeyConstraint(['profile_id'], ['profiles.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['session_id'], ['study_sessions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id', 'profile_id')
    )
    op.create_index(op.f('ix_session_attendance_profile_id'), 'session_attendance', ['profile_id'], unique=False)
    op.alter_column('study_groups', 'created_by',
               existing_type=sa.UUID(),
               nullable=True)
    op.drop_constraint(op.f('study_groups_created_by_fkey'), 'study_groups', type_='foreignkey')
    op.create_foreign_key('study_groups_created_by_fkey', 'study_groups', 'profiles', ['created_by'], ['id'], ondelete='SET NULL')

    # Second line of defense on Supabase (see 0002): no direct table access for API roles.
    op.execute("""
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'auth') THEN
    ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
    ALTER TABLE study_sessions ENABLE ROW LEVEL SECURITY;
    ALTER TABLE session_attendance ENABLE ROW LEVEL SECURITY;
    ALTER TABLE match_feedback ENABLE ROW LEVEL SECURITY;
  END IF;
END $$;
""")


def downgrade() -> None:
    # WARNING: constraint name is None; this directive will fail as
    # rendered.  Add a name, or use a naming convention; see
    # https://alembic.sqlalchemy.org/en/latest/naming.html
    op.drop_constraint('study_groups_created_by_fkey', 'study_groups', type_='foreignkey')
    op.create_foreign_key(op.f('study_groups_created_by_fkey'), 'study_groups', 'profiles', ['created_by'], ['id'], ondelete='CASCADE')
    op.alter_column('study_groups', 'created_by',
               existing_type=sa.UUID(),
               nullable=False)
    op.drop_index(op.f('ix_session_attendance_profile_id'), table_name='session_attendance')
    op.drop_table('session_attendance')
    op.drop_index(op.f('ix_match_feedback_rater_id'), table_name='match_feedback')
    op.drop_table('match_feedback')
    op.drop_index('ix_sessions_group_starts', table_name='study_sessions')
    op.drop_table('study_sessions')
    op.drop_index('ix_notifications_profile_created', table_name='notifications')
    op.drop_table('notifications')

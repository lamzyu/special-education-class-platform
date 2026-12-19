"""Add independent teacher preparation sessions."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0007_preparation_sessions"
down_revision = "0006_teacher_ownership_jobs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "preparation_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("lesson_id", sa.String(36), sa.ForeignKey("lessons.id"), nullable=False),
        sa.Column("domain", sa.String(32), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("inputs", JSONB(), nullable=False),
        sa.Column("brief", JSONB(), nullable=True),
        sa.Column("brief_revision", sa.Integer(), nullable=False),
        sa.Column("confirmed_revision", sa.Integer(), nullable=True),
        sa.Column("context_hash", sa.String(64), nullable=True),
        sa.Column("active_interaction_id", sa.String(36), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("lesson_id", "domain", name="uq_preparation_lesson_domain"),
    )
    op.create_index("ix_preparation_sessions_lesson_id", "preparation_sessions", ["lesson_id"])
    op.create_table(
        "preparation_interactions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("preparation_sessions.id"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("stage", sa.String(16), nullable=False),
        sa.Column("message", sa.String(6000), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("context_hash", sa.String(64), nullable=False),
        sa.Column("request_snapshot", JSONB(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempt_id", sa.String(36), nullable=False),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("response", JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("session_id", "request_id", name="uq_preparation_request"),
    )
    op.create_index("ix_preparation_interactions_session_id", "preparation_interactions", ["session_id"])


def downgrade():
    op.drop_table("preparation_interactions")
    op.drop_table("preparation_sessions")

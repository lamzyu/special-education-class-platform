"""Add an optional title to ABC records."""

import sqlalchemy as sa
from alembic import op

revision = "0010_abc_record_title"
down_revision = "0009_separate_student_materials"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("abc_records", sa.Column("title", sa.Text(), nullable=False, server_default=""))


def downgrade():
    op.drop_column("abc_records", "title")

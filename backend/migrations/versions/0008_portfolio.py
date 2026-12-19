import sqlalchemy as sa
from alembic import op

revision = "0008_portfolio"
down_revision = "0007_preparation_sessions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "abc_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("student_id", sa.String(36), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("antecedent", sa.String(2000), nullable=False),
        sa.Column("behavior", sa.String(2000), nullable=False),
        sa.Column("consequence", sa.String(2000), nullable=False),
        sa.Column("note", sa.String(1000), nullable=False),
    )
    op.create_index("ix_abc_records_student_id", "abc_records", ["student_id"])
    op.create_index("ix_abc_records_observed_at", "abc_records", ["observed_at"])

    op.create_table(
        "growth_entries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("student_id", sa.String(36), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("occurred_at", sa.Date(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.String(2000), nullable=False),
        sa.Column("asset_id", sa.String(36), sa.ForeignKey("assets.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_growth_entries_student_id", "growth_entries", ["student_id"])

    op.create_table(
        "checkin_days",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("student_id", sa.String(36), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("skipped", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("student_id", "day", name="uq_checkin_day_student"),
    )
    op.create_index("ix_checkin_days_student_id", "checkin_days", ["student_id"])

    op.create_table(
        "checkin_entries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("student_id", sa.String(36), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("category", sa.String(20), nullable=False),
        sa.Column("item", sa.String(50), nullable=False),
        sa.Column("note", sa.String(500), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_checkin_entries_student_day", "checkin_entries", ["student_id", "day"])



def downgrade():
    op.drop_index("ix_checkin_entries_student_day", table_name="checkin_entries")
    op.drop_table("checkin_entries")
    op.drop_index("ix_checkin_days_student_id", table_name="checkin_days")
    op.drop_table("checkin_days")
    op.drop_index("ix_growth_entries_student_id", table_name="growth_entries")
    op.drop_table("growth_entries")
    op.drop_index("ix_abc_records_observed_at", table_name="abc_records")
    op.drop_index("ix_abc_records_student_id", table_name="abc_records")
    op.drop_table("abc_records")

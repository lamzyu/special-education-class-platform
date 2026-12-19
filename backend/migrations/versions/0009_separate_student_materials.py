"""Separate saved student materials from lesson plans without discarding them."""

import json
from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0009_separate_student_materials"
down_revision = "0008_portfolio"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("uq_preparation_lesson_domain", "preparation_sessions", type_="unique")
    op.add_column("preparation_sessions", sa.Column("draft", JSONB(), nullable=False, server_default="{}"))
    op.create_table(
        "student_material_sets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("lesson_id", sa.String(36), sa.ForeignKey("lessons.id", ondelete="SET NULL"), unique=True),
        sa.Column("lesson_title", sa.String(200), nullable=False),
        sa.Column("source_plan_version", sa.Integer(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("materials", JSONB(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_student_material_sets_owner_id", "student_material_sets", ["owner_id"])
    op.add_column("assets", sa.Column("purpose", sa.String(20), nullable=False, server_default="teaching"))
    op.add_column("lessons", sa.Column("adjustment_click_count", sa.Integer(), nullable=False, server_default="0"))
    connection = op.get_bind()
    asset_ids = connection.execute(sa.text(
        "SELECT DISTINCT asset_id FROM growth_entries WHERE asset_id IS NOT NULL"
    )).scalars().all()
    for asset_id in asset_ids:
        in_teaching = connection.execute(sa.text(
            "SELECT EXISTS (SELECT 1 FROM lessons "
            "WHERE CAST(plan AS text) LIKE :pattern OR CAST(available_materials AS text) LIKE :pattern)"
        ), {"pattern": f"%{asset_id}%"}).scalar_one()
        if not in_teaching:
            connection.execute(sa.text("UPDATE assets SET purpose='portfolio' WHERE id=:id"), {"id": asset_id})
            continue
        portfolio_id = str(uuid4())
        connection.execute(sa.text(
            "INSERT INTO assets (id, owner_id, name, mime_type, alt, storage_name, purpose) "
            "SELECT :new_id, owner_id, name, mime_type, alt, storage_name, 'portfolio' "
            "FROM assets WHERE id=:old_id"
        ), {"new_id": portfolio_id, "old_id": asset_id})
        connection.execute(sa.text(
            "UPDATE growth_entries SET asset_id=:new_id WHERE asset_id=:old_id"
        ), {"new_id": portfolio_id, "old_id": asset_id})
    rows = connection.execute(sa.text(
        "SELECT id, owner_id, title, plan_version, updated_at, plan FROM lessons WHERE plan IS NOT NULL"
    )).mappings()
    for row in rows:
        plan = row["plan"]
        if not isinstance(plan, dict):
            continue
        resources = plan.get("resources", [])
        student = [item for item in resources if item.get("audience") == "student"]
        if not student:
            continue
        materials = [{key: item[key] for key in ("title", "type", "scope", "blocks") if key in item}
                     for item in student]
        connection.execute(sa.text(
            "INSERT INTO student_material_sets "
            "(id, owner_id, lesson_id, lesson_title, source_plan_version, revision, materials, updated_at) "
            "VALUES (:id, :owner, :lesson, :title, :version, 1, CAST(:materials AS jsonb), :updated)"
        ), {"id": str(uuid4()), "owner": row["owner_id"], "lesson": row["id"], "title": row["title"],
            "version": None if any(item.get("needs_update") for item in student) else row["plan_version"],
            "materials": json.dumps(materials, ensure_ascii=False),
            "updated": row["updated_at"]})
        plan["resources"] = [item for item in resources if item.get("audience") != "student"]
        connection.execute(sa.text("UPDATE lessons SET plan=CAST(:plan AS jsonb) WHERE id=:id"),
                           {"plan": json.dumps(plan, ensure_ascii=False), "id": row["id"]})


def downgrade():
    raise RuntimeError("独立学生材料迁移不可自动回退，请先备份并手动迁回材料。")

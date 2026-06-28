"""data management workspace v1

Revision ID: 20260628_data_management_v1
Revises: dca6d52fb04f
Create Date: 2026-06-28 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "20260628_data_management_v1"
down_revision = "dca6d52fb04f"
branch_labels = None
depends_on = None


def _tables():
    return set(sa.inspect(op.get_bind()).get_table_names())


def _columns(table_name: str):
    return {item["name"] for item in sa.inspect(op.get_bind()).get_columns(table_name)}


def _common_columns():
    return [
        sa.Column("status", sa.Integer(), nullable=False, server_default="1", comment="Status"),
        sa.Column("sort", sa.Integer(), nullable=False, server_default="0", comment="Sort"),
        sa.Column("creator_id", sa.Integer(), nullable=True, comment="Creator"),
        sa.Column("modifier_id", sa.Integer(), nullable=True, comment="Modifier"),
        sa.Column("create_datetime", sa.DateTime(), server_default=sa.text("now()"), nullable=False, comment="Create time"),
        sa.Column("update_datetime", sa.DateTime(), server_default=sa.text("now()"), nullable=False, comment="Update time"),
        sa.Column("delete_datetime", sa.DateTime(), nullable=True, comment="Delete time"),
        sa.Column("is_delete", sa.Boolean(), nullable=False, server_default=sa.text("0"), comment="Soft delete"),
    ]


def _add_column_if_missing(table_name: str, column: sa.Column) -> None:
    if table_name in _tables() and column.name not in _columns(table_name):
        op.add_column(table_name, column)


def upgrade():
    tables = _tables()

    if "deal_requirement" not in tables:
        op.create_table(
            "deal_requirement",
            sa.Column("id", sa.Integer(), nullable=False, comment="Primary key"),
            sa.Column("project_id", sa.Integer(), nullable=True, comment="Project/opportunity ID"),
            sa.Column("requirement_code", sa.String(length=80), nullable=True, comment="Requirement code"),
            sa.Column("requirement_title", sa.String(length=200), nullable=False, comment="Requirement title"),
            sa.Column("buyer_name", sa.String(length=160), nullable=True, comment="Buyer name"),
            sa.Column("business_scenario", sa.String(length=160), nullable=True, comment="Business scenario"),
            sa.Column("budget_range", sa.String(length=80), nullable=True, comment="Budget range"),
            sa.Column("priority", sa.String(length=40), nullable=True, comment="Priority"),
            sa.Column("requirement_status", sa.String(length=40), nullable=False, server_default="draft", comment="Requirement status"),
            sa.Column("summary", sa.Text(), nullable=True, comment="Summary"),
            sa.Column("scope_json", sa.JSON(), nullable=True, comment="Requirement scope"),
            sa.Column("pain_points_json", sa.JSON(), nullable=True, comment="Pain points"),
            sa.Column("stakeholders_json", sa.JSON(), nullable=True, comment="Stakeholders"),
            sa.Column("tags_json", sa.JSON(), nullable=True, comment="Tags"),
            *_common_columns(),
            sa.PrimaryKeyConstraint("id"),
            comment="Deal requirement workspace",
        )
        op.create_index("ix_deal_requirement_project_id", "deal_requirement", ["project_id"], unique=False)
        op.create_index("ix_deal_requirement_requirement_code", "deal_requirement", ["requirement_code"], unique=False)
        op.create_index("ix_deal_requirement_requirement_title", "deal_requirement", ["requirement_title"], unique=False)
        op.create_index("ix_deal_requirement_buyer_name", "deal_requirement", ["buyer_name"], unique=False)
        op.create_index("ix_deal_requirement_requirement_status", "deal_requirement", ["requirement_status"], unique=False)

    if "deal_buyer_intel_record" not in tables:
        op.create_table(
            "deal_buyer_intel_record",
            sa.Column("id", sa.Integer(), nullable=False, comment="Primary key"),
            sa.Column("task_id", sa.Integer(), nullable=True, comment="Mining task ID"),
            sa.Column("buyer_keyword", sa.String(length=160), nullable=False, comment="Buyer keyword"),
            sa.Column("company_name", sa.String(length=160), nullable=True, comment="Company name"),
            sa.Column("info_type", sa.String(length=80), nullable=False, server_default="search_result", comment="Intel type"),
            sa.Column("title", sa.String(length=240), nullable=False, comment="Title"),
            sa.Column("source_url", sa.String(length=500), nullable=True, comment="Source URL"),
            sa.Column("publish_time", sa.DateTime(), nullable=True, comment="Publish time"),
            sa.Column("summary", sa.Text(), nullable=True, comment="Summary"),
            sa.Column("extracted_json", sa.JSON(), nullable=True, comment="Structured extraction"),
            sa.Column("confidence_score", sa.Numeric(6, 4), nullable=True, comment="Confidence score"),
            sa.Column("evidence_json", sa.JSON(), nullable=True, comment="Evidence"),
            *_common_columns(),
            sa.PrimaryKeyConstraint("id"),
            comment="Deal buyer public intelligence record",
        )
        op.create_index("ix_deal_buyer_intel_record_task_id", "deal_buyer_intel_record", ["task_id"], unique=False)
        op.create_index("ix_deal_buyer_intel_record_buyer_keyword", "deal_buyer_intel_record", ["buyer_keyword"], unique=False)
        op.create_index("ix_deal_buyer_intel_record_company_name", "deal_buyer_intel_record", ["company_name"], unique=False)
        op.create_index("ix_deal_buyer_intel_record_info_type", "deal_buyer_intel_record", ["info_type"], unique=False)
        op.create_index("ix_deal_buyer_intel_record_title", "deal_buyer_intel_record", ["title"], unique=False)

    _add_column_if_missing("deal_project_material", sa.Column("requirement_id", sa.Integer(), nullable=True, comment="Requirement ID"))
    _add_column_if_missing("deal_project_material", sa.Column("material_category", sa.String(length=40), nullable=False, server_default="requirement_file", comment="Material category"))
    _add_column_if_missing("deal_project_material", sa.Column("communication_channel", sa.String(length=80), nullable=True, comment="Communication channel"))
    _add_column_if_missing("deal_project_material", sa.Column("occurred_at", sa.DateTime(), nullable=True, comment="Occurred at"))
    _add_column_if_missing("deal_project_material", sa.Column("participants_json", sa.JSON(), nullable=True, comment="Participants"))
    _add_column_if_missing("deal_project_material", sa.Column("evidence_json", sa.JSON(), nullable=True, comment="Evidence"))

    _add_column_if_missing("deal_crawler_mining_task", sa.Column("buyer_keyword", sa.String(length=160), nullable=True, comment="Buyer keyword"))
    _add_column_if_missing("deal_crawler_mining_task", sa.Column("search_scope", sa.String(length=80), nullable=True, comment="Search scope"))
    _add_column_if_missing("deal_crawler_mining_task", sa.Column("provider", sa.String(length=80), nullable=True, comment="Search provider"))
    _add_column_if_missing("deal_crawler_mining_task", sa.Column("crawl_depth", sa.Integer(), nullable=False, server_default="1", comment="Crawl depth"))
    _add_column_if_missing("deal_crawler_mining_task", sa.Column("use_model_extract", sa.Integer(), nullable=False, server_default="0", comment="Use model extraction"))

    _add_column_if_missing("deal_crawler_result", sa.Column("buyer_keyword", sa.String(length=160), nullable=True, comment="Buyer keyword"))
    _add_column_if_missing("deal_crawler_result", sa.Column("source_category", sa.String(length=80), nullable=True, comment="Source category"))
    _add_column_if_missing("deal_crawler_result", sa.Column("content_markdown", sa.Text(), nullable=True, comment="Content markdown"))
    _add_column_if_missing("deal_crawler_result", sa.Column("extracted_json", sa.JSON(), nullable=True, comment="Structured extraction"))
    _add_column_if_missing("deal_crawler_result", sa.Column("confidence_score", sa.Numeric(6, 4), nullable=True, comment="Confidence score"))
    _add_column_if_missing("deal_crawler_result", sa.Column("ingest_status", sa.String(length=40), nullable=False, server_default="collected", comment="Ingest status"))

    for column in [
        sa.Column("buyer_name", sa.String(length=160), nullable=True, comment="Buyer name"),
        sa.Column("tender_title", sa.String(length=240), nullable=True, comment="Tender title"),
        sa.Column("region", sa.String(length=80), nullable=True, comment="Region"),
        sa.Column("procurement_method", sa.String(length=80), nullable=True, comment="Procurement method"),
        sa.Column("winning_vendor", sa.String(length=160), nullable=True, comment="Winning vendor"),
        sa.Column("winning_amount", sa.Numeric(14, 2), nullable=True, comment="Winning amount"),
        sa.Column("publish_time", sa.DateTime(), nullable=True, comment="Publish time"),
        sa.Column("source_url", sa.String(length=500), nullable=True, comment="Source URL"),
        sa.Column("scoring_criteria_json", sa.JSON(), nullable=True, comment="Scoring criteria"),
        sa.Column("key_requirements_json", sa.JSON(), nullable=True, comment="Key requirements"),
        sa.Column("competitors_json", sa.JSON(), nullable=True, comment="Competitors"),
        sa.Column("evidence_json", sa.JSON(), nullable=True, comment="Evidence"),
    ]:
        _add_column_if_missing("deal_history_project", column)


def downgrade():
    tables = _tables()
    for table_name, columns in {
        "deal_history_project": [
            "evidence_json",
            "competitors_json",
            "key_requirements_json",
            "scoring_criteria_json",
            "source_url",
            "publish_time",
            "winning_amount",
            "winning_vendor",
            "procurement_method",
            "region",
            "tender_title",
            "buyer_name",
        ],
        "deal_crawler_result": [
            "ingest_status",
            "confidence_score",
            "extracted_json",
            "content_markdown",
            "source_category",
            "buyer_keyword",
        ],
        "deal_crawler_mining_task": [
            "use_model_extract",
            "crawl_depth",
            "provider",
            "search_scope",
            "buyer_keyword",
        ],
        "deal_project_material": [
            "evidence_json",
            "participants_json",
            "occurred_at",
            "communication_channel",
            "material_category",
            "requirement_id",
        ],
    }.items():
        if table_name in tables:
            existing = _columns(table_name)
            for column in columns:
                if column in existing:
                    op.drop_column(table_name, column)

    if "deal_buyer_intel_record" in tables:
        op.drop_table("deal_buyer_intel_record")
    if "deal_requirement" in tables:
        op.drop_table("deal_requirement")

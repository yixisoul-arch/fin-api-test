"""接口用例复用：节点引用单节点用例（2026-12-10）

case_node_configs 加列 referenced_case_id（可空 + 索引）：非空时本节点是
「接口用例」（单节点用例）的引用实例，api_id/post_extract/assertions/env_id
等一律以被引用用例为准（完全接管，引用语义）。

可空、零数据迁移：NULL 即「裸接口绑定」，存量节点行为完全不变。

Revision ID: f2b4c6d8e0a1
Revises: b7c8d9e0f1a2
Create Date: 2026-12-10
"""
from alembic import op
import sqlalchemy as sa

revision = 'f2b4c6d8e0a1'
down_revision = 'b7c8d9e0f1a2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("case_node_configs", sa.Column(
        "referenced_case_id", sa.Integer(), sa.ForeignKey("test_cases.id"), nullable=True,
        comment="引用接口用例（单节点用例）ID；非空时本节点是接口用例的引用实例，"
                "api_id/post_extract/assertions/env_id 等一律以被引用用例为准（完全接管，引用语义）"))
    op.create_index("ix_case_node_configs_referenced_case_id", "case_node_configs", ["referenced_case_id"])


def downgrade() -> None:
    op.drop_index("ix_case_node_configs_referenced_case_id", table_name="case_node_configs")
    op.drop_column("case_node_configs", "referenced_case_id")

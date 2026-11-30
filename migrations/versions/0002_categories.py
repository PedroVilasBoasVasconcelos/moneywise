"""Add user transaction categories.

Revision ID: 0002_categories
Revises: 0001_initial_schema
Create Date: 2026-11-29 21:40:00.000000
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = "0002_categories"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


DEFAULT_CATEGORIES = {
    "expense": (
        "Moradia",
        "Alimentação",
        "Transporte",
        "Contas e serviços",
        "Saúde",
        "Educação",
        "Lazer",
        "Compras",
        "Assinaturas",
        "Impostos",
        "Outros",
    ),
    "income": (
        "Salário",
        "Renda extra",
        "Investimentos",
        "Reembolso",
        "Benefícios",
        "Outros",
    ),
}

CATEGORY_COLORS = (
    "#8B76FF",
    "#FFD84D",
    "#53D6A0",
    "#55A9E8",
    "#FF7B88",
    "#F29B55",
)


def upgrade():
    op.create_table(
        "transaction_categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("category_type", sa.String(length=16), nullable=False),
        sa.Column("color", sa.String(length=7), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "category_type IN ('income', 'expense')",
            name="ck_transaction_categories_type",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "category_type",
            "name",
            name="uq_transaction_categories_user_type_name",
        ),
    )
    op.create_index(
        op.f("ix_transaction_categories_user_id"),
        "transaction_categories",
        ["user_id"],
        unique=False,
    )

    connection = op.get_bind()
    users = sa.table("users", sa.column("id", sa.Integer()))
    transactions = sa.table(
        "transactions",
        sa.column("user_id", sa.Integer()),
        sa.column("category", sa.String()),
        sa.column("transaction_type", sa.String()),
    )
    categories = sa.table(
        "transaction_categories",
        sa.column("user_id", sa.Integer()),
        sa.column("name", sa.String(255)),
        sa.column("category_type", sa.String(16)),
        sa.column("color", sa.String(7)),
        sa.column("is_default", sa.Boolean()),
        sa.column("created_at", sa.DateTime()),
    )
    created_at = datetime.now(timezone.utc).replace(tzinfo=None)

    for (user_id,) in connection.execute(sa.select(users.c.id)):
        category_entries = [
            (name, category_type, True)
            for category_type, names in DEFAULT_CATEGORIES.items()
            for name in names
        ]
        category_entries.extend(
            (name, category_type, False)
            for name, category_type in connection.execute(
                sa.select(
                    transactions.c.category,
                    transactions.c.transaction_type,
                )
                .where(transactions.c.user_id == user_id)
                .distinct()
            )
            if name and category_type in DEFAULT_CATEGORIES
        )

        seen = set()
        for index, (name, category_type, is_default) in enumerate(
            category_entries
        ):
            key = (category_type, name.casefold())
            if key in seen:
                continue
            seen.add(key)
            connection.execute(
                categories.insert().values(
                    user_id=user_id,
                    name=name,
                    category_type=category_type,
                    color=CATEGORY_COLORS[index % len(CATEGORY_COLORS)],
                    is_default=is_default,
                    created_at=created_at,
                )
            )


def downgrade():
    op.drop_index(
        op.f("ix_transaction_categories_user_id"),
        table_name="transaction_categories",
    )
    op.drop_table("transaction_categories")

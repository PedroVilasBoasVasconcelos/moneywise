"""Add budgets, savings goals, and automatic recurring transactions.

Revision ID: 0003_financial_planning
Revises: 0002_categories
Create Date: 2026-11-29
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_financial_planning"
down_revision = "0002_categories"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "category_budgets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("monthly_limit", sa.Numeric(10, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "monthly_limit > 0",
            name="ck_category_budgets_monthly_limit",
        ),
        sa.ForeignKeyConstraint(["category_id"], ["transaction_categories.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "category_id",
            name="uq_category_budgets_user_category",
        ),
    )
    op.create_index(
        op.f("ix_category_budgets_user_id"),
        "category_budgets",
        ["user_id"],
        unique=False,
    )

    op.create_table(
        "financial_goals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("target_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("deadline", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "target_amount > 0",
            name="ck_financial_goals_target_amount",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_financial_goals_user_id"),
        "financial_goals",
        ["user_id"],
        unique=False,
    )

    op.create_table(
        "goal_contributions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("goal_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("contribution_type", sa.String(length=16), nullable=False),
        sa.Column("contribution_date", sa.Date(), nullable=False),
        sa.Column("note", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "contribution_type IN ('deposit', 'withdrawal')",
            name="ck_goal_contributions_type",
        ),
        sa.CheckConstraint("amount > 0", name="ck_goal_contributions_amount"),
        sa.ForeignKeyConstraint(["goal_id"], ["financial_goals.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_goal_contributions_goal_id"),
        "goal_contributions",
        ["goal_id"],
        unique=False,
    )

    op.create_table(
        "recurring_transactions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("payment_method", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("transaction_type", sa.String(length=16), nullable=False),
        sa.Column("frequency", sa.String(length=16), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("next_occurrence", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "transaction_type IN ('income', 'expense')",
            name="ck_recurring_transactions_type",
        ),
        sa.CheckConstraint(
            "frequency IN ('weekly', 'monthly', 'yearly')",
            name="ck_recurring_transactions_frequency",
        ),
        sa.CheckConstraint("amount > 0", name="ck_recurring_transactions_amount"),
        sa.ForeignKeyConstraint(["category_id"], ["transaction_categories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_recurring_transactions_user_id"),
        "recurring_transactions",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_recurring_transactions_category_id"),
        "recurring_transactions",
        ["category_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_recurring_transactions_next_occurrence"),
        "recurring_transactions",
        ["next_occurrence"],
        unique=False,
    )

    with op.batch_alter_table("transactions") as batch_op:
        batch_op.add_column(sa.Column("recurring_schedule_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_transactions_recurring_schedule_id",
            "recurring_transactions",
            ["recurring_schedule_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            op.f("ix_transactions_recurring_schedule_id"),
            ["recurring_schedule_id"],
            unique=False,
        )
        batch_op.create_unique_constraint(
            "uq_transactions_recurring_schedule_date",
            ["recurring_schedule_id", "transaction_date"],
        )


def downgrade():
    with op.batch_alter_table("transactions") as batch_op:
        batch_op.drop_constraint(
            "uq_transactions_recurring_schedule_date",
            type_="unique",
        )
        batch_op.drop_index(op.f("ix_transactions_recurring_schedule_id"))
        batch_op.drop_constraint(
            "fk_transactions_recurring_schedule_id",
            type_="foreignkey",
        )
        batch_op.drop_column("recurring_schedule_id")

    op.drop_index(
        op.f("ix_recurring_transactions_next_occurrence"),
        table_name="recurring_transactions",
    )
    op.drop_index(
        op.f("ix_recurring_transactions_category_id"),
        table_name="recurring_transactions",
    )
    op.drop_index(
        op.f("ix_recurring_transactions_user_id"),
        table_name="recurring_transactions",
    )
    op.drop_table("recurring_transactions")

    op.drop_index(
        op.f("ix_goal_contributions_goal_id"),
        table_name="goal_contributions",
    )
    op.drop_table("goal_contributions")

    op.drop_index(
        op.f("ix_financial_goals_user_id"),
        table_name="financial_goals",
    )
    op.drop_table("financial_goals")

    op.drop_index(
        op.f("ix_category_budgets_user_id"),
        table_name="category_budgets",
    )
    op.drop_table("category_budgets")

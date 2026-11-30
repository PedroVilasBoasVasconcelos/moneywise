from datetime import datetime, timezone

from app.extensions import db


class CategoryBudget(db.Model):
    __tablename__ = "category_budgets"
    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "category_id",
            name="uq_category_budgets_user_category",
        ),
        db.CheckConstraint(
            "monthly_limit > 0",
            name="ck_category_budgets_monthly_limit",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("transaction_categories.id", ondelete="CASCADE"),
        nullable=False,
    )
    monthly_limit = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    category = db.relationship("Category")


class FinancialGoal(db.Model):
    __tablename__ = "financial_goals"
    __table_args__ = (
        db.CheckConstraint(
            "target_amount > 0",
            name="ck_financial_goals_target_amount",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(120), nullable=False)
    target_amount = db.Column(db.Numeric(10, 2), nullable=False)
    deadline = db.Column(db.Date, nullable=True)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    contributions = db.relationship(
        "GoalContribution",
        back_populates="goal",
        cascade="all, delete-orphan",
    )


class GoalContribution(db.Model):
    __tablename__ = "goal_contributions"
    __table_args__ = (
        db.CheckConstraint(
            "contribution_type IN ('deposit', 'withdrawal')",
            name="ck_goal_contributions_type",
        ),
        db.CheckConstraint(
            "amount > 0",
            name="ck_goal_contributions_amount",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    goal_id = db.Column(
        db.Integer,
        db.ForeignKey("financial_goals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    contribution_type = db.Column(db.String(16), nullable=False)
    contribution_date = db.Column(db.Date, nullable=False)
    note = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    goal = db.relationship("FinancialGoal", back_populates="contributions")

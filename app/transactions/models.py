from datetime import datetime, timezone

from app.extensions import db


class Category(db.Model):
    __tablename__ = "transaction_categories"
    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "category_type",
            "name",
            name="uq_transaction_categories_user_type_name",
        ),
        db.CheckConstraint(
            "category_type IN ('income', 'expense')",
            name="ck_transaction_categories_type",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(255), nullable=False)
    category_type = db.Column(db.String(16), nullable=False)
    color = db.Column(db.String(7), nullable=False)
    is_default = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = db.relationship("User", back_populates="categories")

    def __repr__(self) -> str:
        return f"<Category {self.name} ({self.category_type}) ID {self.id}>"


class RecurringTransaction(db.Model):
    __tablename__ = "recurring_transactions"
    __table_args__ = (
        db.CheckConstraint(
            "transaction_type IN ('income', 'expense')",
            name="ck_recurring_transactions_type",
        ),
        db.CheckConstraint(
            "frequency IN ('weekly', 'monthly', 'yearly')",
            name="ck_recurring_transactions_frequency",
        ),
        db.CheckConstraint("amount > 0", name="ck_recurring_transactions_amount"),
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
        db.ForeignKey("transaction_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(255), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_method = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    transaction_type = db.Column(db.String(16), nullable=False)
    frequency = db.Column(db.String(16), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    next_occurrence = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    category = db.relationship("Category")
    transactions = db.relationship(
        "Transaction",
        back_populates="recurring_schedule",
        passive_deletes=True,
    )


class Transaction(db.Model):
    __tablename__ = "transactions"
    __table_args__ = (
        db.UniqueConstraint(
            "recurring_schedule_id",
            "transaction_date",
            name="uq_transactions_recurring_schedule_date",
        ),
    )

    transaction_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    title = db.Column(db.String(255), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    category = db.Column(db.String(255), nullable=False)
    payment_method = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    transaction_date = db.Column(db.Date, nullable=True, index=True)
    transaction_hour = db.Column(db.Time, nullable=True)
    is_recurring = db.Column(db.Boolean, default=False, nullable=False)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    interval = db.Column(db.String(255), nullable=True)
    number_of_payments = db.Column(db.Integer, nullable=True)
    transaction_type = db.Column(db.String(32), nullable=False, index=True)
    recurring_schedule_id = db.Column(
        db.Integer,
        db.ForeignKey("recurring_transactions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    user = db.relationship("User", back_populates="transactions")
    recurring_schedule = db.relationship(
        "RecurringTransaction",
        back_populates="transactions",
    )

    def to_dict(self) -> dict:
        return {
            "transaction_id": self.transaction_id,
            "user_id": self.user_id,
            "created_at": self.created_at.isoformat(),
            "title": self.title,
            "amount": float(self.amount),
            "category": self.category,
            "payment_method": self.payment_method,
            "description": self.description,
            "transaction_date": (
                self.transaction_date.isoformat()
                if self.transaction_date
                else ""
            ),
            "transaction_hour": (
                self.transaction_hour.strftime("%H:%M")
                if self.transaction_hour
                else ""
            ),
            "is_recurring": self.is_recurring,
            "start_date": self.start_date.isoformat() if self.start_date else "",
            "end_date": self.end_date.isoformat() if self.end_date else "",
            "interval": self.interval,
            "number_of_payments": self.number_of_payments,
            "transaction_type": self.transaction_type,
        }

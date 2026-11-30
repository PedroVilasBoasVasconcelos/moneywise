from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.extensions import db
from app.planning.models import CategoryBudget, FinancialGoal, GoalContribution
from app.planning.services import next_recurrence_date
from app.transactions.models import Category, RecurringTransaction, Transaction
from app.transactions.category_service import CategoryService


def test_budget_warns_at_eighty_percent_and_marks_limit_reached(
    app,
    authenticated_client,
    create_transaction,
):
    client, user = authenticated_client()
    assert client.get("/planning/").status_code == 200

    with app.app_context():
        category = db.session.execute(
            select(Category).where(
                Category.user_id == user.id,
                Category.category_type == "expense",
            )
        ).scalars().first()
        category_id = category.id
        category_name = category.name
        create_transaction(
            user=user,
            amount="80",
            category=category_name,
            transaction_date=date.today(),
        )

    client.post(
        f"/planning/budgets/{category_id}",
        data={"monthly_limit": "100"},
    )
    warning_page = client.get("/planning/")
    assert b"Perto do limite" in warning_page.data

    with app.app_context():
        create_transaction(
            user=user,
            amount="20",
            category=category_name,
            transaction_date=date.today(),
        )

    exceeded_page = client.get("/planning/")
    assert b"Limite atingido" in exceeded_page.data

    with app.app_context():
        budget = db.session.execute(
            select(CategoryBudget).where(
                CategoryBudget.user_id == user.id,
                CategoryBudget.category_id == category_id,
            )
        ).scalar_one()
        assert budget.monthly_limit == Decimal("100.00")


def test_budget_rejects_another_users_category(
    app,
    authenticated_client,
    create_user,
):
    client, user = authenticated_client()
    other_user = create_user(name="Other Test User", email="other@example.com")
    with app.app_context():
        category = next(
            category
            for category in CategoryService.ensure_defaults(other_user.id)
            if category.category_type == "expense"
        )
        category_id = category.id

    response = client.post(
        f"/planning/budgets/{category_id}",
        data={"monthly_limit": "100"},
        follow_redirects=True,
    )

    assert b"Categoria de despesa nao encontrada." in response.data
    with app.app_context():
        assert db.session.execute(
            select(CategoryBudget).where(CategoryBudget.user_id == user.id)
        ).scalars().all() == []


def test_goal_tracks_deposits_withdrawals_and_rejects_overspending(
    app,
    authenticated_client,
):
    client, user = authenticated_client()
    client.post(
        "/planning/goals",
        data={"title": "Viagem", "target_amount": "1000", "deadline": ""},
    )
    with app.app_context():
        goal = db.session.execute(
            select(FinancialGoal).where(FinancialGoal.user_id == user.id)
        ).scalar_one()
        goal_id = goal.id

    for kind, amount in (("deposit", "200"), ("withdrawal", "50")):
        response = client.post(
            f"/planning/goals/{goal_id}/contributions",
            data={
                "amount": amount,
                "contribution_type": kind,
                "contribution_date": date.today().isoformat(),
                "note": "",
            },
        )
        assert response.status_code == 302

    response = client.post(
        f"/planning/goals/{goal_id}/contributions",
        data={
            "amount": "151",
            "contribution_type": "withdrawal",
            "contribution_date": date.today().isoformat(),
            "note": "",
        },
        follow_redirects=True,
    )
    assert b"retirada nao pode ser maior" in response.data

    with app.app_context():
        contributions = db.session.execute(
            select(GoalContribution).where(GoalContribution.goal_id == goal_id)
        ).scalars().all()
        assert len(contributions) == 2
    planning_page = client.get("/planning/")
    assert b"R$ 150.00" in planning_page.data


def test_recurring_transaction_catches_up_due_occurrences_once(
    app,
    authenticated_client,
):
    client, user = authenticated_client()
    assert client.get("/transactions/create").status_code == 200
    with app.app_context():
        category = db.session.execute(
            select(Category).where(
                Category.user_id == user.id,
                Category.category_type == "expense",
            )
        ).scalars().first()
        category_name = category.name

    start_date = date.today() - timedelta(days=15)
    end_date = start_date + timedelta(days=14)
    response = client.post(
        "/transactions/create",
        data={
            "title": "Conta de internet",
            "amount": "89.90",
            "category": category_name,
            "payment_method": "Pix",
            "description": "Mensalidade",
            "transaction_date": start_date.isoformat(),
            "transaction_type": "expense",
            "repeat_automatically": "on",
            "repeat_frequency": "weekly",
            "repeat_end_date": end_date.isoformat(),
        },
    )
    assert response.status_code == 302

    assert client.get("/transactions/").status_code == 200
    assert client.get("/transactions/").status_code == 200

    with app.app_context():
        schedule = db.session.execute(
            select(RecurringTransaction).where(
                RecurringTransaction.user_id == user.id
            )
        ).scalar_one()
        transactions = db.session.execute(
            select(Transaction)
            .where(
                Transaction.user_id == user.id,
                Transaction.recurring_schedule_id == schedule.id,
            )
            .order_by(Transaction.transaction_date)
        ).scalars().all()
        assert [item.transaction_date for item in transactions] == [
            start_date,
            start_date + timedelta(days=7),
            end_date,
        ]
        assert all(not item.is_recurring for item in transactions)
        assert not schedule.is_active
        recurring_id = schedule.id

    client.post(f"/planning/recurring/{recurring_id}/delete")
    with app.app_context():
        assert db.session.get(RecurringTransaction, recurring_id) is None
        preserved_transactions = db.session.execute(
            select(Transaction).where(Transaction.user_id == user.id)
        ).scalars().all()
        assert len(preserved_transactions) == 3
        assert all(
            item.recurring_schedule_id is None
            for item in preserved_transactions
        )


def test_recurrence_dates_keep_the_original_day_at_month_and_leap_year_boundaries():
    january_31 = date(2026, 1, 31)
    february_28 = next_recurrence_date("monthly", january_31, january_31)
    assert february_28 == date(2026, 2, 28)
    assert next_recurrence_date("monthly", february_28, january_31) == date(
        2026,
        3,
        31,
    )

    leap_day = date(2024, 2, 29)
    assert next_recurrence_date("yearly", leap_day, leap_day) == date(2025, 2, 28)
    assert next_recurrence_date(
        "yearly",
        date(2027, 2, 28),
        leap_day,
    ) == date(2028, 2, 29)

from app.extensions import db
from app.transactions.category_service import CategoryService
from app.transactions.models import Category, Transaction


def test_create_category_persists_for_authenticated_user(
    database,
    app,
    authenticated_client,
):
    client, user = authenticated_client()

    response = client.post(
        "/transactions/categories",
        data={"name": "Pets", "category_type": "expense"},
        follow_redirects=False,
    )

    with app.app_context():
        category = Category.query.filter_by(
            user_id=user.id,
            name="Pets",
            category_type="expense",
        ).one_or_none()
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/transactions/categories")
    assert category is not None
    assert category.is_default is False


def test_category_names_are_unique_per_type_and_account(
    database,
    app,
    authenticated_client,
):
    client, user = authenticated_client()
    client.post(
        "/transactions/categories",
        data={"name": "Pets", "category_type": "expense"},
        follow_redirects=False,
    )

    duplicate_response = client.post(
        "/transactions/categories",
        data={"name": " pets ", "category_type": "expense"},
        follow_redirects=False,
    )
    income_response = client.post(
        "/transactions/categories",
        data={"name": "Pets", "category_type": "income"},
        follow_redirects=False,
    )

    with app.app_context():
        expense_count = Category.query.filter_by(
            user_id=user.id,
            name="Pets",
            category_type="expense",
        ).count()
        income_count = Category.query.filter_by(
            user_id=user.id,
            name="Pets",
            category_type="income",
        ).count()
    assert duplicate_response.status_code == 200
    assert "Ja existe uma categoria" in duplicate_response.get_data(as_text=True)
    assert income_response.status_code == 302
    assert expense_count == 1
    assert income_count == 1


def test_transaction_cannot_use_another_users_category(
    database,
    app,
    authenticated_client,
    create_user,
):
    client, _user = authenticated_client()
    other_user = create_user(name="Other", email="other@example.com")
    with app.app_context():
        CategoryService.create_category(other_user.id, "Private income", "income")

    response = client.post(
        "/transactions/create",
        data={
            "title": "Foreign category",
            "amount": "30",
            "category": "Private income",
            "payment_method": "PIX",
            "transaction_type": "income",
        },
        follow_redirects=False,
    )

    with app.app_context():
        count = Transaction.query.filter_by(title="Foreign category").count()
    assert response.status_code == 200
    assert "categoria valida" in response.get_data(as_text=True)
    assert count == 0


def test_category_in_use_cannot_be_deleted(
    database,
    app,
    authenticated_client,
    create_transaction,
):
    client, user = authenticated_client()
    client.post(
        "/transactions/categories",
        data={"name": "Pets", "category_type": "expense"},
        follow_redirects=False,
    )
    with app.app_context():
        category = Category.query.filter_by(
            user_id=user.id,
            name="Pets",
            category_type="expense",
        ).one()
    create_transaction(user=user, category="Pets", transaction_type="expense")

    response = client.post(
        f"/transactions/categories/{category.id}/delete",
        follow_redirects=False,
    )

    with app.app_context():
        existing = db.session.get(Category, category.id)
    assert response.status_code == 302
    assert existing is not None


def test_transaction_stores_canonical_category_name(
    database,
    app,
    authenticated_client,
):
    client, user = authenticated_client()
    with app.app_context():
        CategoryService.create_category(user.id, "Pets", "expense")

    response = client.post(
        "/transactions/create",
        data={
            "title": "Pet supplies",
            "amount": "30",
            "category": " pets ",
            "payment_method": "PIX",
            "transaction_type": "expense",
        },
        follow_redirects=False,
    )

    with app.app_context():
        transaction = Transaction.query.filter_by(title="Pet supplies").one()
    assert response.status_code == 302
    assert transaction.category == "Pets"

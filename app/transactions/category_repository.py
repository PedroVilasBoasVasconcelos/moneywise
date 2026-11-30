from app.extensions import db
from app.transactions.models import Category, Transaction


class CategoryRepository:
    @staticmethod
    def list_for_user(user_id: int | str) -> list[Category]:
        return (
            Category.query.filter_by(user_id=int(user_id))
            .order_by(Category.category_type, Category.name)
            .all()
        )

    @staticmethod
    def find_by_id(category_id: int, user_id: int | str) -> Category | None:
        return Category.query.filter_by(
            id=category_id,
            user_id=int(user_id),
        ).first()

    @staticmethod
    def names_used_by_transactions(user_id: int | str) -> list[tuple[str, str]]:
        return (
            db.session.query(Transaction.category, Transaction.transaction_type)
            .filter_by(user_id=int(user_id))
            .distinct()
            .all()
        )

    @staticmethod
    def count_transactions(category: Category) -> int:
        return Transaction.query.filter_by(
            user_id=category.user_id,
            category=category.name,
            transaction_type=category.category_type,
        ).count()

    @staticmethod
    def save() -> None:
        db.session.commit()

    @staticmethod
    def delete(category: Category) -> None:
        db.session.delete(category)
        db.session.commit()

from sqlalchemy.exc import SQLAlchemyError

from app.exceptions import NotFoundError, ValidationError
from app.extensions import db
from app.transactions.category_repository import CategoryRepository
from app.planning.models import CategoryBudget
from app.transactions.models import Category, RecurringTransaction
from app.users_authentication.models import User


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

CATEGORY_PALETTE = (
    "#8B76FF",
    "#FFD84D",
    "#53D6A0",
    "#55A9E8",
    "#FF7B88",
    "#F29B55",
)


class CategoryService:
    @staticmethod
    def defaults_for_user(
        user_id: int | str | None = None,
        user: User | None = None,
    ) -> list[Category]:
        if user is None and user_id is None:
            raise ValidationError("Usuario obrigatorio para criar categorias.")
        categories = []
        index = 0
        for category_type, names in DEFAULT_CATEGORIES.items():
            for name in names:
                category = Category(
                    name=name,
                    category_type=category_type,
                    color=CATEGORY_PALETTE[index % len(CATEGORY_PALETTE)],
                    is_default=True,
                )
                if user is not None:
                    category.user = user
                else:
                    category.user_id = int(user_id)
                categories.append(category)
                index += 1
        return categories

    @staticmethod
    def ensure_defaults(user_id: int | str) -> list[Category]:
        categories = CategoryRepository.list_for_user(user_id)
        existing = {
            (category.category_type, category.name.casefold())
            for category in categories
        }
        additions = []

        for category in CategoryService.defaults_for_user(user_id):
            key = (category.category_type, category.name.casefold())
            if key not in existing:
                additions.append(category)
                existing.add(key)

        for name, category_type in CategoryRepository.names_used_by_transactions(
            user_id
        ):
            if not name or category_type not in DEFAULT_CATEGORIES:
                continue
            key = (category_type, name.casefold())
            if key in existing:
                continue
            additions.append(
                Category(
                    user_id=int(user_id),
                    name=name,
                    category_type=category_type,
                    color=CATEGORY_PALETTE[len(existing) % len(CATEGORY_PALETTE)],
                    is_default=False,
                )
            )
            existing.add(key)

        if additions:
            db.session.add_all(additions)
            try:
                db.session.commit()
            except SQLAlchemyError as exc:
                db.session.rollback()
                raise ValidationError(
                    "Nao foi possivel carregar as categorias."
                ) from exc

        return CategoryRepository.list_for_user(user_id)

    @staticmethod
    def create_category(
        user_id: int | str,
        name: str,
        category_type: str,
    ) -> Category:
        name = (name or "").strip()
        if not name or len(name) > 40:
            raise ValidationError(
                "O nome da categoria deve ter entre 1 e 40 caracteres."
            )
        if category_type not in DEFAULT_CATEGORIES:
            raise ValidationError("Tipo de categoria invalido.")
        if any(
            category.category_type == category_type
            and category.name.casefold() == name.casefold()
            for category in CategoryRepository.list_for_user(user_id)
        ):
            raise ValidationError("Ja existe uma categoria com esse nome.")

        categories = CategoryRepository.list_for_user(user_id)
        category = Category(
            user_id=int(user_id),
            name=name,
            category_type=category_type,
            color=CATEGORY_PALETTE[len(categories) % len(CATEGORY_PALETTE)],
            is_default=False,
        )
        db.session.add(category)
        try:
            CategoryRepository.save()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel criar a categoria.") from exc
        return category

    @staticmethod
    def delete_category(category_id: int, user_id: int | str) -> None:
        category = CategoryRepository.find_by_id(category_id, user_id)
        if not category:
            raise NotFoundError("Categoria nao encontrada.")
        if category.is_default:
            raise ValidationError("As categorias padrao nao podem ser removidas.")
        if CategoryRepository.count_transactions(category):
            raise ValidationError(
                "Esta categoria possui transacoes e nao pode ser removida."
            )
        if CategoryBudget.query.filter_by(category_id=category.id).first():
            raise ValidationError(
                "Remova o orcamento desta categoria antes de exclui-la."
            )
        if RecurringTransaction.query.filter_by(category_id=category.id).first():
            raise ValidationError(
                "Remova as recorrencias desta categoria antes de exclui-la."
            )

        try:
            CategoryRepository.delete(category)
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel remover a categoria.") from exc

    @staticmethod
    def validate_for_transaction(
        user_id: int | str,
        name: str,
        category_type: str,
    ) -> str:
        category = next(
            (
                category
                for category in CategoryRepository.list_for_user(user_id)
                if category.category_type == category_type
                and category.name.casefold() == name.casefold()
            ),
            None,
        )
        if category is None:
            raise ValidationError(
                "Selecione uma categoria valida para este tipo de transacao."
            )
        return category.name

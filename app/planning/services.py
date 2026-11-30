from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from sqlalchemy import case, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

from app.exceptions import NotFoundError, ValidationError
from app.extensions import db
from app.planning.models import CategoryBudget, FinancialGoal, GoalContribution
from app.transactions.category_repository import CategoryRepository
from app.transactions.models import Category, RecurringTransaction, Transaction


WARNING_THRESHOLD = Decimal("0.80")
MAX_MONEY_AMOUNT = Decimal("99999999.99")


class PlanningService:
    @staticmethod
    def list_budgets(user_id: int | str, today: date | None = None) -> list[dict]:
        today = today or date.today()
        month_start = date(today.year, today.month, 1)

        categories = [
            category
            for category in CategoryRepository.list_for_user(user_id)
            if category.category_type == "expense"
        ]
        budgets = {
            budget.category_id: budget
            for budget in db.session.execute(
                select(CategoryBudget).where(
                    CategoryBudget.user_id == int(user_id)
                )
            ).scalars()
        }
        spent_by_category = dict(
            db.session.execute(
                select(Transaction.category, func.sum(Transaction.amount))
                .where(
                    Transaction.user_id == int(user_id),
                    Transaction.transaction_type == "expense",
                    Transaction.transaction_date >= month_start,
                    Transaction.transaction_date <= today,
                )
                .group_by(Transaction.category)
            ).all()
        )

        result = []
        for category in categories:
            budget = budgets.get(category.id)
            spent = Decimal(str(spent_by_category.get(category.name) or "0"))
            limit = Decimal(str(budget.monthly_limit)) if budget else None
            percent = float(spent / limit * 100) if limit else 0
            if limit and spent >= limit:
                status = "exceeded"
            elif limit and spent >= limit * WARNING_THRESHOLD:
                status = "warning"
            else:
                status = "ok"

            result.append(
                {
                    "category": category,
                    "budget": budget,
                    "spent": spent,
                    "limit": limit,
                    "percent": percent,
                    "progress": min(percent, 100),
                    "status": status,
                }
            )
        return result

    @staticmethod
    def save_budget(
        user_id: int | str,
        category_id: int,
        raw_limit: str,
    ) -> CategoryBudget:
        category = db.session.execute(
            select(Category).where(
                Category.id == category_id,
                Category.user_id == int(user_id),
                Category.category_type == "expense",
            )
        ).scalar_one_or_none()
        if category is None:
            raise NotFoundError("Categoria de despesa nao encontrada.")

        monthly_limit = PlanningService._parse_positive_amount(
            raw_limit,
            "Informe um limite mensal valido.",
        )
        budget = db.session.execute(
            select(CategoryBudget).where(
                CategoryBudget.user_id == int(user_id),
                CategoryBudget.category_id == category.id,
            )
        ).scalar_one_or_none()

        if budget is None:
            budget = CategoryBudget(
                user_id=int(user_id),
                category_id=category.id,
                monthly_limit=monthly_limit,
            )
            db.session.add(budget)
        else:
            budget.monthly_limit = monthly_limit

        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel salvar o orcamento.") from exc
        return budget

    @staticmethod
    def delete_budget(user_id: int | str, budget_id: int) -> None:
        budget = db.session.execute(
            select(CategoryBudget).where(
                CategoryBudget.id == budget_id,
                CategoryBudget.user_id == int(user_id),
            )
        ).scalar_one_or_none()
        if budget is None:
            raise NotFoundError("Orcamento nao encontrado.")
        db.session.delete(budget)
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel remover o orcamento.") from exc

    @staticmethod
    def create_goal(
        user_id: int | str,
        title: str,
        raw_target: str,
        raw_deadline: str = "",
    ) -> FinancialGoal:
        title = (title or "").strip()
        if not title or len(title) > 120:
            raise ValidationError("O nome da meta deve ter entre 1 e 120 caracteres.")
        target_amount = PlanningService._parse_positive_amount(
            raw_target,
            "Informe um valor alvo valido.",
        )
        deadline = PlanningService._parse_date(raw_deadline)
        goal = FinancialGoal(
            user_id=int(user_id),
            title=title,
            target_amount=target_amount,
            deadline=deadline,
        )
        db.session.add(goal)
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel criar a meta.") from exc
        return goal

    @staticmethod
    def list_goals(user_id: int | str) -> list[dict]:
        goals = db.session.execute(
            select(FinancialGoal)
            .options(selectinload(FinancialGoal.contributions))
            .where(FinancialGoal.user_id == int(user_id))
            .order_by(FinancialGoal.deadline.is_(None), FinancialGoal.deadline)
        ).scalars()
        result = []
        for goal in goals:
            contributions = sorted(
                goal.contributions,
                key=lambda item: (item.contribution_date, item.id),
                reverse=True,
            )
            current_amount = sum(
                (
                    item.amount
                    if item.contribution_type == "deposit"
                    else -item.amount
                    for item in contributions
                ),
                Decimal("0"),
            )
            percent = float(current_amount / goal.target_amount * 100)
            result.append(
                {
                    "goal": goal,
                    "contributions": contributions,
                    "current_amount": current_amount,
                    "percent": percent,
                    "progress": min(percent, 100),
                    "complete": current_amount >= goal.target_amount,
                }
            )
        return result

    @staticmethod
    def add_goal_contribution(
        user_id: int | str,
        goal_id: int,
        raw_amount: str,
        contribution_type: str,
        raw_date: str,
        note: str,
    ) -> GoalContribution:
        if contribution_type not in {"deposit", "withdrawal"}:
            raise ValidationError("Tipo de movimentacao da meta invalido.")
        goal = db.session.execute(
            select(FinancialGoal)
            .where(
                FinancialGoal.id == goal_id,
                FinancialGoal.user_id == int(user_id),
            )
            .with_for_update()
        ).scalar_one_or_none()
        if goal is None:
            raise NotFoundError("Meta nao encontrada.")

        amount = PlanningService._parse_positive_amount(
            raw_amount,
            "Informe um valor de movimentacao valido.",
        )
        contribution_date = PlanningService._parse_date(raw_date) or date.today()
        if contribution_date > date.today():
            raise ValidationError("A data da movimentacao nao pode ser futura.")
        note = (note or "").strip()
        if len(note) > 255:
            raise ValidationError("A observacao deve ter no maximo 255 caracteres.")

        if contribution_type == "withdrawal":
            current_amount = db.session.scalar(
                select(
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    GoalContribution.contribution_type == "deposit",
                                    GoalContribution.amount,
                                ),
                                else_=-GoalContribution.amount,
                            )
                        ),
                        0,
                    )
                ).where(GoalContribution.goal_id == goal.id)
            )
            if amount > Decimal(str(current_amount or "0")):
                raise ValidationError(
                    "A retirada nao pode ser maior que o valor guardado na meta."
                )

        contribution = GoalContribution(
            goal_id=goal.id,
            amount=amount,
            contribution_type=contribution_type,
            contribution_date=contribution_date,
            note=note,
        )
        db.session.add(contribution)
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel registrar a movimentacao.") from exc
        return contribution

    @staticmethod
    def delete_goal(user_id: int | str, goal_id: int) -> None:
        goal = db.session.execute(
            select(FinancialGoal)
            .options(selectinload(FinancialGoal.contributions))
            .where(
                FinancialGoal.id == goal_id,
                FinancialGoal.user_id == int(user_id),
            )
        ).scalar_one_or_none()
        if goal is None:
            raise NotFoundError("Meta nao encontrada.")
        db.session.delete(goal)
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel remover a meta.") from exc

    @staticmethod
    def list_recurring_transactions(user_id: int | str) -> list:
        return list(
            db.session.execute(
                select(RecurringTransaction)
                .where(RecurringTransaction.user_id == int(user_id))
                .order_by(
                    RecurringTransaction.is_active.desc(),
                    RecurringTransaction.next_occurrence,
                )
            ).scalars()
        )

    @staticmethod
    def toggle_recurring_transaction(
        user_id: int | str,
        recurring_id: int,
    ) -> None:
        schedule = db.session.execute(
            select(RecurringTransaction).where(
                RecurringTransaction.id == recurring_id,
                RecurringTransaction.user_id == int(user_id),
            )
        ).scalar_one_or_none()
        if schedule is None:
            raise NotFoundError("Recorrencia nao encontrada.")

        if not schedule.is_active:
            today = date.today()
            while schedule.next_occurrence < today:
                schedule.next_occurrence = next_recurrence_date(
                    schedule.frequency,
                    schedule.next_occurrence,
                    schedule.start_date,
                )
            if schedule.end_date and schedule.next_occurrence > schedule.end_date:
                schedule.is_active = False
            else:
                schedule.is_active = True
        else:
            schedule.is_active = False
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel atualizar a recorrencia.") from exc

    @staticmethod
    def delete_recurring_transaction(
        user_id: int | str,
        recurring_id: int,
    ) -> None:
        schedule = db.session.execute(
            select(RecurringTransaction).where(
                RecurringTransaction.id == recurring_id,
                RecurringTransaction.user_id == int(user_id),
            )
        ).scalar_one_or_none()
        if schedule is None:
            raise NotFoundError("Recorrencia nao encontrada.")

        db.session.query(Transaction).filter_by(
            user_id=int(user_id),
            recurring_schedule_id=schedule.id,
        ).update(
            {Transaction.recurring_schedule_id: None},
            synchronize_session=False,
        )
        db.session.delete(schedule)
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError("Nao foi possivel remover a recorrencia.") from exc

    @staticmethod
    def _parse_positive_amount(raw_amount: str, message: str) -> Decimal:
        try:
            amount = Decimal(str(raw_amount).strip().replace(",", "."))
        except (InvalidOperation, TypeError) as exc:
            raise ValidationError(message) from exc
        if (
            not amount.is_finite()
            or amount <= 0
            or amount > MAX_MONEY_AMOUNT
            or amount.as_tuple().exponent < -2
        ):
            raise ValidationError(message)
        return amount

    @staticmethod
    def _parse_date(raw_date: str | None) -> date | None:
        if not raw_date:
            return None
        try:
            return date.fromisoformat(raw_date)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Data invalida.") from exc


def next_recurrence_date(
    frequency: str,
    current: date,
    start_date: date,
) -> date:
    if frequency == "weekly":
        return current + timedelta(days=7)
    if frequency == "monthly":
        month_index = current.year * 12 + current.month
        year, month_offset = divmod(month_index, 12)
        month = month_offset + 1
        day = min(start_date.day, monthrange(year, month)[1])
        return date(year, month, day)
    if frequency == "yearly":
        year = current.year + 1
        day = min(start_date.day, monthrange(year, start_date.month)[1])
        return date(year, start_date.month, day)
    raise ValidationError("Frequencia recorrente invalida.")

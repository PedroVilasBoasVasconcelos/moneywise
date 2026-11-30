from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.exceptions import ValidationError
from app.extensions import db
from app.transactions.category_repository import CategoryRepository
from app.transactions.models import RecurringTransaction, Transaction
from app.transactions.services import TransactionService
from app.planning.services import next_recurrence_date


FREQUENCIES = {"weekly", "monthly", "yearly"}
MAX_OCCURRENCES_PER_SCHEDULE = 100


class RecurringTransactionService:
    @staticmethod
    def create_schedule(
        user_id: int | str,
        transaction_data: dict,
        frequency: str,
        raw_end_date: str | None,
    ) -> RecurringTransaction:
        if transaction_data["is_recurring"]:
            raise ValidationError(
                "Parcelamento e repeticao automatica nao podem ser usados juntos."
            )
        if frequency not in FREQUENCIES:
            raise ValidationError("Selecione uma frequencia valida.")
        start_date = transaction_data["transaction_date"]
        if start_date is None:
            raise ValidationError("Informe a data do primeiro lancamento.")
        if transaction_data["amount"] <= 0:
            raise ValidationError("O valor recorrente deve ser maior que zero.")

        end_date = TransactionService._parse_date(raw_end_date)
        if end_date and end_date < start_date:
            raise ValidationError(
                "A data final deve ser igual ou posterior ao primeiro lancamento."
            )

        category = next(
            (
                category
                for category in CategoryRepository.list_for_user(user_id)
                if category.category_type == transaction_data["transaction_type"]
                and category.name == transaction_data["category"]
            ),
            None,
        )
        if category is None:
            raise ValidationError("Selecione uma categoria valida.")

        schedule = RecurringTransaction(
            user_id=int(user_id),
            category_id=category.id,
            title=transaction_data["title"],
            amount=transaction_data["amount"],
            payment_method=transaction_data["payment_method"],
            description=transaction_data["description"],
            transaction_type=transaction_data["transaction_type"],
            frequency=frequency,
            start_date=start_date,
            next_occurrence=start_date,
            end_date=end_date,
            is_active=True,
        )
        db.session.add(schedule)
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError(
                "Nao foi possivel configurar a transacao recorrente."
            ) from exc
        return schedule

    @staticmethod
    def generate_due(user_id: int | str, today: date | None = None) -> int:
        today = today or date.today()
        schedules = list(
            db.session.execute(
                select(RecurringTransaction)
                .where(
                    RecurringTransaction.user_id == int(user_id),
                    RecurringTransaction.is_active.is_(True),
                )
                .order_by(RecurringTransaction.id)
                .with_for_update()
            ).scalars()
        )
        created_count = 0
        for schedule in schedules:
            occurrences = 0
            while (
                schedule.next_occurrence <= today
                and (
                    schedule.end_date is None
                    or schedule.next_occurrence <= schedule.end_date
                )
                and occurrences < MAX_OCCURRENCES_PER_SCHEDULE
            ):
                db.session.add(
                    Transaction(
                        user_id=schedule.user_id,
                        title=schedule.title,
                        amount=Decimal(str(schedule.amount)),
                        category=schedule.category.name,
                        payment_method=schedule.payment_method,
                        description=schedule.description,
                        transaction_date=schedule.next_occurrence,
                        transaction_type=schedule.transaction_type,
                        is_recurring=False,
                        recurring_schedule_id=schedule.id,
                    )
                )
                schedule.next_occurrence = next_recurrence_date(
                    schedule.frequency,
                    schedule.next_occurrence,
                    schedule.start_date,
                )
                created_count += 1
                occurrences += 1

            if schedule.end_date and schedule.next_occurrence > schedule.end_date:
                schedule.is_active = False

        if created_count or schedules:
            try:
                db.session.commit()
            except SQLAlchemyError as exc:
                db.session.rollback()
                raise ValidationError(
                    "Nao foi possivel gerar os lancamentos recorrentes."
                ) from exc
        return created_count

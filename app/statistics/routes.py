from flask import Blueprint, current_app, flash, redirect, render_template, url_for
from flask_jwt_extended import get_jwt_identity

from app.statistics.services import StatisticsService
from app.transactions.category_service import CategoryService
from app.transactions.recurrence_service import RecurringTransactionService
from app.users_authentication.decorators import jwt_page_required


statistics = Blueprint(
    "statistics",
    __name__,
    url_prefix="/statistics",
    static_folder="static",
    template_folder="templates",
)


@statistics.route("/", methods=["GET"])
@jwt_page_required
def statistics_page():
    try:
        user_id = get_jwt_identity()
        RecurringTransactionService.generate_due(user_id)
        categories = CategoryService.ensure_defaults(user_id)
        dashboard = StatisticsService.dashboard(user_id)
        return render_template(
            "statistics.html",
            **dashboard,
            category_colors={
                category.name: category.color for category in categories
            },
        )
    except Exception:
        current_app.logger.exception("Failed to load statistics")
        flash("Erro ao carregar estatísticas.", category="error")
        return redirect(url_for("transactions.transactions_page"))

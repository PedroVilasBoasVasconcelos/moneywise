from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_jwt_extended import get_jwt_identity

from app.exceptions import AppError
from app.planning.services import PlanningService, WARNING_THRESHOLD
from app.transactions.category_service import CategoryService
from app.transactions.recurrence_service import RecurringTransactionService
from app.users_authentication.decorators import jwt_page_required


planning = Blueprint(
    "planning",
    __name__,
    url_prefix="/planning",
    static_folder="static",
    template_folder="templates",
)


@planning.route("/", methods=["GET"])
@jwt_page_required
def planning_page():
    user_id = get_jwt_identity()
    today = date.today()
    CategoryService.ensure_defaults(user_id)
    RecurringTransactionService.generate_due(user_id, today)
    month_names = (
        "janeiro",
        "fevereiro",
        "marco",
        "abril",
        "maio",
        "junho",
        "julho",
        "agosto",
        "setembro",
        "outubro",
        "novembro",
        "dezembro",
    )
    return render_template(
        "planning.html",
        budgets=PlanningService.list_budgets(user_id, today),
        goals=PlanningService.list_goals(user_id),
        recurring_transactions=PlanningService.list_recurring_transactions(user_id),
        today=today.isoformat(),
        month_label=f"{month_names[today.month - 1]} de {today.year}",
        warning_percent=int(WARNING_THRESHOLD * 100),
    )


@planning.route("/budgets/<int:category_id>", methods=["POST"])
@jwt_page_required
def save_budget(category_id: int):
    user_id = get_jwt_identity()
    try:
        PlanningService.save_budget(
            user_id,
            category_id,
            request.form.get("monthly_limit", ""),
        )
        flash("Orcamento mensal salvo.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")
    return redirect(url_for("planning.planning_page"))


@planning.route("/budgets/<int:budget_id>/delete", methods=["POST"])
@jwt_page_required
def delete_budget(budget_id: int):
    user_id = get_jwt_identity()
    try:
        PlanningService.delete_budget(user_id, budget_id)
        flash("Orcamento removido.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")
    return redirect(url_for("planning.planning_page"))


@planning.route("/goals", methods=["POST"])
@jwt_page_required
def create_goal():
    user_id = get_jwt_identity()
    try:
        PlanningService.create_goal(
            user_id,
            request.form.get("title", ""),
            request.form.get("target_amount", ""),
            request.form.get("deadline", ""),
        )
        flash("Meta criada.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")
    return redirect(url_for("planning.planning_page"))


@planning.route("/goals/<int:goal_id>/contributions", methods=["POST"])
@jwt_page_required
def add_goal_contribution(goal_id: int):
    user_id = get_jwt_identity()
    try:
        PlanningService.add_goal_contribution(
            user_id,
            goal_id,
            request.form.get("amount", ""),
            request.form.get("contribution_type", ""),
            request.form.get("contribution_date", ""),
            request.form.get("note", ""),
        )
        flash("Movimentacao registrada na meta.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")
    return redirect(url_for("planning.planning_page"))


@planning.route("/goals/<int:goal_id>/delete", methods=["POST"])
@jwt_page_required
def delete_goal(goal_id: int):
    user_id = get_jwt_identity()
    try:
        PlanningService.delete_goal(user_id, goal_id)
        flash("Meta removida.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")
    return redirect(url_for("planning.planning_page"))


@planning.route("/recurring/<int:recurring_id>/toggle", methods=["POST"])
@jwt_page_required
def toggle_recurring(recurring_id: int):
    user_id = get_jwt_identity()
    try:
        PlanningService.toggle_recurring_transaction(user_id, recurring_id)
        flash("Status da recorrencia atualizado.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")
    return redirect(url_for("planning.planning_page"))


@planning.route("/recurring/<int:recurring_id>/delete", methods=["POST"])
@jwt_page_required
def delete_recurring(recurring_id: int):
    user_id = get_jwt_identity()
    try:
        PlanningService.delete_recurring_transaction(user_id, recurring_id)
        flash("Recorrencia removida. Os lancamentos existentes foram mantidos.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")
    return redirect(url_for("planning.planning_page"))

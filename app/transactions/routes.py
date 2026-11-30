from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_jwt_extended import get_jwt_identity

from app.exceptions import AppError
from app.transactions.category_service import CategoryService
from app.transactions.recurrence_service import RecurringTransactionService
from app.transactions.services import TransactionService
from app.users_authentication.decorators import jwt_page_required
from app.users_authentication.services.user_service import UserService


transactions = Blueprint(
    "transactions",
    __name__,
    url_prefix="/transactions",
    static_folder="static",
    template_folder="templates",
)


@transactions.route("/", methods=["GET"])
@jwt_page_required
def transactions_page():
    user_id = get_jwt_identity()
    RecurringTransactionService.generate_due(user_id)
    user = UserService.get_user(user_id)
    categories = CategoryService.ensure_defaults(user_id)
    filters = TransactionService.build_filters(request.args)
    transactions_list = TransactionService.list_transactions(filters, user_id)

    return render_template(
        "transactions_list_page.html",
        user=user,
        transactions=transactions_list,
        transactions_filters=filters,
        categories=categories,
        category_colors={
            (category.category_type, category.name): category.color
            for category in categories
        },
    )


@transactions.route("/create", methods=["GET", "POST"])
@jwt_page_required
def transaction_create_page():
    user_id = get_jwt_identity()
    categories = CategoryService.ensure_defaults(user_id)

    if request.method == "POST":
        try:
            TransactionService.create_transaction(request.form, user_id)
            if request.form.get("repeat_automatically") in {
                "on",
                "true",
                "True",
                "1",
            }:
                flash(
                    "Transacao recorrente configurada com sucesso.",
                    category="success",
                )
            else:
                flash("Criada com sucesso.", category="success")
            return redirect(url_for("transactions.transactions_page"))
        except AppError as exc:
            flash(exc.message, category="error")

    return render_template(
        "transaction_form_page.html",
        transaction=None,
        categories=categories,
    )


@transactions.route("/edit/<int:transaction_id>", methods=["GET", "POST"])
@jwt_page_required
def transaction_edit_page(transaction_id):
    user_id = get_jwt_identity()
    categories = CategoryService.ensure_defaults(user_id)

    if request.method == "POST":
        try:
            TransactionService.update_transaction(
                transaction_id,
                request.form,
                user_id,
            )
            flash("Editada com sucesso.", category="success")
            return redirect(url_for("transactions.transactions_page"))
        except AppError as exc:
            flash(exc.message, category="error")

    transaction = TransactionService.get_transaction(transaction_id, user_id)
    return render_template(
        "transaction_form_page.html",
        transaction=transaction,
        categories=categories,
    )


@transactions.route("/categories", methods=["GET", "POST"])
@jwt_page_required
def categories_page():
    user_id = get_jwt_identity()
    categories = CategoryService.ensure_defaults(user_id)

    if request.method == "POST":
        try:
            CategoryService.create_category(
                user_id,
                request.form.get("name", ""),
                request.form.get("category_type", ""),
            )
            flash("Categoria criada com sucesso.", category="success")
            return redirect(url_for("transactions.categories_page"))
        except AppError as exc:
            flash(exc.message, category="error")

    categories = CategoryService.ensure_defaults(user_id)
    return render_template(
        "categories_page.html",
        expense_categories=[
            category
            for category in categories
            if category.category_type == "expense"
        ],
        income_categories=[
            category
            for category in categories
            if category.category_type == "income"
        ],
        new_name=request.form.get("name", "") if request.method == "POST" else "",
        selected_type=(
            request.form.get("category_type", "expense")
            if request.method == "POST"
            else "expense"
        ),
    )


@transactions.route("/categories/<int:category_id>/delete", methods=["POST"])
@jwt_page_required
def category_delete(category_id):
    user_id = get_jwt_identity()
    try:
        CategoryService.delete_category(category_id, user_id)
        flash("Categoria removida.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")
    return redirect(url_for("transactions.categories_page"))


@transactions.route("/delete/<int:transaction_id>", methods=["POST"])
@jwt_page_required
def transaction_delete(transaction_id):
    user_id = get_jwt_identity()
    try:
        TransactionService.delete_transaction(transaction_id, user_id)
        flash("Transacao deletada com sucesso.", category="success")
    except AppError as exc:
        flash(exc.message, category="error")

    return redirect(url_for("transactions.transactions_page"))

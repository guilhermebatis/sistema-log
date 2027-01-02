from flask import Blueprint, request, url_for, redirect, render_template, session
from flask_login import current_user

from service.chat_layer import answer_question,identify
from flask_login import login_required


chat_bp = Blueprint('chat', __name__, url_prefix='/chat')


OPTIONS = {
    "receivable": "A receber no mês",
    "overdue_payment": "Pagamentos vencidos",
    "due_payment_7days": "Vencem em 7 dias",
}


@chat_bp.route('/', methods=["GET", "POST"])
@login_required
def index():
    key = f"chat_{current_user.id}"
    history = session.get(key, [])

    if request.method == "POST":
        text = request.form.get("message", "").strip()[:200]
        question = request.form.get("question") or identify(text)

        history += [
            {"author": "user", "text": text or OPTIONS.get(question, "?")},
            {"author": "bot", "text": answer_question(question, current_user, text)},
        ]
        session[key] = history[-10:]
        return redirect(url_for("chat.index"))

    return render_template("chat/index.html", history=history, options=OPTIONS)
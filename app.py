"""Веб-интерфейс ипотечного калькулятора (Flask)."""

import os

from flask import Flask, jsonify, render_template, request

from mortgage import MortgageCalculator, __version__

app = Flask(__name__)

DEFAULTS = {
    "price": 6_000_000,
    "down": 1_200_000,
    "rate": 16.0,
    "years": 20,
    "ptype": MortgageCalculator.ANNUITY,
}


def _parse_form(form):
    return {
        "price": float(form.get("price", DEFAULTS["price"])),
        "down": float(form.get("down", DEFAULTS["down"])),
        "rate": float(form.get("rate", DEFAULTS["rate"])),
        "years": int(form.get("years", DEFAULTS["years"])),
        "ptype": form.get("ptype", DEFAULTS["ptype"]),
    }


@app.route("/", methods=["GET", "POST"])
def index():
    values, result, error = dict(DEFAULTS), None, None
    if request.method == "POST":
        try:
            values = _parse_form(request.form)
            calc = MortgageCalculator(values["price"], values["down"],
                                      values["rate"], values["years"])
            result = calc.calculate(values["ptype"])
        except ValueError as exc:
            error = str(exc)
    return render_template("index.html", values=values, result=result,
                           error=error, version=__version__)


@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    data = request.get_json(silent=True) or {}
    try:
        values = _parse_form(data)
        calc = MortgageCalculator(values["price"], values["down"],
                                  values["rate"], values["years"])
        res = calc.calculate(values["ptype"])
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({
        "loan_amount": res.loan_amount,
        "monthly_payment_first": res.monthly_payment_first,
        "monthly_payment_last": res.monthly_payment_last,
        "total_paid": res.total_paid,
        "overpayment": res.overpayment,
    })


@app.route("/health")
def health():
    return jsonify({"status": "ok", "version": __version__})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))

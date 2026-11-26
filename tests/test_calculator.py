"""Модульные тесты бизнес-логики ипотечного калькулятора."""

import pytest

from mortgage import MortgageCalculator


@pytest.fixture
def calc():
    # 3 000 000 − 600 000 = 2 400 000 в кредит, 12% годовых, 10 лет
    return MortgageCalculator(3_000_000, 600_000, 12, 10)


# ---------------------------- базовые величины ---------------------------- #
def test_loan_amount(calc):
    assert calc.loan_amount == 2_400_000


def test_months_and_monthly_rate(calc):
    assert calc.months == 120
    assert calc.monthly_rate == pytest.approx(0.01)


# ---------------------------- аннуитет ------------------------------------ #
def test_annuity_payment_known_value(calc):
    # Эталон: 2 400 000 · 0.01·1.01^120 / (1.01^120 − 1) ≈ 34 433.03
    assert calc.annuity_payment() == pytest.approx(34_433.03, abs=0.01)


def test_annuity_payments_are_equal(calc):
    schedule = calc.calculate(MortgageCalculator.ANNUITY).schedule
    first = schedule[0].payment
    assert all(p.payment == pytest.approx(first, abs=0.01) for p in schedule)


def test_annuity_loan_fully_repaid(calc):
    res = calc.calculate(MortgageCalculator.ANNUITY)
    assert res.schedule[-1].balance == pytest.approx(0, abs=0.01)
    assert sum(p.principal for p in res.schedule) == pytest.approx(
        calc.loan_amount, abs=0.01)


def test_annuity_overpayment(calc):
    res = calc.calculate()
    assert res.overpayment == pytest.approx(
        res.total_paid - calc.loan_amount, abs=0.01)
    assert res.overpayment > 0


def test_zero_rate_means_no_overpayment():
    calc = MortgageCalculator(1_200_000, 0, 0, 1)
    res = calc.calculate()
    assert res.monthly_payment_first == pytest.approx(100_000)
    assert res.overpayment == pytest.approx(0)


# ---------------------------- дифференцированный -------------------------- #
def test_differentiated_payments_decrease(calc):
    schedule = calc.calculate(MortgageCalculator.DIFFERENTIATED).schedule
    payments = [p.payment for p in schedule]
    assert payments == sorted(payments, reverse=True)


def test_differentiated_first_payment(calc):
    res = calc.calculate(MortgageCalculator.DIFFERENTIATED)
    # 2 400 000 / 120 + 2 400 000 · 0.01 = 20 000 + 24 000
    assert res.monthly_payment_first == pytest.approx(44_000)


def test_differentiated_cheaper_than_annuity(calc):
    ann = calc.calculate(MortgageCalculator.ANNUITY)
    diff = calc.calculate(MortgageCalculator.DIFFERENTIATED)
    assert diff.overpayment < ann.overpayment


def test_interest_plus_principal_equals_payment(calc):
    for ptype in (MortgageCalculator.ANNUITY, MortgageCalculator.DIFFERENTIATED):
        for p in calc.calculate(ptype).schedule:
            assert p.principal + p.interest == pytest.approx(p.payment)


# ---------------------------- валидация ----------------------------------- #
@pytest.mark.parametrize("price, down, rate, years", [
    (0, 0, 10, 10),              # нулевая стоимость
    (-1, 0, 10, 10),             # отрицательная стоимость
    (1_000_000, -1, 10, 10),     # отрицательный взнос
    (1_000_000, 1_000_000, 10, 10),  # взнос = стоимости
    (1_000_000, 0, -5, 10),      # отрицательная ставка
    (1_000_000, 0, 150, 10),     # ставка > 100%
    (1_000_000, 0, 10, 0),       # нулевой срок
    (1_000_000, 0, 10, 51),      # срок > 50 лет
])
def test_invalid_input_raises(price, down, rate, years):
    with pytest.raises(ValueError):
        MortgageCalculator(price, down, rate, years)


def test_unknown_payment_type(calc):
    with pytest.raises(ValueError):
        calc.calculate("weekly")

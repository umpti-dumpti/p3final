"""Бизнес-логика ипотечного калькулятора (ООП).

Поддерживаются два типа платежей:
    * аннуитетный — равные ежемесячные платежи;
    * дифференцированный — равная часть основного долга + проценты на остаток.
"""

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Payment:
    """Один платёж в графике погашения."""

    month: int
    payment: float
    principal: float
    interest: float
    balance: float


@dataclass(frozen=True)
class MortgageResult:
    """Итог расчёта ипотеки."""

    loan_amount: float
    monthly_payment_first: float
    monthly_payment_last: float
    total_paid: float
    overpayment: float
    schedule: List[Payment]


class MortgageCalculator:
    """Калькулятор ипотеки.

    :param property_price: стоимость недвижимости, руб.
    :param down_payment: первоначальный взнос, руб.
    :param annual_rate: годовая процентная ставка, % (например, 12.5)
    :param years: срок кредита в годах
    """

    ANNUITY = "annuity"
    DIFFERENTIATED = "differentiated"

    def __init__(self, property_price: float, down_payment: float,
                 annual_rate: float, years: int) -> None:
        self._validate(property_price, down_payment, annual_rate, years)
        self.property_price = float(property_price)
        self.down_payment = float(down_payment)
        self.annual_rate = float(annual_rate)
        self.years = int(years)

    # ------------------------------------------------------------------ #
    # Валидация
    # ------------------------------------------------------------------ #
    @staticmethod
    def _validate(property_price, down_payment, annual_rate, years) -> None:
        if property_price <= 0:
            raise ValueError("Стоимость недвижимости должна быть больше 0")
        if down_payment < 0:
            raise ValueError("Первоначальный взнос не может быть отрицательным")
        if down_payment >= property_price:
            raise ValueError(
                "Первоначальный взнос должен быть меньше стоимости недвижимости"
            )
        if annual_rate < 0:
            raise ValueError("Процентная ставка не может быть отрицательной")
        if annual_rate > 100:
            raise ValueError("Процентная ставка не может превышать 100%")
        if years <= 0 or years > 50:
            raise ValueError("Срок кредита должен быть от 1 до 50 лет")
        if int(years) != years:
            raise ValueError("Срок кредита должен быть целым числом лет")

    # ------------------------------------------------------------------ #
    # Свойства
    # ------------------------------------------------------------------ #
    @property
    def loan_amount(self) -> float:
        """Сумма кредита = стоимость − первоначальный взнос."""
        return self.property_price - self.down_payment

    @property
    def months(self) -> int:
        return self.years * 12

    @property
    def monthly_rate(self) -> float:
        return self.annual_rate / 100 / 10

    # ------------------------------------------------------------------ #
    # Расчёты
    # ------------------------------------------------------------------ #
    def annuity_payment(self) -> float:
        """Размер ежемесячного аннуитетного платежа."""
        p, r, n = self.loan_amount, self.monthly_rate, self.months
        if r == 0:
            return p / n
        return p * r * (1 + r) ** n / ((1 + r) ** n - 1)

    def _annuity_schedule(self) -> List[Payment]:
        payment = self.annuity_payment()
        balance = self.loan_amount
        schedule = []
        for month in range(1, self.months + 1):
            interest = balance * self.monthly_rate
            principal = payment - interest
            if month == self.months:  # последний платёж закрывает остаток
                principal = balance
                payment = principal + interest
            balance -= principal
            schedule.append(Payment(month, payment, principal, interest,
                                    max(balance, 0.0)))
        return schedule

    def _differentiated_schedule(self) -> List[Payment]:
        principal = self.loan_amount / self.months
        balance = self.loan_amount
        schedule = []
        for month in range(1, self.months + 1):
            interest = balance * self.monthly_rate
            balance -= principal
            schedule.append(Payment(month, principal + interest, principal,
                                    interest, max(balance, 0.0)))
        return schedule

    def calculate(self, payment_type: str = ANNUITY) -> MortgageResult:
        """Полный расчёт с графиком платежей."""
        if payment_type == self.ANNUITY:
            schedule = self._annuity_schedule()
        elif payment_type == self.DIFFERENTIATED:
            schedule = self._differentiated_schedule()
        else:
            raise ValueError(f"Неизвестный тип платежа: {payment_type}")

        total_paid = sum(p.payment for p in schedule)
        return MortgageResult(
            loan_amount=round(self.loan_amount, 2),
            monthly_payment_first=round(schedule[0].payment, 2),
            monthly_payment_last=round(schedule[-1].payment, 2),
            total_paid=round(total_paid, 2),
            overpayment=round(total_paid - self.loan_amount, 2),
            schedule=schedule,
        )

import numpy as np


class FinancialTwin:

    def __init__(
        self,
        category_spend
    ):
        """
        category_spend example:

        {
            "Food": 6000,
            "Shopping": 5000,
            "Transport": 3000,
            "Entertainment": 2000
        }
        """

        self.original = category_spend.copy()

    def simulate_reduction(
        self,
        category,
        reduction_percent
    ):

        updated = self.original.copy()

        current = updated.get(
            category,
            0
        )

        savings = (
            current *
            reduction_percent /
            100
        )

        updated[category] = (
            current -
            savings
        )

        return {
            "updated_spend": updated,
            "monthly_savings": savings
        }

    def future_value(
        self,
        monthly_investment,
        years=10,
        annual_return=0.12
    ):

        r = annual_return / 12

        n = years * 12

        fv = (
            monthly_investment *
            (
                ((1 + r) ** n - 1)
                / r
            )
        )

        return round(fv)

    def wealth_projection(
        self,
        category,
        reduction_percent,
        years=10
    ):

        result = self.simulate_reduction(
            category,
            reduction_percent
        )

        monthly_savings = (
            result["monthly_savings"]
        )

        wealth_created = (
            self.future_value(
                monthly_savings,
                years
            )
        )

        return {
            "monthly_savings":
                round(monthly_savings),
            "wealth_created":
                wealth_created,
            "updated_spend":
                result["updated_spend"]
        }
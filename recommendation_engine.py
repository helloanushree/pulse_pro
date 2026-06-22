from wealth_engine import future_value

def generate_advice(
    category_df
):

    top=category_df.sort_values(
        "spend",
        ascending=False
    ).iloc[0]

    monthly=top["spend"]

    wealth=future_value(
        monthly,
        10
    )

    return f"""
    Biggest Wealth Leak:

    {top['category']}

    Monthly Spend:
    ₹{monthly:,.0f}

    If redirected to SIP @12% CAGR

    Wealth after 10 years:

    ₹{wealth:,.0f}

    Action:
    Reduce spending by 20%.
    Invest savings monthly.
    """
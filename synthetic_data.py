import pandas as pd
import random
import uuid

MERCHANTS = {
    "Food":[
        "Swiggy",
        "Zomato",
        "Starbucks",
        "Dominos"
    ],

    "Shopping":[
        "Amazon",
        "Flipkart",
        "Myntra"
    ],

    "Entertainment":[
        "Netflix",
        "Spotify",
        "BookMyShow"
    ],

    "Transport":[
        "Uber",
        "Ola",
        "Metro"
    ]
}


def generate_data(n=1000):

    rows=[]

    for _ in range(n):

        category=random.choice(
            list(MERCHANTS.keys())
        )

        merchant=random.choice(
            MERCHANTS[category]
        )

        rows.append({
            "customer_id":"U1",
            "tx_id":str(uuid.uuid4()),
            "merchant":merchant,
            "category":category,
            "amount":random.randint(100,5000)
        })

    return pd.DataFrame(rows)
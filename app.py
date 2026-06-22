
import streamlit as st
import pandas as pd
import plotly.express as px
import networkx as nx
import random
import uuid
from neo4j import GraphDatabase

st.set_page_config(page_title="WealthGraph AI", layout="wide")

URI = "bolt://32.197.50.98:7687"
USER = "neo4j"
PASSWORD = "drainers-mover-solder"

@st.cache_resource
def get_driver():
    return GraphDatabase.driver(URI, auth=(USER, PASSWORD))

MERCHANTS = {
    "Food":["Swiggy","Zomato","Starbucks","Dominos"],
    "Shopping":["Amazon","Flipkart","Myntra"],
    "Entertainment":["Netflix","Spotify","BookMyShow"],
    "Transport":["Uber","Ola","Metro"]
}

def generate_data(n=300):
    rows=[]
    for _ in range(n):
        cat=random.choice(list(MERCHANTS.keys()))
        rows.append({
            "customer_id":"U1",
            "tx_id":str(uuid.uuid4()),
            "merchant":random.choice(MERCHANTS[cat]),
            "category":cat,
            "amount":random.randint(100,5000)
        })
    return pd.DataFrame(rows)

def load_graph(df):
    driver=get_driver()
    with driver.session() as s:
        s.run("MATCH (n) DETACH DELETE n")
        q="""
        MERGE (u:User{id:$uid})
        MERGE (m:Merchant{name:$merchant})
        MERGE (c:Category{name:$category})
        CREATE (t:Transaction{id:$txid,amount:$amount})
        MERGE (u)-[:MADE]->(t)
        MERGE (t)-[:AT]->(m)
        MERGE (m)-[:BELONGS_TO]->(c)
        """
        for _,r in df.iterrows():
            s.run(q,
                  uid=r.customer_id,
                  merchant=r.merchant,
                  category=r.category,
                  txid=r.tx_id,
                  amount=float(r.amount))

def category_spend():
    q="""
    MATCH (t:Transaction)-[:AT]->(:Merchant)-[:BELONGS_TO]->(c)
    RETURN c.name as category,SUM(t.amount) as spend
    ORDER BY spend DESC
    """
    with get_driver().session() as s:
        return pd.DataFrame([x.data() for x in s.run(q)])

def top_merchants():
    q="""
    MATCH (t:Transaction)-[:AT]->(m)
    RETURN m.name as merchant,SUM(t.amount) as spend
    ORDER BY spend DESC LIMIT 10
    """
    with get_driver().session() as s:
        return pd.DataFrame([x.data() for x in s.run(q)])

def graph_edges():
    q="""
    MATCH (u)-[:MADE]->(t)-[:AT]->(m)
    RETURN u.id as user,t.id as tx,m.name as merchant LIMIT 200
    """
    with get_driver().session() as s:
        return [x.data() for x in s.run(q)]

def financial_future(monthly, years=10, rate=0.12):
    r=rate/12
    n=years*12
    return round(monthly*(((1+r)**n)-1)/r)

st.title("💎 WealthGraph AI")
st.caption("Graph-Powered Personal Wealth Coach")

c1,c2=st.columns(2)

with c1:
    if st.button("Generate Synthetic Dataset"):
        df=generate_data(500)
        load_graph(df)
        st.success("Loaded synthetic graph data into Neo4j")

with c2:
    uploaded=st.file_uploader("Upload CSV", type=["csv"])

if uploaded:
    df=pd.read_csv(uploaded)
    load_graph(df)
    st.success("CSV uploaded to Neo4j")

tabs=st.tabs(["Dashboard","Knowledge Graph","Graph Insights","Financial Twin","Wealth Coach"])

with tabs[0]:
    spend=category_spend()
    merchants=top_merchants()

    if not spend.empty:
        st.subheader("Category Spend")
        st.plotly_chart(px.bar(spend,x="category",y="spend"),use_container_width=True)

    if not merchants.empty:
        st.subheader("Top Merchants")
        st.plotly_chart(px.bar(merchants,x="merchant",y="spend"),use_container_width=True)

with tabs[1]:
    st.subheader("Knowledge Graph")
    edges=graph_edges()
    G=nx.Graph()

    for r in edges:
        G.add_edge(r["user"], r["tx"])
        G.add_edge(r["tx"], r["merchant"])

    st.metric("Nodes", len(G.nodes()))
    st.metric("Edges", len(G.edges()))
    st.write("Graph built from User → Transaction → Merchant relationships.")

with tabs[2]:
    st.subheader("Graph Insights")

    merchants=top_merchants()

    if not merchants.empty:
        top=merchants.iloc[0]
        st.error(
            f"🚨 Budget Leak Merchant: {top['merchant']} | Spend ₹{top['spend']:,.0f}"
        )

    spend=category_spend()

    if not spend.empty:
        community=spend.iloc[0]["category"]
        st.success(
            f"Detected dominant spending community: {community}"
        )

with tabs[3]:
    spend=category_spend()

    if not spend.empty:

        cat_dict={r["category"]:r["spend"] for _,r in spend.iterrows()}

        category=st.selectbox(
            "Category",
            list(cat_dict.keys())
        )

        reduction=st.slider(
            "Reduce Spending %",
            0,50,20
        )

        years=st.slider(
            "Investment Horizon",
            1,20,10
        )

        monthly_save=cat_dict[category]*(reduction/100)

        future=financial_future(
            monthly_save,
            years
        )

        c1,c2=st.columns(2)

        c1.metric(
            "Monthly Savings",
            f"₹{monthly_save:,.0f}"
        )

        c2.metric(
            "Future Wealth",
            f"₹{future:,.0f}"
        )

        st.info(
            f"If you reduce {category} spending by {reduction}% "
            f"and invest the savings, your projected wealth is ₹{future:,.0f}."
        )

with tabs[4]:
    spend=category_spend()

    if not spend.empty:

        top=spend.iloc[0]

        wealth=financial_future(
            top["spend"]*0.2,
            10
        )

        st.subheader("🤖 AI Wealth Coach")

        st.success(
            f"""
            Biggest Wealth Leak: {top['category']}

            Monthly Spend: ₹{top['spend']:,.0f}

            Suggested Reduction: 20%

            Potential Wealth Creation (10 years):
            ₹{wealth:,.0f}
            """
        )

        st.markdown("### 🎯 Wealth Quests")
        st.write("- No Food Delivery Friday")
        st.write("- No Amazon Purchases for 7 Days")
        st.write("- Cancel One Unused Subscription")
        st.write("- Invest Saved Amount Into SIP")

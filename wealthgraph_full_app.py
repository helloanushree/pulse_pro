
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
            s.run(q,uid=r.customer_id,merchant=r.merchant,
                  category=r.category,txid=r.tx_id,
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

def wealth_score(spend_df):
    total = spend_df["spend"].sum()
    score = 100
    for _, row in spend_df.iterrows():
        ratio = row["spend"]/total
        if row["category"]=="Food":
            score -= ratio*30
        elif row["category"]=="Shopping":
            score -= ratio*25
        elif row["category"]=="Entertainment":
            score -= ratio*15
    return round(score)

def financial_dna(spend_df):
    total = spend_df["spend"].sum()
    traits=[]
    for _,row in spend_df.iterrows():
        ratio=row["spend"]/total
        if row["category"]=="Food" and ratio>0.30:
            traits.append("🍔 Convenience Seeker")
        if row["category"]=="Shopping" and ratio>0.25:
            traits.append("🛍️ Explorer")
        if row["category"]=="Entertainment" and ratio>0.20:
            traits.append("🎬 Experience Lover")
    if not traits:
        traits.append("💰 Wealth Conscious")
    return traits

st.title("💎 WealthGraph AI")
st.caption("Graph-Powered Personal Wealth Coach")

c1,c2=st.columns(2)

with c1:
    if st.button("Generate Synthetic Dataset"):
        load_graph(generate_data(500))
        st.success("Synthetic data loaded")

with c2:
    uploaded=st.file_uploader("Upload CSV",type=["csv"])

if uploaded:
    load_graph(pd.read_csv(uploaded))
    st.success("CSV uploaded")

tabs=st.tabs([
    "📊 Dashboard","🕸️ Knowledge Graph","🧠 Graph Insights",
    "🧬 Financial Twin","💰 Wealth Coach",
    "🧬 Financial DNA","🎯 Dream Goals"
])

with tabs[0]:
    spend=category_spend()
    merchants=top_merchants()
    if not spend.empty:
        st.plotly_chart(px.bar(spend,x="category",y="spend",
                               title="Category Spend"),use_container_width=True)
    if not merchants.empty:
        st.plotly_chart(px.bar(merchants,x="merchant",y="spend",
                               title="Top Merchants"),use_container_width=True)

with tabs[1]:
    edges=graph_edges()
    G=nx.Graph()
    for r in edges:
        G.add_edge(r["user"],r["tx"])
        G.add_edge(r["tx"],r["merchant"])
    st.metric("Nodes",len(G.nodes()))
    st.metric("Edges",len(G.edges()))
    st.write("User → Transaction → Merchant graph")

with tabs[2]:
    spend=category_spend()
    merchants=top_merchants()

    if not merchants.empty:
        top=merchants.iloc[0]
        st.error(f"🚨 Budget Leak Merchant: {top['merchant']}")

    if not spend.empty:
        st.success(f"Dominant Community: {spend.iloc[0]['category']}")

        opp=[]
        for _,row in spend.iterrows():
            opp.append({
                "category":row["category"],
                "wealth_lost":financial_future(row["spend"]*0.2,10)
            })

        opp_df=pd.DataFrame(opp)

        st.plotly_chart(
            px.bar(opp_df,x="category",y="wealth_lost",
                   title="Opportunity Cost Graph"),
            use_container_width=True
        )

with tabs[3]:
    spend=category_spend()
    if not spend.empty:
        cat_dict={r["category"]:r["spend"] for _,r in spend.iterrows()}

        cat=st.selectbox("Category",list(cat_dict.keys()))
        reduction=st.slider("Reduce Spending %",0,50,20)
        years=st.slider("Investment Horizon",1,20,10)

        monthly=cat_dict[cat]*(reduction/100)
        future=financial_future(monthly,years)

        a,b=st.columns(2)
        a.metric("Monthly Savings",f"₹{monthly:,.0f}")
        b.metric("Future Wealth",f"₹{future:,.0f}")

with tabs[4]:
    spend=category_spend()
    if not spend.empty:
        score=wealth_score(spend)
        st.metric("🏆 Wealth Score",f"{score}/100")

        top=spend.iloc[0]
        wealth=financial_future(top["spend"]*0.2,10)

        st.success(f"""
Biggest Wealth Leak: {top['category']}

Potential Wealth Creation:
₹{wealth:,.0f}
""")

        st.markdown("### 🎯 Wealth Quests")
        st.write("🚫 No Food Delivery Friday")
        st.write("🛒 No Shopping Weekend")
        st.write("📺 Cancel Unused Subscription")
        st.write("📈 Invest Into SIP")

with tabs[5]:
    spend=category_spend()
    if not spend.empty:
        st.header("🧬 Financial DNA")
        for t in financial_dna(spend):
            st.success(t)
        st.dataframe(spend)

with tabs[6]:
    st.header("🎯 Dream Goal Simulator")

    goals={
        "✈ Europe Trip":200000,
        "🚗 New Car":800000,
        "🏠 House Down Payment":2000000,
        "💸 Financial Freedom":10000000
    }

    goal=st.selectbox("Goal",list(goals.keys()))
    target=goals[goal]

    monthly=st.slider("Monthly Investment",1000,50000,5000)

    years=0
    corpus=0

    while corpus<target:
        corpus+=monthly*12
        corpus*=1.12
        years+=1
        if years>50:
            break

    c1,c2=st.columns(2)
    c1.metric("Goal Amount",f"₹{target:,.0f}")
    c2.metric("Years Required",years)

#!/usr/bin/env python3
"""
AutoBudget + Neo4j - AI Finance Coach
FINAL WORKING VERSION - All parameters fixed
"""

import streamlit as st
from neo4j import GraphDatabase
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import pickle
import os

# ============================================
# NEO4J CONFIGURATION
# ============================================
NEO4J_URL = "bolt://32.197.50.98:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "drainers-mover-solder"


# ============================================
# NEO4J CLIENT CLASS
# ============================================
class Neo4jClient:
    def __init__(self):
        self.driver = GraphDatabase.driver(
            NEO4J_URL,
            auth=(NEO4J_USER, NEO4J_PASSWORD)
        )

        with self.driver.session() as session:
            result = session.read_transaction(lambda tx: tx.run("RETURN 1").data())
        st.success(f"✓ Neo4j connected to {NEO4J_URL}")

    def create_transaction_graph(self, user_id, tx_id, merchant, amount, date, category):
        with self.driver.session() as session:
            session.write_transaction(
                lambda tx: tx.run(
                    """
                    CREATE (c:Customer {user_id: $user_id, name: replace($user_id, 'u', 'User ')})
                    CREATE (m:Merchant {merchant_id: $txid, name: $name, category: $cat})
                    CREATE (t:Transaction {tx_id: $txid, amount: $amt, date: $date, category: $cat})
                    CREATE (c)-[:PURCHASES]->(t)
                    CREATE (t)-[:AT_MERCHANT]->(m)
                    """,
                    user_id=user_id,
                    txid=tx_id,
                    name=merchant,
                    amt=amount,
                    date=date,
                    cat=category
                )
            )

    def get_user_transactions(self, user_id):
        with self.driver.session() as session:
            results = session.read_transaction(
                lambda tx: tx.run(
                    """
                    MATCH (c:Customer {user_id: $user_id})-[:PURCHASES]->(t:Transaction)-[:AT_MERCHANT]->(m:Merchant)
                    RETURN t.tx_id as tx_id, t.amount as amount, t.date as date, t.category as category, m.name as merchant
                    ORDER BY t.date DESC
                    """,
                    user_id=user_id
                ).data()
            )
            return results

    def get_category_spend(self, user_id):
        with self.driver.session() as session:
            results = session.read_transaction(
                lambda tx: tx.run(
                    """
                    MATCH (c:Customer {user_id: $user_id})-[:PURCHASES]->(t:Transaction)
                    WITH t.category as category, sum(t.amount) as total
                    RETURN category, total
                    ORDER BY total DESC
                    """,
                    user_id=user_id
                ).data()
            )
            return results

    def get_user_stats(self, user_id):
        with self.driver.session() as session:
            results = session.read_transaction(
                lambda tx: tx.run(
                    """
                    MATCH (c:Customer {user_id: $user_id})-[:PURCHASES]->(t:Transaction)
                    RETURN count(t) as tx_count, sum(t.amount) as total_spend, 
                           avg(t.amount) as avg_spend, max(t.amount) as max_spend
                    """,
                    user_id=user_id
                ).data()
            )
            return results[0] if results else None

    def close(self):
        self.driver.close()


# ============================================
# ML CATEGORIZER
# ============================================
class MLCategorizer:
    def __init__(self):
        self.model_path = "ml_model.pkl"
        self.category_encoder = LabelEncoder()
        self.model = None
        self.is_trained = False

        if os.path.exists(self.model_path):
            self.load_model()
            self.is_trained = True

    def train(self, csv_path="sample_transactions.csv"):
        df = pd.read_csv(csv_path)

        df['merchant_lower'] = df['merchant'].str.lower()
        df['has_cafe'] = df['merchant_lower'].str.contains('cafe|coffee')
        df['has_food'] = df['merchant_lower'].str.contains(
            'food|basket|zomato|subway|mcdonalds|dominoz|dhaba|restaurant|kfc')
        df['has_transport'] = df['merchant_lower'].str.contains('uber|metro|train|ola|cabs|bus|trip|taxi')
        df['has_shopping'] = df['merchant_lower'].str.contains(
            'amazon|flipkart|myntra|nykaa|pepper|ajio|reliance|vijay|croma')
        df['has_entertainment'] = df['merchant_lower'].str.contains(
            'netflix|spotify|prime|bookmyshow|ott|disney|hotstar')
        df['has_utilities'] = df['merchant_lower'].str.contains('paytm|phonepe|broadband')
        df['has_healthcare'] = df['merchant_lower'].str.contains('pharmacy|pharmeasy|netmeds|apollo')

        self.category_encoder = LabelEncoder()
        y = self.category_encoder.fit_transform(df['category'])
        X = df[['has_cafe', 'has_food', 'has_transport', 'has_shopping', 'has_entertainment', 'has_utilities',
                'has_healthcare']].values

        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X, y)
        self.save_model()
        self.is_trained = True

    def save_model(self):
        with open(self.model_path, 'wb') as f:
            pickle.dump({'model': self.model, 'encoder': self.category_encoder}, f)

    def load_model(self):
        with open(self.model_path, 'rb') as f:
            data = pickle.load(f)
            self.model = data['model']
            self.category_encoder = data['encoder']


# ============================================
# STREAMLIT APP
# ============================================
def main():
    st.set_page_config(page_title="AutoBudget + Neo4j", page_icon="🏦", layout="wide")

    st.title("🏦 AutoBudget + Neo4j")
    st.subheader("AI-powered micro-finance coach with graph intelligence")
    st.markdown("---")

    neo4j_client = Neo4jClient()
    ml_categorizer = MLCategorizer()
    ml_categorizer.train()

    with st.sidebar:
        st.title("🎯 Features")
        st.markdown("""
        1. **Upload CSV** - Load to Neo4j
        2. **Dashboard** - View stats
        3. **Transactions** - View data
        4. **Suggestion** - AI tip
        """)

    tab_upload, tab_dashboard, tab_transactions, tab_suggestion = st.tabs([
        "📤 Upload", "📊 Dashboard", "📝 Transactions", "🎯 Suggestion"
    ])

    # TAB 1: UPLOAD
    with tab_upload:
        st.header("📤 Upload Transactions to Neo4j")

        user_id_upload = st.text_input("User ID", value="u1", key="user_id_upload")
        uploaded_file = st.file_uploader("Choose CSV file", type=["csv"], key="csv_file_uploader")

        df = None

        if uploaded_file:
            df = pd.read_csv(uploaded_file)
            st.success(f"✓ Loaded {len(df)} transactions")
            st.dataframe(df.head(10), use_container_width=True)

        if st.button("📦 Load Sample Data (50 tx)", type="primary", key="load_sample_btn"):
            if os.path.exists("sample_transactions.csv"):
                df = pd.read_csv("sample_transactions.csv")
                st.success(f"✓ Loaded {len(df)} transactions")
                st.dataframe(df.head(10), use_container_width=True)

        if df is not None:
            if st.button("🚀 Upload to Neo4j", type="primary", key="upload_neo4j_btn"):
                with st.spinner("Creating Neo4j graph nodes..."):
                    created_count = 0
                    for idx, row in df.iterrows():
                        neo4j_client.create_transaction_graph(
                            user_id=user_id_upload,
                            tx_id=row['tx_id'],
                            merchant=row['merchant'],
                            amount=int(row['amount']),
                            date=row['date'],
                            category=row['category']
                        )
                        created_count += 1

                    st.success(f"✓ Created {created_count} transactions in Neo4j graph!")
                    st.balloons()

    # TAB 2: DASHBOARD
    with tab_dashboard:
        st.header("📊 Your Dashboard")

        user_id_dashboard = st.text_input("User ID", value="u1", key="user_id_dashboard")

        if st.button("🔄 Load Dashboard", type="primary", key="load_dashboard_btn"):
            stats = neo4j_client.get_user_stats(user_id_dashboard)

            if stats:
                st.markdown("### 📈 Key Metrics")
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("💰 Total Spend", f"₹{int(stats['total_spend'])}")
                with col2:
                    st.metric("📝 Transactions", int(stats['tx_count']))
                with col3:
                    st.metric("🎯 Avg Transaction", f"₹{int(stats['avg_spend'])}")
                with col4:
                    st.metric("🔥 Max Transaction", f"₹{int(stats['max_spend'])}")

                st.markdown("---")
                st.markdown("### 📊 Spend by Category")

                category_spend = neo4j_client.get_category_spend(user_id_dashboard)

                if category_spend:
                    df_cat = pd.DataFrame(category_spend)
                    st.dataframe(df_cat, use_container_width=True)
                    st.bar_chart(df_cat.set_index('category')['total'])
                else:
                    st.warning("No transactions found.")
            else:
                st.warning("No transactions found. Upload data first!")

    # TAB 3: TRANSACTIONS
    with tab_transactions:
        st.header("📝 View Transactions")

        user_id_transactions = st.text_input("User ID", value="u1", key="user_id_transactions")

        if st.button("🔄 Load Transactions", type="primary", key="load_transactions_btn"):
            transactions = neo4j_client.get_user_transactions(user_id_transactions)

            if transactions:
                st.success(f"✓ Found {len(transactions)} transactions")

                df_tx = pd.DataFrame(transactions)
                df_tx = df_tx.rename(columns={
                    'tx_id': 'Transaction ID',
                    'amount': 'Amount (₹)',
                    'date': 'Date',
                    'category': 'Category',
                    'merchant': 'Merchant'
                })

                df_tx = df_tx.sort_values('Date', ascending=False)
                st.dataframe(df_tx, use_container_width=True)

                csv = df_tx.to_csv(index=False)
                st.download_button(
                    label="💾 Download as CSV",
                    data=csv,
                    file_name=f"transactions_{user_id_transactions}.csv",
                    mime="text/csv",
                    key="download_transactions_btn"
                )
            else:
                st.warning("No transactions found.")

    # TAB 4: SUGGESTION
    with tab_suggestion:
        st.header("🎯 AI Micro-Suggestion")

        user_id_suggestion = st.text_input("User ID", value="u1", key="user_id_suggestion")

        if st.button("💡 Get Suggestion", type="primary", key="get_suggestion_btn"):
            category_spend = neo4j_client.get_category_spend(user_id_suggestion)

            if category_spend:
                top_category = category_spend[0]['category']
                top_amount = category_spend[0]['total']

                suggestions = {
                    "Food": f"🍕 Reduce food spend by ₹{int(top_amount * 0.2)} → Cook at home 2x",
                    "Transport": f"🚇 Cut transport by ₹{int(top_amount * 0.2)} → Use metro",
                    "Shopping": f"🛒 Wait 48h before purchasing → save ₹{int(top_amount * 0.3)}",
                    "Entertainment": f"🎬 Share subscriptions → save ₹{int(top_amount * 0.5)}",
                    "Utilities": f"💡 Compare bill providers → save ₹{int(top_amount * 0.15)}",
                    "Healthcare": f"💊 Use pharmacy apps → save ₹{int(top_amount * 0.1)}"
                }

                suggestion = suggestions.get(top_category, f"💰 Reduce {top_category} by ₹{int(top_amount * 0.2)}")

                st.markdown("### 💡 Today's Micro-Suggestion")
                st.success(suggestion)
                st.info(f"**Top:** {top_category} | **Spend:** ₹{int(top_amount)}")
            else:
                st.warning("No transactions found.")

    st.markdown("---")
    st.markdown("<div style='text-align: center;'>🏦 AutoBudget + Neo4j | HackPulse 2026</div>", unsafe_allow_html=True)

    neo4j_client.close()


if __name__ == "__main__":
    main()
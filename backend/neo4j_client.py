from neo4j import GraphDatabase


class Neo4jClient:
    def __init__(self):
        # YOUR Neo4j Aura Credentials
        self.bolt_url = "bolt://32.197.50.98:7687"
        self.username = "neo4j"
        self.password = "drainers-mover-solder"

        self.driver = GraphDatabase.driver(
            self.bolt_url,
            auth=(self.username, self.password)
        )
        print(f"✓ Neo4j connected to {self.bolt_url}")

    def create_transaction_graph(self, user_id, tx_id, merchant, amount, date):
        """Create Customer, Merchant, Transaction nodes and relationships"""
        with self.driver.session() as session:
            result = session.execute_write(
                self._create_transaction_qry,
                user_id=user_id,
                tx_id=tx_id,
                merchant=merchant,
                amount=amount,
                date=date
            )
            return result

    def _create_transaction_qry(self, tx, user_id, tx_id, merchant, amount, date):
        return """
        CREATE (c:Customer {user_id: $user_id, name: replace($user_id, 'u', 'User ')})
        CREATE (m:Merchant {merchant_id: $mid, name: $name, avg_transaction: 0})
        CREATE (t:Transaction {tx_id: $txid, amount: $amt, date: $date, status: 'Undisputed'})
        CREATE (c)-[:PURCHASES]->(t)
        CREATE (t)-[:AT_MERCHANT]->(m)
        RETURN t.tx_id AS tx_id
        """

    def get_user_transactions(self, user_id):
        """Get all transactions for a user"""
        with self.driver.session() as session:
            result = session.execute_read(
                self._get_transactions_qry,
                user_id=user_id
            )
            return [dict(record) for record in result]

    def _get_transactions_qry(self, tx, user_id):
        return """
        MATCH (c:Customer {user_id: $user_id})-[:PURCHASES]->(t:Transaction)-[:AT_MERCHANT]->(m:Merchant)
        RETURN t.tx_id as tx_id, t.amount as amount, t.date as date, m.name as merchant
        ORDER BY t.date DESC
        """

    def get_category_spend(self, user_id):
        """Get spend by category"""
        with self.driver.session() as session:
            result = session.execute_read(
                self._category_spend_qry,
                user_id=user_id
            )
            return [dict(record) for record in result]

    def _category_spend_qry(self, tx, user_id):
        return """
        MATCH (c:Customer {user_id: $user_id})-[:PURCHASES]->(t:Transaction)-[:AT_MERCHANT]->(m:Merchant)
        WITH m.category as category, sum(t.amount) as total
        RETURN category, total
        ORDER BY total DESC
        """

    def close(self):
        """Close Neo4j driver"""
        self.driver.close()


# Singleton instance
neo4j_client = Neo4jClient()
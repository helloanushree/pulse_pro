from neo4j import GraphDatabase

class NeoManager:

    def __init__(self):

        self.driver = GraphDatabase.driver(
            "bolt://32.197.50.98:7687",
            auth=("neo4j",
                  "drainers-mover-solder")
        )

    def clear(self):

        with self.driver.session() as s:
            s.run(
                "MATCH (n) DETACH DELETE n"
            )

    def load_transactions(
        self,
        df
    ):

        query="""
        MERGE (u:User{id:$uid})

        MERGE (m:Merchant{
            name:$merchant
        })

        MERGE (c:Category{
            name:$category
        })

        CREATE (t:Transaction{
            id:$txid,
            amount:$amount
        })

        MERGE (u)-[:MADE]->(t)

        MERGE (t)-[:AT]->(m)

        MERGE (m)-[:BELONGS_TO]->(c)
        """

        with self.driver.session() as s:

            for _,r in df.iterrows():

                s.run(
                    query,
                    uid=r.customer_id,
                    txid=r.tx_id,
                    amount=float(r.amount),
                    merchant=r.merchant,
                    category=r.category
                )
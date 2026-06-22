import pandas as pd

class GraphAnalytics:

    def __init__(self,driver):
        self.driver=driver

    def top_merchants(self):

        query="""
        MATCH (:User)-[:MADE]->(t)
              -[:AT]->(m)

        RETURN
        m.name as merchant,
        SUM(t.amount) as spend
        ORDER BY spend DESC
        LIMIT 10
        """

        with self.driver.session() as s:

            data=s.run(query)

            return pd.DataFrame(
                [x.data() for x in data]
            )

    def category_spend(self):

        query="""
        MATCH (t)-[:AT]->(m)
              -[:BELONGS_TO]->(c)

        RETURN
        c.name as category,
        SUM(t.amount) as spend
        """

        with self.driver.session() as s:

            return pd.DataFrame(
                [x.data()
                 for x in s.run(query)]
            )
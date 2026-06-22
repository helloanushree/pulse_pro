#!/usr/bin/env python3
"""
Simple HTTP Server for AutoBudget + Neo4j
NO FastAPI - Uses Python's built-in http.server
"""

import json
import os
import csv
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from neo4j_client import neo4j_client
from ml_categorizer import ml_categorizer

# Ensure model is trained
ml_categorizer.train()


class RequestHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[{args[0]}] {args[2]}")

    def send_json_response(self, data, status=200):
        """Send JSON response"""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        try:
            # Root endpoint
            if path == '/':
                response = {
                    "name": "AutoBudget + Neo4j API",
                    "description": "AI-powered micro-finance coach with graph database",
                    "version": "1.0.0",
                    "endpoints": [
                        "/upload-csv-from-path",
                        "/transactions/{user_id}",
                        "/category-spend/{user_id}",
                        "/suggestions/{user_id}"
                    ]
                }
                self.send_json_response(response)

            # Get transactions
            elif path.startswith('/transactions/'):
                user_id = path.split('/')[-1]
                transactions = neo4j_client.get_user_transactions(user_id)
                response = {
                    "success": True,
                    "user_id": user_id,
                    "count": len(transactions),
                    "transactions": transactions
                }
                self.send_json_response(response)

            # Get category spend
            elif path.startswith('/category-spend/'):
                user_id = path.split('/')[-1]
                spend_data = neo4j_client.get_category_spend(user_id)
                response = {
                    "success": True,
                    "user_id": user_id,
                    "category_spend": spend_data
                }
                self.send_json_response(response)

            # Get suggestions
            elif path.startswith('/suggestions/'):
                user_id = path.split('/')[-1]
                spend_data = neo4j_client.get_category_spend(user_id)

                if not spend_data:
                    response = {
                        "success": True,
                        "suggestion": None,
                        "message": "No transactions found"
                    }
                    self.send_json_response(response)
                    return

                top_category = spend_data[0]['category']
                top_amount = spend_data[0]['total']

                suggestions = {
                    "Food": f"🍕 Reduce food spend by ₹{int(top_amount * 0.2)} → Cook at home 2x this week",
                    "Transport": f"🚇 Cut transport by ₹{int(top_amount * 0.2)} → Use metro instead of Uber for 3 trips",
                    "Shopping": f"🛒 Avoid impulse buy: Wait 48h before purchasing → save ₹{int(top_amount * 0.3)}",
                    "Entertainment": f"🎬 Share subscriptions with friends → save ₹{int(top_amount * 0.5)}",
                    "Utilities": f"💡 Compare bill providers → save ₹{int(top_amount * 0.15)}",
                    "Healthcare": f"💊 Use pharmacy apps for discounts → save ₹{int(top_amount * 0.1)}"
                }

                suggestion = suggestions.get(top_category,
                                             f"💰 Reduce {top_category} spend by ₹{int(top_amount * 0.2)}")

                response = {
                    "success": True,
                    "top_category": top_category,
                    "top_amount": top_amount,
                    "suggestion": suggestion
                }
                self.send_json_response(response)

            else:
                self.send_json_response({"error": "Not found"}, 404)

        except Exception as e:
            self.send_json_response({"success": False, "error": str(e)}, 500)

    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        try:
            # Upload CSV from path
            if path == '/upload-csv-from-path':
                # Parse query parameters
                query_params = parse_qs(parsed_path.query)
                file_path = query_params.get('file_path', ['sample_transactions.csv'])[0]

                # Get absolute path
                abs_path = os.path.join(os.path.dirname(__file__), file_path)

                # Check if file exists
                if not os.path.exists(abs_path):
                    self.send_json_response({
                        "success": False,
                        "message": f"File not found: {abs_path}"
                    }, 404)
                    return

                # Read CSV
                df = []
                with open(abs_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    df = list(reader)

                # Create graph nodes
                created_count = 0
                for row in df:
                    tx_id = row['tx_id']
                    user_id = row['user_id']
                    merchant = row['merchant']
                    amount = int(row['amount'])
                    date = row['date']

                    neo4j_client.create_transaction_graph(
                        user_id=user_id,
                        tx_id=tx_id,
                        merchant=merchant,
                        amount=amount,
                        date=date
                    )
                    created_count += 1

                response = {
                    "success": True,
                    "message": f"✓ Created {created_count} transactions in Neo4j graph",
                    "count": created_count
                }
                self.send_json_response(response)

            else:
                self.send_json_response({"error": "Not found"}, 404)

        except Exception as e:
            self.send_json_response({"success": False, "error": str(e)}, 500)


def run_server(port=8000):
    """Run HTTP server"""
    server_address = ('0.0.0.0', port)
    httpd = HTTPServer(server_address, RequestHandler)
    print(f"✓ Server running on http://localhost:{port}")
    print(f"✓ Neo4j connected to bolt://32.197.50.98:7687")
    print(f"✓ Model trained")
    httpd.serve_forever()


if __name__ == "__main__":
    run_server()
import pandas as pd
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import pickle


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
        """Train ML model on sample data"""
        df = pd.read_csv(csv_path)

        # Prepare features
        df['merchant_lower'] = df['merchant'].str.lower()
        df['has_cafe'] = df['merchant_lower'].str.contains('cafe|coffee')
        df['has_food'] = df['merchant_lower'].str.contains(
            'food|basket|zomato|subway|mcdonalds|dominoz|dhaba|restaurant|kfc')
        df['has_transport'] = df['merchant_lower'].str.contains('uber|metro|train|ola|cabs|bus|trip|taxi')
        df['has_shopping'] = df['merchant_lower'].str.contains(
            'amazon|flipkart|myntra|nykaa|pepper|ajio|reliance|vijay|croma')
        df['has_entertainment'] = df['merchant_lower'].str.contains(
            'netflix|spotify|prime|bookmyshow|ott|disney|hotstar|zee5')
        df['has_utilities'] = df['merchant_lower'].str.contains('paytm|phonepe|bhim|airtel|broadband|dth|fiber')
        df['has_healthcare'] = df['merchant_lower'].str.contains('pharmacy|pharmeasy|netmeds|apollo|clinic|lab')

        # Encode categories
        categories = df['category'].unique()
        self.category_encoder = LabelEncoder()
        y = self.category_encoder.fit_transform(df['category'])

        # Features
        X = df[['has_cafe', 'has_food', 'has_transport', 'has_shopping', 'has_entertainment', 'has_utilities',
                'has_healthcare']].values

        # Train model
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X, y)

        # Save model
        self.save_model()
        self.is_trained = True
        print(f"✓ Model trained on {len(df)} samples")
        print(f"✓ Categories: {self.category_encoder.classes_}")

    def predict(self, merchant):
        """Predict category for a merchant"""
        if not self.is_trained:
            self.train()

        merchant_lower = merchant.lower()
        features = [
            1 if 'cafe' in merchant_lower or 'coffee' in merchant_lower else 0,
            1 if 'food' in merchant_lower or 'basket' in merchant_lower or 'zomato' in merchant_lower or 'subway' in merchant_lower or 'mcdonalds' in merchant_lower or 'dominoz' in merchant_lower or 'dhaba' in merchant_lower or 'restaurant' in merchant_lower or 'kfc' in merchant_lower else 0,
            1 if 'uber' in merchant_lower or 'metro' in merchant_lower or 'train' in merchant_lower or 'ola' in merchant_lower or 'cabs' in merchant_lower or 'bus' in merchant_lower or 'trip' in merchant_lower or 'taxi' in merchant_lower else 0,
            1 if 'amazon' in merchant_lower or 'flipkart' in merchant_lower or 'myntra' in merchant_lower or 'nykaa' in merchant_lower or 'pepper' in merchant_lower or 'ajio' in merchant_lower or 'reliance' in merchant_lower or 'vijay' in merchant_lower or 'croma' in merchant_lower else 0,
            1 if 'netflix' in merchant_lower or 'spotify' in merchant_lower or 'prime' in merchant_lower or 'bookmyshow' in merchant_lower or 'ott' in merchant_lower or 'disney' in merchant_lower or 'hotstar' in merchant_lower or 'zee5' in merchant_lower else 0,
            1 if 'paytm' in merchant_lower or 'phonepe' in merchant_lower or 'bhim' in merchant_lower or 'airtel' in merchant_lower or 'broadband' in merchant_lower or 'dth' in merchant_lower or 'fiber' in merchant_lower else 0,
            1 if 'pharmacy' in merchant_lower or 'pharmeasy' in merchant_lower or 'netmeds' in merchant_lower or 'apollo' in merchant_lower or 'clinic' in merchant_lower or 'lab' in merchant_lower else 0
        ]

        prediction = self.model.predict([features])[0]
        category = self.category_encoder.inverse_transform([prediction])[0]
        return category

    def save_model(self):
        """Save model to file"""
        with open(self.model_path, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'encoder': self.category_encoder
            }, f)

    def load_model(self):
        """Load model from file"""
        with open(self.model_path, 'rb') as f:
            data = pickle.load(f)
            self.model = data['model']
            self.category_encoder = data['encoder']


# Singleton
ml_categorizer = MLCategorizer()
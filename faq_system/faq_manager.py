import json
import os

class FAQManager:
    def __init__(self, data_file='faq_data.json'):
        # Get absolute path relative to this file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.data_path = os.path.join(current_dir, data_file)
        self.faqs = self.load_data()

    def load_data(self):
        """Load FAQ data from JSON file."""
        try:
            with open(self.data_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Error: FAQ data file not found at {self.data_path}")
            return []
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in {self.data_path}")
            return []

    def get_answer(self, query):
        """
        Find the best matching answer for the query.
        Simple keyword matching strategy.
        """
        if not query:
            return "Please ask a specific question."

        query_words = set(query.lower().split())
        best_match = None
        max_matches = 0

        for faq in self.faqs:
            keywords = set(k.lower() for k in faq.get('keywords', []))
            # Count how many keywords from the FAQ are present in the query
            matches = len(query_words.intersection(keywords))
            
            if matches > max_matches:
                max_matches = matches
                best_match = faq

        if best_match and max_matches > 0:
            return best_match['answer']
        
        return "I'm sorry, I don't have information about that. Please contact support."

if __name__ == "__main__":
    # Simple test
    manager = FAQManager()
    print("Parking:", manager.get_answer("Is there car parking?"))
    print("Refund:", manager.get_answer("Can I get a refund?"))
    print("Unknown:", manager.get_answer("What is the weather?"))

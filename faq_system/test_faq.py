import unittest
import os
import sys

# Add parent directory to path so we can import faq_system
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from faq_system.faq_manager import FAQManager

class TestFAQManager(unittest.TestCase):
    def setUp(self):
        self.manager = FAQManager()

    def test_load_data(self):
        """Test that data is loaded correctly."""
        self.assertTrue(len(self.manager.faqs) > 0)
        self.assertIn('keywords', self.manager.faqs[0])
        self.assertIn('answer', self.manager.faqs[0])

    def test_parking_query(self):
        """Test parking related query."""
        answer = self.manager.get_answer("Is there car parking?")
        self.assertIn("parking", answer.lower())
        self.assertIn("underground", answer.lower())

    def test_refund_query(self):
        """Test refund related query."""
        answer = self.manager.get_answer("Can I cancel my ticket?")
        self.assertIn("cancel", answer.lower())
        self.assertIn("refund", answer.lower())

    def test_unknown_query(self):
        """Test query with no matching keywords."""
        answer = self.manager.get_answer("What is the capital of France?")
        self.assertIn("sorry", answer.lower())

    def test_empty_query(self):
        """Test empty query."""
        answer = self.manager.get_answer("")
        self.assertIn("ask a specific question", answer.lower())

if __name__ == '__main__':
    unittest.main()

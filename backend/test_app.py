"""
Unit tests for the visitor counter Lambda function
Tests cover normal operation, error handling, and edge cases
"""

import unittest
from unittest.mock import patch, MagicMock
import json
from decimal import Decimal
import sys
import os

# Add parent directory to path to import app module
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
import app


class TestVisitorCounter(unittest.TestCase):
    """Test cases for visitor counter Lambda function"""
    
    def setUp(self):
        """Set up test fixtures before each test"""
        self.sample_event = {
            'httpMethod': 'POST',
            'headers': {
                'Content-Type': 'application/json'
            }
        }
        self.sample_context = {}
    
    
    @patch('app.table')
    def test_get_current_count_exists(self, mock_table):
        """Test getting count when item exists in DynamoDB"""
        # Mock DynamoDB response
        mock_table.get_item.return_value = {
            'Item': {
                'id': 'visitor_count',
                'count': Decimal('42')
            }
        }
        
        count = app.get_current_count()
        
        self.assertEqual(count, 42)
        mock_table.get_item.assert_called_once_with(Key={'id': 'visitor_count'})
    
    
    @patch('app.table')
    def test_get_current_count_not_exists(self, mock_table):
        """Test getting count when item doesn't exist yet"""
        # Mock DynamoDB response with no item
        mock_table.get_item.return_value = {}
        
        count = app.get_current_count()
        
        self.assertEqual(count, 0)
    
    
    @patch('app.table')
    def test_increment_count_success(self, mock_table):
        """Test successful count increment"""
        # Mock DynamoDB update response
        mock_table.update_item.return_value = {
            'Attributes': {
                'count': Decimal('100')
            }
        }
        
        new_count = app.increment_count()
        
        self.assertEqual(new_count, 100)
        mock_table.update_item.assert_called_once()
    
    
    @patch('app.increment_count')
    def test_lambda_handler_success(self, mock_increment):
        """Test Lambda handler with successful execution"""
        # Mock the increment function
        mock_increment.return_value = 50
        
        response = app.lambda_handler(self.sample_event, self.sample_context)
        
        # Check status code
        self.assertEqual(response['statusCode'], 200)
        
        # Check headers
        self.assertIn('Access-Control-Allow-Origin', response['headers'])
        self.assertEqual(response['headers']['Content-Type'], 'application/json')
        
        # Check body
        body = json.loads(response['body'])
        self.assertEqual(body['count'], 50)
        self.assertIn('message', body)
    
    
    @patch('app.increment_count')
    def test_lambda_handler_error(self, mock_increment):
        """Test Lambda handler when an error occurs"""
        # Mock an exception
        mock_increment.side_effect = Exception('DynamoDB connection error')
        
        response = app.lambda_handler(self.sample_event, self.sample_context)
        
        # Check error status code
        self.assertEqual(response['statusCode'], 500)
        
        # Check error message in body
        body = json.loads(response['body'])
        self.assertIn('error', body)
        self.assertIn('DynamoDB connection error', body['details'])
    
    
    def test_decimal_encoder(self):
        """Test the DecimalEncoder class"""
        data = {
            'count': Decimal('123'),
            'name': 'test'
        }
        
        json_string = json.dumps(data, cls=app.DecimalEncoder)
        decoded = json.loads(json_string)
        
        self.assertEqual(decoded['count'], 123)
        self.assertEqual(decoded['name'], 'test')
    
    
    @patch('app.table')
    def test_increment_count_atomic_operation(self, mock_table):
        """Test that increment uses atomic DynamoDB operation"""
        mock_table.update_item.return_value = {
            'Attributes': {'count': Decimal('1')}
        }
        
        app.increment_count()
        
        # Verify update_item was called with correct parameters
        call_args = mock_table.update_item.call_args
        self.assertIn('UpdateExpression', call_args[1])
        self.assertIn('if_not_exists', call_args[1]['UpdateExpression'])
    
    
    @patch('app.table')
    def test_cors_headers_present(self, mock_table):
        """Test that CORS headers are included in response"""
        mock_table.update_item.return_value = {
            'Attributes': {'count': Decimal('10')}
        }
        
        response = app.lambda_handler(self.sample_event, self.sample_context)
        
        headers = response['headers']
        self.assertIn('Access-Control-Allow-Origin', headers)
        self.assertIn('Access-Control-Allow-Headers', headers)
        self.assertIn('Access-Control-Allow-Methods', headers)
    
    
    @patch('app.table')
    def test_multiple_increments(self, mock_table):
        """Test multiple sequential increments"""
        # Simulate multiple increments
        values = [Decimal('1'), Decimal('2'), Decimal('3')]
        mock_table.update_item.side_effect = [
            {'Attributes': {'count': val}} for val in values
        ]
        
        results = [app.increment_count() for _ in range(3)]
        
        self.assertEqual(results, [1, 2, 3])
        self.assertEqual(mock_table.update_item.call_count, 3)


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and boundary conditions"""
    
    @patch('app.table')
    def test_large_count_value(self, mock_table):
        """Test handling of large counter values"""
        large_value = Decimal('999999999')
        mock_table.update_item.return_value = {
            'Attributes': {'count': large_value}
        }
        
        count = app.increment_count()
        
        self.assertEqual(count, 999999999)
    
    
    @patch('app.table')
    def test_get_count_db_exception(self, mock_table):
        """Test handling of database exceptions in get_count"""
        mock_table.get_item.side_effect = Exception('Database unavailable')
        
        with self.assertRaises(Exception):
            app.get_current_count()


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)

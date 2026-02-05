"""
Lambda function to handle visitor counter for cloud resume
This function increments a counter in DynamoDB and returns the updated count
"""

import os
import json
import boto3
from decimal import Decimal
from boto3.dynamodb.conditions import Key

# Ensure a default AWS region is set for boto3 (helps local tests)
AWS_REGION = os.environ.get('AWS_DEFAULT_REGION') or os.environ.get('AWS_REGION') or 'us-east-1'
boto3.setup_default_session(region_name=AWS_REGION)

# Initialize DynamoDB client (table name can be overridden with DDB_TABLE_NAME env var)
dynamodb = boto3.resource('dynamodb')
table_name = os.environ.get('DDB_TABLE_NAME', 'CloudResumeVisitorCounter')
table = dynamodb.Table(table_name)

# Item key in DynamoDB
COUNTER_ID = 'visitor_count'


class DecimalEncoder(json.JSONEncoder):
    """Helper class to convert DynamoDB Decimal types to JSON serializable types"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj)
        return super(DecimalEncoder, self).default(obj)


def get_current_count():
    """
    Get the current visitor count from DynamoDB
    Returns 0 if the item doesn't exist yet
    """
    try:
        response = table.get_item(Key={'id': COUNTER_ID})
        
        if 'Item' in response:
            return int(response['Item']['count'])
        else:
            return 0
            
    except Exception as e:
        print(f"Error getting count: {str(e)}")
        raise


def increment_count():
    """
    Increment the visitor count in DynamoDB
    Uses atomic counter update to handle concurrent requests
    """
    try:
        response = table.update_item(
            Key={'id': COUNTER_ID},
            UpdateExpression='SET #count = if_not_exists(#count, :start) + :increment',
            ExpressionAttributeNames={
                '#count': 'count'
            },
            ExpressionAttributeValues={
                ':start': 0,
                ':increment': 1
            },
            ReturnValues='UPDATED_NEW'
        )
        
        return int(response['Attributes']['count'])
        
    except Exception as e:
        print(f"Error incrementing count: {str(e)}")
        raise


def lambda_handler(event, context):
    """
    Main Lambda handler function
    Returns the updated visitor count with CORS headers
    """
    
    # Log the incoming event for debugging
    print(f"Received event: {json.dumps(event)}")
    
    try:
        # Increment the counter
        new_count = increment_count()
        
        # Prepare successful response
        response_body = {
            'count': new_count,
            'message': 'Visitor count updated successfully'
        }
        
        # Return response with CORS headers
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',  # Update this to your domain in production
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST, OPTIONS'
            },
            'body': json.dumps(response_body, cls=DecimalEncoder)
        }
        
    except Exception as e:
        # Log the error
        print(f"Error in lambda_handler: {str(e)}")
        
        # Return error response
        error_response = {
            'error': 'Failed to update visitor count',
            'details': str(e)
        }
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST, OPTIONS'
            },
            'body': json.dumps(error_response)
        }

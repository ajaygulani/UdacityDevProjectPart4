import json
import os
import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

def lambda_handler(event, context):
    body = json.loads(event['body'])
    date = body['date']
    task_description = body['task_description']

    table.delete_item(Key={'date': date, 'task_description': task_description})

    return {
        'statusCode': 200,
        'body': json.dumps({'environment': os.environ['ENVIRONMENT'], 'message': 'Task deleted successfully'})
    }

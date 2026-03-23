import json
import os
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

def lambda_handler(event, context):
    body = json.loads(event['body'])
    date = body['date']
    task_description = body['task_description']

    table.put_item(Item={'date': date, 'task_description': task_description})

    return {
        'statusCode': 201,
        'body': json.dumps({'environment': os.environ['ENVIRONMENT'], 'message': 'Task created successfully'})
    }

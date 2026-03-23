import json
import os
import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

def lambda_handler(event, context):
    date = (event.get('queryStringParameters') or {}).get('date')

    if date:
        response = table.query(KeyConditionExpression=Key('date').eq(date))
    else:
        response = table.scan()

    return {
        'statusCode': 200,
        'body': json.dumps({
            'environment': os.environ['ENVIRONMENT'],
            'VersionNumber': context.function_version,
            'tasks': response['Items']
        })
    }

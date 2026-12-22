import json
import os
import urllib3
from typing import Dict, Any, List, Optional

SPACELIFT_ENDPOINT = os.environ['SPACELIFT_ENDPOINT']

API_KEY_USER_MUTATION = """
mutation ApiKeyUser($id: ID!, $secret: String!) {
    apiKeyUser(id: $id, secret: $secret) {
        jwt
    }
}
"""

STACKS_QUERY = """
query GetAllStacks {
    stacks {
        id
        name
        state
        autodeploy
        administrative
        repository
        branch
        space
        labels
        runs {
            state
            triggeredBy
        }
        entityCount
    }
}
"""

TRIGGER_RUN_MUTATION = """
mutation TriggerRun($stack: ID!) {
    runTrigger(stack: $stack) {
        id
    }
}
"""

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Spacelift Lambda

    Runs one of the operations the plugin needs against the Spacelift API.
    Reads credentials from headers and the operation from the request body.
    """
    try:
        # API Gateway can transform header names to lowercase
        headers = {name.lower(): value for name, value in (event.get('headers') or {}).items()}
        api_key_id = headers.get('x-spacelift-key-id')
        api_key_secret = headers.get('x-spacelift-key-secret')

        if not api_key_id or not api_key_secret:
            return build_response(400, {
                'error': 'Missing required headers: x-spacelift-key-id, x-spacelift-key-secret'
            })

        request = json.loads(event.get('body') or '{}')
        operation = request.get('operation')

        if operation == 'stacks':
            token = get_spacelift_jwt_token(api_key_id, api_key_secret)
            return build_response(200, {'endpoint': SPACELIFT_ENDPOINT, 'stacks': get_stacks(token)})

        if operation == 'triggerRun':
            token = get_spacelift_jwt_token(api_key_id, api_key_secret)
            return build_response(200, {'runId': trigger_run(token, request.get('stackId'))})

        return build_response(400, {'error': 'Unknown operation, expected one of: stacks, triggerRun'})

    except Exception as error:
        print(f'Error calling Spacelift API: {error}')

        return build_response(500, {
            'error': 'Failed to call Spacelift API',
            'details': str(error)
        })

def build_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': 'https://spacelift.io',
            'Access-Control-Allow-Headers': 'Content-Type,x-spacelift-key-id,x-spacelift-key-secret'
        },
        'body': json.dumps(body)
    }

def get_spacelift_jwt_token(key_id: str, key_secret: str) -> str:
    """Exchange a Spacelift API key for a JWT token"""
    user = call_spacelift(API_KEY_USER_MUTATION, {'id': key_id, 'secret': key_secret})['apiKeyUser']
    if user is None:
        raise Exception('Invalid Spacelift API credentials - authentication failed')

    return user['jwt']

def get_stacks(token: str) -> List[Dict[str, Any]]:
    """List all stacks, with metrics in place of their runs"""
    stacks = call_spacelift(STACKS_QUERY, {}, token)['stacks']
    for stack in stacks:
        stack['metrics'] = calculate_metrics(stack.pop('runs'), stack.pop('entityCount'))

    return stacks

def calculate_metrics(runs: List[Dict[str, Any]], resource_count: int) -> Dict[str, Any]:
    # Spacelift returns the most recent run first
    last_run = runs[0] if runs else {}
    states = [run['state'] for run in runs]

    return {
        'totalRuns': len(runs),
        'successfulRuns': states.count('FINISHED'),
        'failedRuns': states.count('FAILED'),
        'lastRunState': last_run.get('state', 'UNKNOWN'),
        'lastTriggeredBy': last_run.get('triggeredBy'),
        'resourceCount': resource_count
    }

def trigger_run(token: str, stack_id: str) -> str:
    """Trigger a run on a stack and return its ID"""
    return call_spacelift(TRIGGER_RUN_MUTATION, {'stack': stack_id}, token)['runTrigger']['id']

def call_spacelift(query: str, variables: Dict[str, Any], token: Optional[str] = None) -> Dict[str, Any]:
    """Send a GraphQL request to Spacelift and return its data"""
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'

    http = urllib3.PoolManager()
    response = http.request(
        'POST',
        f'{SPACELIFT_ENDPOINT}/graphql',
        headers=headers,
        body=json.dumps({'query': query, 'variables': variables})
    )

    if response.status != 200:
        raise Exception(f'Spacelift API returned HTTP {response.status}: {response.data.decode()}')

    result = json.loads(response.data)
    if result.get('errors'):
        error_messages = [error.get('message', 'Unknown error') for error in result['errors']]
        raise Exception(f'Spacelift GraphQL errors: {"; ".join(error_messages)}')

    return result['data']

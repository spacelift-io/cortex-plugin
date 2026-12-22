import json
import os
import sys
import unittest
from unittest import mock

os.environ['SPACELIFT_ENDPOINT'] = 'https://configured.example.com'
# src/ is zipped into the Lambda, so keep __pycache__ out of it
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import lambda_function

STACK = {
    'id': 'my-stack',
    'runs': [
        {'state': 'FAILED', 'triggeredBy': 'bob'},
        {'state': 'FINISHED', 'triggeredBy': 'alice'},
    ],
    'entityCount': 3,
}


def fake_request(method, url, headers, body):
    query = json.loads(body)['query']
    if 'apiKeyUser' in query:
        data = {'apiKeyUser': {'jwt': 'session-token'}}
    elif 'runTrigger' in query:
        data = {'runTrigger': {'id': 'my-run'}}
    else:
        data = {'stacks': [dict(STACK)]}
    return mock.Mock(status=200, data=json.dumps({'data': data}).encode())


class LambdaHandlerTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch('urllib3.PoolManager.request', side_effect=fake_request)
        self.request = patcher.start()
        self.addCleanup(patcher.stop)

    def call(self, body):
        response = lambda_function.lambda_handler({
            'headers': {
                'X-Spacelift-Key-Id': 'id',
                'X-Spacelift-Key-Secret': 'secret',
                'X-Spacelift-Endpoint': 'https://other.example.com',
            },
            'body': json.dumps(body),
        }, None)
        self.assertNotIn('session-token', json.dumps(response))
        return response['statusCode'], json.loads(response['body'])

    def test_stacks(self):
        status, body = self.call({'operation': 'stacks'})

        self.assertEqual(status, 200)
        self.assertEqual(body, {
            'endpoint': 'https://configured.example.com',
            'stacks': [{
                'id': 'my-stack',
                'metrics': {
                    'totalRuns': 2,
                    'successfulRuns': 1,
                    'failedRuns': 1,
                    'lastRunState': 'FAILED',
                    'lastTriggeredBy': 'bob',
                    'resourceCount': 3,
                },
            }],
        })
        self.assertEqual(
            {call.args[1] for call in self.request.call_args_list},
            {'https://configured.example.com/graphql'},
        )

    def test_trigger_run(self):
        self.assertEqual(self.call({'operation': 'triggerRun', 'stackId': 'my-stack'}), (200, {'runId': 'my-run'}))

    def test_other_requests_are_refused(self):
        for body in ({}, {'operation': 'contextCreate'}, {'query': '{ viewer { id } }'}):
            status, _ = self.call(body)
            self.assertEqual(status, 400)
        self.request.assert_not_called()


if __name__ == '__main__':
    unittest.main()

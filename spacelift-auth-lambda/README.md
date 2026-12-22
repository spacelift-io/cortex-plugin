# Spacelift Auth Lambda

A simple AWS Lambda function that calls the Spacelift GraphQL API for the Cortex plugin.

## Architecture

```
Cortex Plugin -> Cortex Proxy -> API Gateway -> Lambda -> Spacelift API
```

The Lambda function:
1. Receives Spacelift credentials via headers
2. Runs the requested operation against the Spacelift GraphQL API
3. Returns the result

## Files Structure

```
spacelift-auth-lambda/
├── src/
│   ├── lambda_function.py    # Main Lambda function
│   └── requirements.txt      # Python dependencies (none needed)
├── test/
│   └── test_lambda_function.py
├── terraform/
│   └── main.tf              # Complete infrastructure setup
├── deploy.sh                # Deployment script
└── README.md               # This file
```

## Deployment

### Prerequisites

- AWS CLI configured with appropriate credentials
- Terraform installed
- IAM permissions for Lambda, API Gateway, CloudWatch, and IAM

### Quick Deploy

```bash
./deploy.sh
```

### Manual Deploy

Terraform asks for `spacelift_endpoint`, the URL of your Spacelift account.

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

## Usage

### API Endpoint

After deployment, you'll get an API Gateway URL like:
```
https://xxxxxxxxxx.execute-api.us-east-1.amazonaws.com/prod/auth
```

### Request Format

The `operation` in the body is one of:

- `stacks`: lists all stacks with their metrics
- `triggerRun`: triggers a run on the stack given in `stackId`

```bash
curl -X POST https://your-api-gateway-url.amazonaws.com/prod/auth \
  -H "x-spacelift-key-id: your-api-key-id" \
  -H "x-spacelift-key-secret: your-api-key-secret" \
  -d '{"operation": "triggerRun", "stackId": "your-stack-id"}'
```

### Response Format

`stacks`:

```json
{
  "endpoint": "https://your-account.app.spacelift.io",
  "stacks": [
    {
      "id": "your-stack-id",
      "name": "Your stack",
      "state": "FINISHED",
      "autodeploy": false,
      "administrative": false,
      "repository": "your-repository",
      "branch": "main",
      "space": "root",
      "labels": [],
      "metrics": {
        "totalRuns": 2,
        "successfulRuns": 1,
        "failedRuns": 1,
        "lastRunState": "FINISHED",
        "lastTriggeredBy": "someone",
        "resourceCount": 3
      }
    }
  ]
}
```

`triggerRun`:

```json
{
  "runId": "01JABCDEFGHJKMNPQRSTVWXYZ0"
}
```

## Cortex Integration

Set up a Cortex proxy with the following configuration:

```yaml
proxy:
  url_pattern: "https://your-api-gateway-id.execute-api.us-east-1.amazonaws.com/prod/auth"
  headers:
    x-spacelift-key-id: "YOUR_SPACELIFT_API_KEY_ID"
    x-spacelift-key-secret: "YOUR_SPACELIFT_API_KEY_SECRET"
```

## Security

- **No credentials stored**: Lambda function is stateless and doesn't store credentials
- **Fixed operations**: The function only runs the operations listed above
- **CORS enabled**: Supports browser-based requests from Cortex
- **CloudWatch logging**: Errors are logged for monitoring

## Cost

- **Lambda**: ~$0.0000166 per request (first 1M requests free per month)
- **API Gateway**: ~$3.50 per million requests
- **CloudWatch**: Minimal logging costs

Estimated cost for 10,000 requests/month: **< $0.10**

## Cleanup

To remove all resources:

```bash
cd terraform
terraform destroy
```

## Troubleshooting

### Common Issues

1. **Permission Errors**: Ensure AWS credentials have Lambda, API Gateway, and IAM permissions
2. **CORS Issues**: The Lambda includes CORS headers, but ensure your browser allows the requests
3. **Authentication Errors**: Check that Spacelift credentials are correct and have appropriate permissions

### Logs

View Lambda logs:
```bash
aws logs tail /aws/lambda/spacelift-auth-lambda --follow
```

### Testing

Run the unit tests (needs `urllib3`):
```bash
python3 -m unittest discover test
```

Test the Lambda directly:
```bash
aws lambda invoke \
  --function-name spacelift-auth-lambda \
  --payload '{"headers":{"x-spacelift-key-id":"test","x-spacelift-key-secret":"test"},"body":"{\"operation\":\"stacks\"}"}' \
  response.json
```
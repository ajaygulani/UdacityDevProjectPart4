# Project Part 3 — Updating and Validating Stack Changes

## What Change Was Made

Two changes were made to the application:

**1. New DELETE endpoint (required)**
A new Lambda function `TaskDeleteFunction` was added that deletes a task from DynamoDB when `date` and `task_description` are provided in the request body. These two fields form the composite primary key of the table (HASH + RANGE), so both are required to identify the item to delete.

**2. Updated GET endpoint to filter by date (optional)**
The existing `TaskGetFunction` was updated to accept an optional `date` query parameter. When provided, it uses a DynamoDB `query` against the HASH key instead of a full `scan`, returning only tasks for that date.

---

## SAM Template Changes

`template.yaml` was updated with the following:

- Added `TaskDeleteFunction` resource wired to `DELETE /task` on the existing `TaskAPI`, with `DynamoDBCrudPolicy`
- Added `TaskApiEndpointGetByDateTest` output with a sample `curl` command for the updated GET behavior
- Added `TaskApiEndpointDeleteTest` output with a sample `curl` command for the new DELETE endpoint

New resource added:
```yaml
TaskDeleteFunction:
  Type: AWS::Serverless::Function
  Properties:
    CodeUri: src/delete_function/
    Policies:
      - DynamoDBCrudPolicy:
          TableName: !Ref TasksTable
    Events:
      DeleteTask:
        Type: Api
        Properties:
          RestApiId: !Ref TaskAPI
          Path: /task
          Method: delete
```

---

## Lambda Source Code

| File | Description |
|---|---|
| `src/delete_function/app.py` | New — deletes a task by `date` + `task_description` |
| `src/get_function/app.py` | Updated — accepts optional `date` query param to filter results |

---

## Test Events

Test event files are stored in the `events/` folder. The `date` and `task_description` values are consistent across all files so you can POST first, then GET/filter/delete the same item.

| File | Function | Validates |
|---|---|---|
| `post_create_task.json` | `TaskPostFunction` | Existing — creates a task |
| `get_all_tasks.json` | `TaskGetFunction` | Existing — returns all tasks |
| `get_tasks_by_date.json` | `TaskGetFunction` | Updated — filters tasks by `date` query param |
| `delete_task.json` | `TaskDeleteFunction` | New — deletes a task by `date` + `task_description` |

### How to Run Test Events Locally

**Step 1 — Build the SAM application**
```bash
sam build
```

**Step 2 — Create the environment variables file**

Create `events/env.json` with the deployed DynamoDB table name:
```json
{
  "TaskGetFunction": {
    "TABLE_NAME": "task_table_dev",
    "ENVIRONMENT": "dev"
  },
  "TaskPostFunction": {
    "TABLE_NAME": "task_table_dev",
    "ENVIRONMENT": "dev"
  },
  "TaskDeleteFunction": {
    "TABLE_NAME": "task_table_dev",
    "ENVIRONMENT": "dev"
  }
}
```
> Note: Verify the correct DynamoDB table name by running `aws dynamodb list-tables --region us-east-1`

**Step 3 — Invoke functions locally**
```bash
sam local invoke TaskPostFunction --event events/post_create_task.json --env-vars events/env.json
sam local invoke TaskGetFunction --event events/get_all_tasks.json --env-vars events/env.json
sam local invoke TaskGetFunction --event events/get_tasks_by_date.json --env-vars events/env.json
sam local invoke TaskDeleteFunction --event events/delete_task.json --env-vars events/env.json
```

---

## How the Staging Stack Was Updated

**Step 1 — Build**
```bash
sam build
```

**Step 2 — Deploy to the existing dev stack**
```bash
sam deploy --parameter-overrides Env=dev TableName=task_table_dev
```

The deploy targets the existing stack `Project-part-3-dev`. CloudFormation detected it as an update to an existing stack — confirmed by the `UPDATE_IN_PROGRESS` → `UPDATE_COMPLETE` events in the changeset output (see `output.txt`).

Deploy configuration used (from `samconfig.toml`):
- Stack name: `Project-part-3-dev`
- Region: `us-east-1`
- S3 bucket: `aws-sam-cli-managed-default-samclisourcebucket-wu1bk1lmeeho`
- Parameter overrides: `Env=dev`, `TableName=task_table_dev`

---

## Staging API Endpoint

```
https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/
```

---

## Evidence of Stack Update (not a new deployment)

From `output.txt`, the CloudFormation events confirm this was an update to an existing stack:

```
UPDATE_IN_PROGRESS   AWS::CloudFormation::Stack   Project-part-3-dev   User Initiated
UPDATE_COMPLETE      AWS::CloudFormation::Stack   Project-part-3-dev   -
```

The stack `Project-part-3-dev` already existed from a prior deployment and was updated in place.

---

## Validated Behavior — Example Requests and Responses

Full output is captured in `output-api.txt`. Summary below:

**POST — Create a task**
```bash
curl -X POST https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/ \
  -d '{"date": "2024-05-01", "task_description": "test task"}'
```
```json
{"environment": "dev", "message": "Task created successfully"}
```

**GET — All tasks**
```bash
curl -X GET https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/
```
```json
{
  "environment": "dev",
  "tasks": [
    {"date": "2024-05-01", "task_description": "test task"},
    {"date": "2024-05-01", "task_description": "test task 1"},
    {"date": "2024-05-01", "task_description": "test task 2"},
    {"date": "2025-05-01", "task_description": "test task 1"},
    {"date": "2025-05-01", "task_description": "test task 2"}
  ]
}
```

**GET — Filter by date (updated behavior)**
```bash
curl -X GET 'https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/?date=2024-05-01'
```
```json
{
  "environment": "dev",
  "tasks": [
    {"date": "2024-05-01", "task_description": "test task"},
    {"date": "2024-05-01", "task_description": "test task 1"},
    {"date": "2024-05-01", "task_description": "test task 2"}
  ]
}
```

**DELETE — Delete a task (new behavior)**
```bash
curl -X DELETE https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/ \
  -d '{"date": "2024-05-01", "task_description": "test task"}'
```
```json
{"environment": "dev", "message": "Task deleted successfully"}
```

---

## Repeating This Update Process

To reproduce these changes on a new stack or environment:

1. Clone the repository
2. Ensure AWS credentials are configured: `aws configure`
3. Install SAM CLI: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html
4. Build: `sam build`
5. Deploy (first time use `--guided`, subsequent deploys use saved config):
   ```bash
   sam deploy --guided
   # or for a specific environment:
   sam deploy --parameter-overrides Env=staging TableName=task_table_staging
   ```
6. Use the endpoint URLs from the CloudFormation Outputs to validate each method
7. To test locally before deploying, follow the **Test Events** section above

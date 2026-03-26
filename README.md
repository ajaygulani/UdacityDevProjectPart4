# Project Part 4 — Lambda Versioning, Canary Deployments, and Automatic Rollback

## What Changed in This Part

The `TaskGetFunction` was updated to support safe, controlled deployments using Lambda versioning, a canary deployment strategy, and automatic rollback via CloudWatch Alarms.

---

## Changes Made

### 1. `VersionNumber` added to `src/get_function/app.py`

```python
'VersionNumber': context.function_version
```

Added to the GET response so every API call reports which Lambda version handled the request. This makes it easy to verify the canary split is working — you can see traffic alternating between the old and new version in real time.

---

### 2. `AutoPublishAlias: live` added to `TaskGetFunction`

```yaml
AutoPublishAlias: live
```

On every deploy where code or configuration changes, SAM automatically calls `PublishVersion` to create a new immutable numbered version (e.g. `1`, `2`, `3`…) and points the `live` alias to it. The version is immutable — its code and config are frozen at publish time.

---

### 3. `DeploymentPreference: Canary10Percent5Minutes` added to `TaskGetFunction`

```yaml
DeploymentPreference:
  Type: Canary10Percent5Minutes
  Alarms:
    - !Ref TaskGetFunctionErrorAlarm
```

SAM wires up CodeDeploy behind the scenes to manage the alias shift automatically:
- On deploy, 10% of traffic is routed to the new version for 5 minutes
- If no alarms fire, CodeDeploy shifts the remaining 90% to the new version automatically
- If an alarm fires, CodeDeploy rolls the `live` alias back to the previous version — no manual action needed

---

### 4. `TaskGetFunctionErrorAlarm` added as a new resource

```yaml
TaskGetFunctionErrorAlarm:
  Type: AWS::CloudWatch::Alarm
  Properties:
    AlarmName: TaskGetFunction-Errors
    MetricName: Errors
    Namespace: AWS/Lambda
    Statistic: Sum
    Period: 60
    EvaluationPeriods: 1
    Threshold: 1
    ComparisonOperator: GreaterThanOrEqualToThreshold
    Dimensions:
      - Name: FunctionName
        Value: !Ref TaskGetFunction
```

If even a single Lambda error is recorded in any 60-second window during the canary period, the alarm fires and CodeDeploy immediately rolls back the `live` alias to the previous version.

---

## How the Active Production Alias Is Updated Without Deleting or Recreating the Function

Lambda aliases are pointers to specific published versions. Moving an alias is an in-place update — the function itself is never deleted or recreated.

**Via AWS CLI (immediate full cutover)**
```bash
aws lambda update-alias \
  --function-name <TaskGetFunction-name> \
  --name live \
  --function-version <new-version-number> \
  --region us-east-1
```

**Via SAM redeploy (recommended — tracked in source control)**
```bash
sam build
sam deploy --parameter-overrides Env=dev TableName=task_table_dev
```

SAM + CodeDeploy handles the alias shift automatically according to the `DeploymentPreference` type.

---

## Verifying the Canary Split

During the 5-minute canary window, repeatedly calling the GET endpoint shows `VersionNumber` alternating between the old and new version, confirming the 10/90 traffic split is active:

```bash
curl -X GET https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/
{"environment": "dev", "VersionNumber": "2", "tasks": [...]}

curl -X GET https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/
{"environment": "dev", "VersionNumber": "3", "tasks": [...]}

curl -X GET https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/
{"environment": "dev", "VersionNumber": "3", "tasks": [...]}

curl -X GET https://o9nsbjqnpe.execute-api.us-east-1.amazonaws.com/dev/task/
{"environment": "dev", "VersionNumber": "2", "tasks": [...]}
```

Version `3` is the new canary version receiving ~10% of traffic. Version `2` is the previously approved version receiving ~90%.

---

## Automatic Rollback — Evidence

When the `TaskGetFunction-Errors` alarm fires during a deployment, CodeDeploy stops the canary and rolls the `live` alias back. The following CloudFormation events confirm this behaviour:

```
UPDATE_IN_PROGRESS   AWS::Lambda::Alias   TaskGetFunctionAliaslive   CodeDeploy deployment started: d-QH4Z0YSJI
UPDATE_IN_PROGRESS   AWS::Lambda::Alias   TaskGetFunctionAliaslive   CodeDeploy rollback deployment started: d-6RNTDKSJI
UPDATE_FAILED        AWS::Lambda::Alias   TaskGetFunctionAliaslive   d-QH4Z0YSJI failed. One or more alarms have been
                                                                     activated: <TaskGetFunction-Errors>
```

The `live` alias was automatically reverted to the previous version. No manual intervention was required.

---

## SAM Template Summary

| Resource | Type | Purpose |
|---|---|---|
| `TaskGetFunction` | `AWS::Serverless::Function` | GET Lambda with canary deployment and auto-publish |
| `TaskGetFunctionErrorAlarm` | `AWS::CloudWatch::Alarm` | Triggers rollback if any Lambda error occurs during canary |

Key properties on `TaskGetFunction`:
```yaml
AutoPublishAlias: live
DeploymentPreference:
  Type: Canary10Percent5Minutes
  Alarms:
    - !Ref TaskGetFunctionErrorAlarm
```

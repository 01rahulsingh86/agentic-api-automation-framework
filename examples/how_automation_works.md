# How the Framework Automates Testing

## Input: Just Your API Specification

You provide only:
```json
{
  "paths": {
    "/users": {
      "get": {"responses": {"200": {"description": "Success"}}},
      "post": {
        "requestBody": {
          "schema": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "email": {"type": "string"}}
          }
        }
      }
    }
  }
}
```

## Output: Complete Test Automation

### 1. Planner Agent Automatically Creates:

#### Functional Tests:
```json
{
  "test_cases": [
    {
      "id": "get_users_positive",
      "name": "Positive test for GET /users",
      "method": "GET",
      "endpoint": "/users",
      "test_data": {},
      "assertions": [{"type": "status_code", "expected": [200]}]
    },
    {
      "id": "get_users_negative", 
      "name": "Negative test for GET /users",
      "method": "GET",
      "endpoint": "/users",
      "test_data": {"invalid": "data"},
      "assertions": [{"type": "status_code", "expected": [400, 401, 403, 404]}]
    },
    {
      "id": "post_users_positive",
      "name": "Positive test for POST /users", 
      "method": "POST",
      "endpoint": "/users",
      "test_data": {"name": "John Doe", "email": "john@example.com"},
      "assertions": [{"type": "status_code", "expected": [201]}]
    }
  ]
}
```

#### Performance Tests:
```json
{
  "performance_tests": [
    {
      "id": "perf_get_users",
      "type": "performance",
      "load_config": {
        "concurrent_users": 10,
        "duration": 60
      },
      "assertions": [
        {"type": "response_time", "expected": {"max": 2000}},
        {"type": "throughput", "expected": {"min": 100}}
      ]
    }
  ]
}
```

#### Security Tests:
```json
{
  "security_tests": [
    {
      "id": "sec_auth_get_users",
      "type": "security", 
      "test_scenarios": [
        {"name": "no_auth", "remove_auth": true},
        {"name": "invalid_token", "auth": "Bearer invalid"}
      ]
    }
  ]
}
```

### 2. Executor Agent Automatically:

- ✅ Generates test data from schemas
- ✅ Executes all tests in optimal order
- ✅ Handles authentication flows
- ✅ Measures performance metrics
- ✅ Validates responses
- ✅ Handles errors gracefully

### 3. Reporter Agent Automatically:

- ✅ Analyzes test results
- ✅ Generates performance reports
- ✅ Identifies failure patterns
- ✅ Creates recommendations
- ✅ Exports multiple formats (JSON, HTML, JUnit)

## What You Configure (Optional):

### Test Configuration:
```json
{
  "base_url": "https://api.yourapp.com",
  "concurrent_users": 5,
  "auth_token": "your-token-here"
}
```

### Requirements:
```json
{
  "performance_testing": {"enabled": true},
  "security_testing": {"enabled": true},
  "functional_testing": {"coverage_threshold": 80}
}
```

## Zero Manual Test Writing Required!

You never need to write:
❌ Individual test functions
❌ Test data generation
❌ Assertion code  
❌ Performance test setup
❌ Security test scenarios
❌ Report generation

The framework handles everything automatically!

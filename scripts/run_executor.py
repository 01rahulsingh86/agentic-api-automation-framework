#!/usr/bin/env python3
"""
Script to run the Executor Agent independently
Used in GitLab CI/CD pipeline
"""

import json
import sys
import os
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from agents.executor_agent import ExecutorAgent


def main():
    """Run the Executor Agent"""
    
    # Load configuration
    config_path = os.getenv("EXECUTOR_CONFIG", "config/executor_config.json")
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        config = {
            "base_url": os.getenv("API_BASE_URL", "http://localhost:8000"),
            "concurrent_users": int(os.getenv("CONCURRENT_USERS", "10")),
            "test_delay": float(os.getenv("TEST_DELAY", "0.1")),
            "timeout": int(os.getenv("REQUEST_TIMEOUT", "30"))
        }
    
    # Initialize agent
    executor = ExecutorAgent(config)
    
    # Load test plan
    artifacts_dir = os.getenv("ARTIFACTS_DIR", "artifacts")
    test_plan_path = os.path.join(artifacts_dir, "test_plan.json")
    
    if not os.path.exists(test_plan_path):
        print(f"Error: Test plan file not found: {test_plan_path}")
        sys.exit(1)
    
    with open(test_plan_path, 'r') as f:
        test_plan = json.load(f)
    
    # Prepare execution config
    execution_config = {
        "environment": os.getenv("TEST_ENVIRONMENT", "test"),
        "auth_token": os.getenv("API_AUTH_TOKEN"),
        "continue_on_failure": os.getenv("CONTINUE_ON_FAILURE", "false").lower() == "true"
    }
    
    # Run executor
    input_data = {
        "test_plan": test_plan,
        "execution_config": execution_config
    }
    
    result = executor.process(input_data)
    
    if result.get("error"):
        print(f"Executor agent failed: {result['error']}")
        sys.exit(1)
    
    # Save execution results
    execution_results_path = os.path.join(artifacts_dir, "execution_results.json")
    with open(execution_results_path, 'w') as f:
        json.dump(result["execution_results"], f, indent=2)
    
    print(f"Execution results saved to: {execution_results_path}")
    
    # Generate JUnit report for GitLab
    execution_results = result["execution_results"]
    summary = execution_results["summary"]
    test_results = execution_results["test_results"]
    
    junit_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<testsuites tests="{summary['total']}" failures="{summary['failed']}" time="{summary['total_execution_time']:.3f}">
  <testsuite name="API Tests" tests="{summary['total']}" failures="{summary['failed']}" time="{summary['total_execution_time']:.3f}">
'''
    
    for test in test_results:
        status = "passed" if test["passed"] else "failed"
        junit_xml += f'''    <testcase classname="{test['test_type']}" name="{test['test_name']}" time="{test['execution_time']:.3f}">
'''
        
        if not test["passed"]:
            if "error" in test:
                junit_xml += f'      <failure message="{test["error"]}"></failure>\n'
            else:
                junit_xml += '      <failure message="Test failed assertions"></failure>\n'
        
        junit_xml += '    </testcase>\n'
    
    junit_xml += '''  </testsuite>
</testsuites>'''
    
    reports_dir = os.getenv("REPORTS_DIR", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    
    junit_path = os.path.join(reports_dir, "test_results.xml")
    with open(junit_path, 'w') as f:
        f.write(junit_xml)
    
    print(f"JUnit report saved to: {junit_path}")
    print(f"Executor completed successfully:")
    print(f"  Total tests: {summary['total']}")
    print(f"  Passed: {summary['passed']}")
    print(f"  Failed: {summary['failed']}")
    print(f"  Success rate: {summary['success_rate']:.1f}%")
    
    # Exit with error code if any tests failed
    if summary['failed'] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()

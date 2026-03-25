#!/usr/bin/env python3
"""
Script to run the Planner Agent independently
Used in GitLab CI/CD pipeline
"""

import json
import sys
import os
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from agents.planner_agent import PlannerAgent


def main():
    """Run the Planner Agent"""
    
    # Load configuration
    config_path = os.getenv("PLANNER_CONFIG", "config/planner_config.json")
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        config = {}
    
    # Initialize agent
    planner = PlannerAgent(config)
    
    # Load API specification
    api_spec_path = os.getenv("API_SPEC_PATH", "examples/api_spec.json")
    if not os.path.exists(api_spec_path):
        print(f"Error: API specification file not found: {api_spec_path}")
        sys.exit(1)
    
    with open(api_spec_path, 'r') as f:
        api_spec = json.load(f)
    
    # Load test configuration
    test_config_path = os.getenv("TEST_CONFIG_PATH", "examples/test_config.json")
    test_config = {}
    if os.path.exists(test_config_path):
        with open(test_config_path, 'r') as f:
            test_config = json.load(f)
    
    # Load requirements
    requirements_path = os.getenv("REQUIREMENTS_PATH", "examples/requirements.json")
    requirements = {}
    if os.path.exists(requirements_path):
        with open(requirements_path, 'r') as f:
            requirements = json.load(f)
    
    # Run planner
    input_data = {
        "api_spec": api_spec,
        "test_config": test_config,
        "requirements": requirements
    }
    
    result = planner.process(input_data)
    
    if result.get("error"):
        print(f"Planner agent failed: {result['error']}")
        sys.exit(1)
    
    # Save test plan
    output_dir = os.getenv("ARTIFACTS_DIR", "artifacts")
    os.makedirs(output_dir, exist_ok=True)
    
    test_plan_path = os.path.join(output_dir, "test_plan.json")
    with open(test_plan_path, 'w') as f:
        json.dump(result["test_plan"], f, indent=2)
    
    print(f"Test plan saved to: {test_plan_path}")
    
    # Generate JUnit report for GitLab
    test_plan = result["test_plan"]
    junit_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<testsuites tests="1" failures="0" time="0.0">
  <testsuite name="Planner Agent" tests="1" failures="0" time="0.0">
    <testcase classname="Planning" name="Test Plan Generation" time="0.0">
      <system-out>Generated {len(test_plan['test_cases'])} test cases</system-out>
    </testcase>
  </testsuite>
</testsuites>'''
    
    reports_dir = os.getenv("REPORTS_DIR", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    
    junit_path = os.path.join(reports_dir, "planning_report.xml")
    with open(junit_path, 'w') as f:
        f.write(junit_xml)
    
    print(f"JUnit report saved to: {junit_path}")
    print(f"Planner completed successfully with {len(test_plan['test_cases'])} test cases")


if __name__ == "__main__":
    main()

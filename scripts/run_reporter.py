#!/usr/bin/env python3
"""
Script to run the Reporter Agent independently
Used in GitLab CI/CD pipeline
"""

import json
import sys
import os
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from agents.reporter_agent import ReporterAgent


def main():
    """Run the Reporter Agent"""
    
    # Load configuration
    config_path = os.getenv("REPORTER_CONFIG", "config/reporter_config.json")
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        config = {
            "report_formats": ["json", "html", "junit"],
            "output_dir": os.getenv("REPORTS_DIR", "reports")
        }
    
    # Initialize agent
    reporter = ReporterAgent(config)
    
    # Load execution results
    artifacts_dir = os.getenv("ARTIFACTS_DIR", "artifacts")
    execution_results_path = os.path.join(artifacts_dir, "execution_results.json")
    
    if not os.path.exists(execution_results_path):
        print(f"Error: Execution results file not found: {execution_results_path}")
        sys.exit(1)
    
    with open(execution_results_path, 'r') as f:
        execution_results = json.load(f)
    
    # Load test plan (optional)
    test_plan_path = os.path.join(artifacts_dir, "test_plan.json")
    test_plan = None
    if os.path.exists(test_plan_path):
        with open(test_plan_path, 'r') as f:
            test_plan = json.load(f)
    
    # Prepare report config
    report_config = {
        "include_recommendations": os.getenv("INCLUDE_RECOMMENDATIONS", "true").lower() == "true",
        "include_charts": os.getenv("INCLUDE_CHARTS", "false").lower() == "true"
    }
    
    # Run reporter
    input_data = {
        "execution_results": execution_results,
        "test_plan": test_plan,
        "report_config": report_config
    }
    
    result = reporter.process(input_data)
    
    if result.get("error"):
        print(f"Reporter agent failed: {result['error']}")
        sys.exit(1)
    
    # Save reports
    reports = result["reports"]
    reports_dir = config["output_dir"]
    
    print(f"Reports generated in: {reports_dir}")
    for format_name, report_info in reports.items():
        print(f"  {format_name.upper()}: {report_info['filename']}")
    
    # Generate final JUnit report for GitLab
    execution_summary = execution_results.get("summary", {})
    junit_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<testsuites tests="1" failures="0" time="0.0">
  <testsuite name="Reporter Agent" tests="1" failures="0" time="0.0">
    <testcase classname="Reporting" name="Test Report Generation" time="0.0">
      <system-out>Generated {len(reports)} report formats</system-out>
      <system-out>Total tests executed: {execution_summary.get('total', 0)}</system-out>
      <system-out>Success rate: {execution_summary.get('success_rate', 0):.1f}%</system-out>
    </testcase>
  </testsuite>
</testsuites>'''
    
    junit_path = os.path.join(reports_dir, "final_report.xml")
    with open(junit_path, 'w') as f:
        f.write(junit_xml)
    
    print(f"Final JUnit report saved to: {junit_path}")
    print("Reporter completed successfully")
    
    # Print summary
    if execution_summary:
        print(f"\n📊 Final Test Summary:")
        print(f"  Total tests: {execution_summary.get('total', 0)}")
        print(f"  Passed: {execution_summary.get('passed', 0)}")
        print(f"  Failed: {execution_summary.get('failed', 0)}")
        print(f"  Success rate: {execution_summary.get('success_rate', 0):.1f}%")


if __name__ == "__main__":
    main()

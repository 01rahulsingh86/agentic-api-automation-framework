#!/usr/bin/env python3
"""
HTML Report Analysis Demo
Shows how to convert HTML reports back to test cases and different formats
"""

import json
import sys
import os
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from agents.report_analyzer_agent import ReportAnalyzerAgent

def demonstrate_html_analysis():
    """Demonstrate HTML report analysis capabilities"""
    
    print("📊 HTML REPORT ANALYSIS DEMO")
    print("=" * 60)
    
    # Check if we have an HTML report to analyze
    html_reports = []
    reports_dir = Path("reports")
    
    if reports_dir.exists():
        html_files = list(reports_dir.glob("*.html"))
        html_reports = [str(f) for f in html_files if f.is_file()]
    
    if not html_reports:
        print("❌ No HTML reports found in 'reports/' directory")
        print("💡 Run the framework first to generate HTML reports:")
        print("   python orchestrator.py --api-spec examples/api_spec.json")
        return
    
    # Use the most recent HTML report
    latest_report = max(html_reports, key=os.path.getctime)
    print(f"📋 Analyzing HTML report: {latest_report}")
    
    # Initialize report analyzer
    analyzer = ReportAnalyzerAgent()
    
    # Analysis options
    analysis_options = {
        "generate_test_plan": True,
        "generate_allure": True,
        "generate_extent": True,
        "generate_postman": True,
        "extract_patterns": True,
        "generate_recommendations": True
    }
    
    # Analyze the HTML report
    input_data = {
        "html_report_path": latest_report,
        "analysis_options": analysis_options
    }
    
    result = analyzer.process(input_data)
    
    if result.get("error"):
        print(f"❌ Analysis failed: {result['error']}")
        return
    
    print(f"\n🎯 ANALYSIS RESULTS")
    print("-" * 40)
    
    # Show extracted test information
    test_cases = result["extracted_tests"]
    print(f"📊 Extracted {len(test_cases)} test cases:")
    
    passed_tests = [tc for tc in test_cases if tc.get("status") == "passed"]
    failed_tests = [tc for tc in test_cases if tc.get("status") == "failed"]
    
    print(f"   ✅ Passed: {len(passed_tests)}")
    print(f"   ❌ Failed: {len(failed_tests)}")
    print(f"   📈 Success Rate: {(len(passed_tests) / len(test_cases) * 100):.1f}%")
    
    # Show patterns
    patterns = result["patterns"]
    print(f"\n🔍 PATTERNS ANALYSIS:")
    print(f"   📋 Test Types: {dict(patterns['test_types'])}")
    print(f"   🌐 Endpoints: {dict(patterns['endpoints'])}")
    print(f"   📝 Methods: {dict(patterns['methods'])}")
    
    if patterns.get("failure_patterns"):
        print(f"   💥 Failure Patterns: {dict(patterns['failure_patterns'])}")
    
    # Show recommendations
    recommendations = result["recommendations"]
    if recommendations:
        print(f"\n💡 RECOMMENDATIONS:")
        for i, rec in enumerate(recommendations, 1):
            print(f"   {i}. {rec}")
    
    # Show converted formats
    converted = result["converted_formats"]
    print(f"\n🔄 CONVERTED FORMATS:")
    
    # Save converted formats to files
    output_dir = Path("report_analysis_output")
    output_dir.mkdir(exist_ok=True)
    
    # Save test plan
    if "test_plan" in converted:
        test_plan_file = output_dir / "extracted_test_plan.json"
        with open(test_plan_file, 'w') as f:
            json.dump(converted["test_plan"], f, indent=2)
        print(f"   📋 Test Plan: {test_plan_file}")
    
    # Save Allure format
    if "allure_tests" in converted:
        allure_file = output_dir / "allure_tests.json"
        with open(allure_file, 'w') as f:
            json.dump(converted["allure_tests"], f, indent=2)
        print(f"   🎪 Allure Format: {allure_file}")
    
    # Save Extent format
    if "extent_tests" in converted:
        extent_file = output_dir / "extent_report.json"
        with open(extent_file, 'w') as f:
            json.dump(converted["extent_tests"], f, indent=2)
        print(f"   📊 Extent Format: {extent_file}")
    
    # Save Postman collection
    if "postman_collection" in converted:
        postman_file = output_dir / "postman_collection.json"
        with open(postman_file, 'w') as f:
            json.dump(converted["postman_collection"], f, indent=2)
        print(f"   📮 Postman Collection: {postman_file}")
    
    # Show sample converted test case
    if test_cases:
        print(f"\n📝 SAMPLE CONVERTED TEST CASE:")
        sample_test = test_cases[0]
        print(json.dumps(sample_test, indent=2))
    
    print(f"\n🎉 ANALYSIS COMPLETE!")
    print(f"📁 All outputs saved to: {output_dir}")
    
    # Show how to use converted formats
    print(f"\n🚀 HOW TO USE CONVERTED FORMATS:")
    print(f"\n1. 📋 Re-run Tests with Extracted Plan:")
    print(f"   python orchestrator.py --test-plan {output_dir}/extracted_test_plan.json")
    
    print(f"\n2. 🎪 Generate Allure Reports:")
    print(f"   allure serve {output_dir}/allure_tests.json")
    
    print(f"\n3. 📊 Generate Extent Reports:")
    print(f"   # Use ExtentReports with the generated JSON file")
    
    print(f"\n4. 📮 Import to Postman:")
    print(f"   # Import {output_dir}/postman_collection.json into Postman")

if __name__ == "__main__":
    demonstrate_html_analysis()

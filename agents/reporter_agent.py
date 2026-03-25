"""
Reporter Agent - Responsible for generating test reports
"""

import json
import html.parser
from typing import Dict, Any, List
from datetime import datetime
from .base_agent import BaseAgent

def html_escape(text):
    """Simple HTML escape function"""
    return str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')


class ReporterAgent(BaseAgent):
    """Reporter agent that generates comprehensive test reports"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__("ReporterAgent", config)
        self.report_formats = config.get("report_formats", ["json", "html"]) if config else ["json", "html"]
        self.output_dir = config.get("output_dir", "./reports") if config else "./reports"
        
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate test reports from execution results
        
        Args:
            input_data: Contains execution_results from executor agent and optionally test_plan
            
        Returns:
            Dict containing report information and file paths
        """
        self.logger.info("Starting report generation process")
        
        if not self.validate_input(input_data, ["execution_results"]):
            return {"error": "Missing execution_results in input data"}
        
        execution_results = input_data["execution_results"]
        test_plan = input_data.get("test_plan")
        report_config = input_data.get("report_config", {})
        
        # Generate reports in different formats
        reports = {}
        
        if "json" in self.report_formats:
            reports["json"] = self._generate_json_report(execution_results, test_plan, report_config)
        
        if "html" in self.report_formats:
            reports["html"] = self._generate_html_report(execution_results, test_plan, report_config)
        
        if "junit" in self.report_formats:
            reports["junit"] = self._generate_junit_report(execution_results, test_plan, report_config)
        
        # Save state
        self.state["last_reports"] = reports
        self.state["report_timestamp"] = datetime.now().isoformat()
        
        result = {
            "status": "success",
            "reports": reports,
            "agent": self.name
        }
        
        self.logger.info(f"Reports generated in formats: {list(reports.keys())}")
        return result
    
    def _generate_json_report(self, execution_results: Dict[str, Any], 
                             test_plan: Dict[str, Any] = None, 
                             report_config: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate JSON format report"""
        
        report = {
            "report_metadata": {
                "generated_at": datetime.now().isoformat(),
                "report_format": "json",
                "framework_version": "1.0.0",
                "test_environment": execution_results["metadata"]["test_environment"],
                "base_url": execution_results["metadata"]["base_url"]
            },
            "test_plan_summary": self._extract_test_plan_summary(test_plan) if test_plan else None,
            "execution_summary": execution_results["summary"],
            "detailed_results": execution_results["test_results"],
            "analysis": self._generate_analysis(execution_results),
            "recommendations": self._generate_recommendations(execution_results)
        }
        
        # Save to file
        filename = f"{self.output_dir}/test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        self._save_report_to_file(report, filename)
        
        return {
            "format": "json",
            "filename": filename,
            "content": report
        }
    
    def _generate_html_report(self, execution_results: Dict[str, Any], 
                             test_plan: Dict[str, Any] = None, 
                             report_config: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate HTML format report"""
        
        html_content = self._build_html_report(execution_results, test_plan)
        
        # Save to file
        filename = f"{self.output_dir}/test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        self._save_report_to_file(html_content, filename)
        
        return {
            "format": "html",
            "filename": filename,
            "content": html_content
        }
    
    def _generate_junit_report(self, execution_results: Dict[str, Any], 
                              test_plan: Dict[str, Any] = None, 
                              report_config: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate JUnit XML format report for CI/CD integration"""
        
        junit_xml = self._build_junit_xml(execution_results)
        
        # Save to file
        filename = f"{self.output_dir}/junit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xml"
        self._save_report_to_file(junit_xml, filename)
        
        return {
            "format": "junit",
            "filename": filename,
            "content": junit_xml
        }
    
    def _extract_test_plan_summary(self, test_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Extract summary information from test plan"""
        if not test_plan:
            return None
        
        return {
            "created_at": test_plan["metadata"]["created_at"],
            "total_tests_planned": test_plan["metadata"]["total_tests"],
            "api_version": test_plan["metadata"]["api_version"],
            "test_environment": test_plan["metadata"]["test_environment"]
        }
    
    def _generate_analysis(self, execution_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate analysis of test results"""
        
        summary = execution_results["summary"]
        test_results = execution_results["test_results"]
        
        # Analyze by test type
        type_analysis = {}
        for test_type, stats in summary["by_type"].items():
            type_analysis[test_type] = {
                "success_rate": (stats["passed"] / stats["total"] * 100) if stats["total"] > 0 else 0,
                "total": stats["total"],
                "passed": stats["passed"],
                "failed": stats["failed"]
            }
        
        # Analyze failed tests
        failed_tests = [r for r in test_results if not r["passed"]]
        failure_patterns = self._analyze_failure_patterns(failed_tests)
        
        # Performance analysis
        performance_tests = [r for r in test_results if r["test_type"] == "performance"]
        performance_analysis = self._analyze_performance_results(performance_tests)
        
        return {
            "overall_success_rate": summary["success_rate"],
            "by_test_type": type_analysis,
            "failure_patterns": failure_patterns,
            "performance_analysis": performance_analysis,
            "execution_time_analysis": {
                "total_time": summary["total_execution_time"],
                "average_test_time": summary["avg_execution_time"],
                "slowest_tests": self._get_slowest_tests(test_results, 5)
            }
        }
    
    def _analyze_failure_patterns(self, failed_tests: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze common failure patterns"""
        
        if not failed_tests:
            return {"total_failures": 0, "patterns": []}
        
        # Group failures by type
        status_code_failures = []
        response_time_failures = []
        error_failures = []
        
        for test in failed_tests:
            if "error" in test:
                error_failures.append(test)
            else:
                # Check assertions
                for assertion in test.get("assertions", []):
                    if not assertion["passed"]:
                        if assertion["type"] == "status_code":
                            status_code_failures.append({
                                "test_id": test["test_id"],
                                "expected": assertion["expected"],
                                "actual": assertion["actual"]
                            })
                        elif assertion["type"] == "response_time":
                            response_time_failures.append({
                                "test_id": test["test_id"],
                                "expected": assertion["expected"],
                                "actual": assertion["actual"]
                            })
        
        patterns = []
        
        if status_code_failures:
            patterns.append({
                "type": "status_code_mismatch",
                "count": len(status_code_failures),
                "description": "Tests failed due to unexpected status codes",
                "examples": status_code_failures[:3]
            })
        
        if response_time_failures:
            patterns.append({
                "type": "response_time_exceeded",
                "count": len(response_time_failures),
                "description": "Tests failed due to slow response times",
                "examples": response_time_failures[:3]
            })
        
        if error_failures:
            patterns.append({
                "type": "execution_error",
                "count": len(error_failures),
                "description": "Tests failed due to execution errors",
                "examples": [{"test_id": test["test_id"], "error": test["error"]} for test in error_failures[:3]]
            })
        
        return {
            "total_failures": len(failed_tests),
            "patterns": patterns
        }
    
    def _analyze_performance_results(self, performance_tests: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze performance test results"""
        
        if not performance_tests:
            return {"total_performance_tests": 0}
        
        total_tests = len(performance_tests)
        passed_tests = sum(1 for t in performance_tests if t["passed"])
        
        # Aggregate performance metrics
        total_requests = 0
        avg_response_times = []
        throughputs = []
        
        for test in performance_tests:
            if "performance_metrics" in test:
                metrics = test["performance_metrics"]
                total_requests += metrics["total_requests"]
                avg_response_times.append(metrics["avg_response_time"])
                throughputs.append(metrics["throughput"])
        
        return {
            "total_performance_tests": total_tests,
            "passed_performance_tests": passed_tests,
            "performance_success_rate": (passed_tests / total_tests * 100) if total_tests > 0 else 0,
            "total_requests_sent": total_requests,
            "average_response_time": sum(avg_response_times) / len(avg_response_times) if avg_response_times else 0,
            "average_throughput": sum(throughputs) / len(throughputs) if throughputs else 0
        }
    
    def _get_slowest_tests(self, test_results: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
        """Get the slowest tests"""
        
        sorted_tests = sorted(test_results, key=lambda x: x["execution_time"], reverse=True)
        return [
            {
                "test_id": test["test_id"],
                "test_name": test["test_name"],
                "execution_time": test["execution_time"]
            }
            for test in sorted_tests[:limit]
        ]
    
    def _generate_recommendations(self, execution_results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on test results"""
        
        recommendations = []
        summary = execution_results["summary"]
        
        # Overall success rate recommendations
        if summary["success_rate"] < 80:
            recommendations.append("Overall success rate is below 80%. Review failed tests and fix critical issues.")
        elif summary["success_rate"] < 95:
            recommendations.append("Success rate is good but could be improved. Address remaining test failures.")
        
        # Performance recommendations
        if "by_type" in summary and "performance" in summary["by_type"]:
            perf_stats = summary["by_type"]["performance"]
            if perf_stats["failed"] > 0:
                recommendations.append("Some performance tests failed. Consider optimizing API response times or adjusting performance thresholds.")
        
        # Response time recommendations
        if summary["avg_execution_time"] > 2.0:
            recommendations.append("Average test execution time is high. Consider optimizing test data setup or API performance.")
        
        # Test coverage recommendations
        total_tests = summary["total"]
        if total_tests < 10:
            recommendations.append("Consider adding more test cases to improve API coverage.")
        
        return recommendations
    
    def _build_html_report(self, execution_results: Dict[str, Any], 
                          test_plan: Dict[str, Any] = None) -> str:
        """Build comprehensive HTML report"""
        
        summary = execution_results["summary"]
        analysis = self._generate_analysis(execution_results)
        recommendations = self._generate_recommendations(execution_results)
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>API Test Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .summary {{ margin: 20px 0; }}
        .pass {{ color: green; }}
        .fail {{ color: red; }}
        .test-case {{ border: 1px solid #ddd; margin: 10px 0; padding: 10px; }}
        .test-case.pass {{ border-left: 5px solid green; }}
        .test-case.fail {{ border-left: 5px solid red; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
        .recommendations {{ background-color: #fff3cd; padding: 15px; border-radius: 5px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>API Test Report</h1>
        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>Test Environment: {execution_results['metadata']['test_environment']}</p>
        <p>Base URL: {execution_results['metadata']['base_url']}</p>
    </div>
    
    <div class="summary">
        <h2>Test Summary</h2>
        <table>
            <tr><th>Metric</th><th>Value</th></tr>
            <tr><td>Total Tests</td><td>{summary['total']}</td></tr>
            <tr><td>Passed</td><td class="pass">{summary['passed']}</td></tr>
            <tr><td>Failed</td><td class="fail">{summary['failed']}</td></tr>
            <tr><td>Success Rate</td><td>{summary['success_rate']:.1f}%</td></tr>
            <tr><td>Total Execution Time</td><td>{summary['total_execution_time']:.2f}s</td></tr>
            <tr><td>Average Test Time</td><td>{summary['avg_execution_time']:.2f}s</td></tr>
        </table>
    </div>
    
    <div class="analysis">
        <h2>Test Analysis</h2>
        <h3>By Test Type</h3>
        <table>
            <tr><th>Test Type</th><th>Total</th><th>Passed</th><th>Failed</th><th>Success Rate</th></tr>
"""
        
        for test_type, stats in summary["by_type"].items():
            success_rate = (stats["passed"] / stats["total"] * 100) if stats["total"] > 0 else 0
            html += f"            <tr><td>{test_type}</td><td>{stats['total']}</td><td>{stats['passed']}</td><td>{stats['failed']}</td><td>{success_rate:.1f}%</td></tr>\n"
        
        html += """
        </table>
    </div>
    
    <div class="test-results">
        <h2>Detailed Test Results</h2>
"""
        
        for test in execution_results["test_results"]:
            status_class = "pass" if test["passed"] else "fail"
            status_text = "PASSED" if test["passed"] else "FAILED"
            
            html += f"""
        <div class="test-case {status_class}">
            <h3>{test['test_name']}</h3>
            <p><strong>Status:</strong> <span class="{status_class}">{status_text}</span></p>
            <p><strong>Type:</strong> {test['test_type']}</p>
            <p><strong>Endpoint:</strong> {test['method']} {test['endpoint']}</p>
            <p><strong>Execution Time:</strong> {test['execution_time']:.3f}s</p>
"""
            
            if not test["passed"] and "error" in test:
                html += f"            <p><strong>Error:</strong> {html_escape(test['error'])}</p>\n"
            
            html += "        </div>\n"
        
        if recommendations:
            html += """
    <div class="recommendations">
        <h2>Recommendations</h2>
        <ul>
"""
            for rec in recommendations:
                html += f"            <li>{html_escape(rec)}</li>\n"
            html += "        </ul>\n    </div>\n"
        
        html += """
</body>
</html>
"""
        
        return html
    
    def _build_junit_xml(self, execution_results: Dict[str, Any]) -> str:
        """Build JUnit XML report"""
        
        summary = execution_results["summary"]
        test_results = execution_results["test_results"]
        
        xml = f'<?xml version="1.0" encoding="UTF-8"?>\n'
        xml += f'<testsuites tests="{summary["total"]}" failures="{summary["failed"]}" time="{summary["total_execution_time"]:.3f}">\n'
        xml += f'  <testsuite name="API Tests" tests="{summary["total"]}" failures="{summary["failed"]}" time="{summary["total_execution_time"]:.3f}">\n'
        
        for test in test_results:
            status = "passed" if test["passed"] else "failed"
            xml += f'    <testcase classname="{test["test_type"]}" name="{test["test_name"]}" time="{test["execution_time"]:.3f}">\n'
            
            if not test["passed"]:
                if "error" in test:
                    xml += f'      <error message="{html_escape(test["error"])}"></error>\n'
                else:
                    failure_message = "Test failed assertions"
                    xml += f'      <failure message="{html_escape(failure_message)}"></failure>\n'
            
            xml += '    </testcase>\n'
        
        xml += '  </testsuite>\n'
        xml += '</testsuites>\n'
        
        return xml
    
    def _save_report_to_file(self, content: Any, filename: str):
        """Save report content to file"""
        import os
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        
        with open(filename, 'w', encoding='utf-8') as f:
            if isinstance(content, (dict, list)):
                json.dump(content, f, indent=2, ensure_ascii=False)
            else:
                f.write(str(content))
        
        self.logger.info(f"Report saved to {filename}")

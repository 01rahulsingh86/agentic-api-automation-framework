"""
Report Analyzer Agent - Converts HTML reports back to test cases
Can analyze existing HTML reports and extract test patterns
"""

import json
import re
from bs4 import BeautifulSoup
from typing import Dict, Any, List
from datetime import datetime
from .base_agent import BaseAgent


class ReportAnalyzerAgent(BaseAgent):
    """Agent that analyzes HTML reports and converts them back to test cases"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__("ReportAnalyzerAgent", config)
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze HTML report and extract test patterns
        
        Args:
            input_data: Contains html_report_path and analysis_options
            
        Returns:
            Dict containing extracted test cases and analysis
        """
        self.logger.info("Starting HTML report analysis")
        
        if not self.validate_input(input_data, ["html_report_path"]):
            return {"error": "Missing html_report_path in input data"}
        
        html_report_path = input_data["html_report_path"]
        analysis_options = input_data.get("analysis_options", {})
        
        # Parse HTML report
        try:
            with open(html_report_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Extract test information
            test_cases = self._extract_test_cases(soup, analysis_options)
            
            # Analyze patterns
            patterns = self._analyze_patterns(test_cases, analysis_options)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(test_cases, patterns)
            
            # Convert to different formats
            converted_tests = self._convert_to_formats(test_cases, analysis_options)
            
            result = {
                "status": "success",
                "source_report": html_report_path,
                "extracted_tests": test_cases,
                "patterns": patterns,
                "recommendations": recommendations,
                "converted_formats": converted_tests,
                "agent": self.name
            }
            
            self.logger.info(f"Successfully analyzed {len(test_cases)} test cases from HTML report")
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to analyze HTML report: {str(e)}")
            return {"error": str(e), "agent": self.name}
    
    def _extract_test_cases(self, soup: BeautifulSoup, options: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract test cases from HTML report"""
        test_cases = []
        
        # Find test result sections
        test_sections = soup.find_all('div', class_='test-case')
        
        for section in test_sections:
            try:
                # Extract test name and status
                name_elem = section.find('h3')
                test_name = name_elem.get_text(strip=True) if name_elem else "Unknown Test"
                
                # Extract status
                status_class = section.get('class', [])
                status = 'passed' if 'pass' in status_class else 'failed'
                
                # Extract test details
                details = {}
                detail_paragraphs = section.find_all('p')
                for p in detail_paragraphs:
                    text = p.get_text(strip=True)
                    if 'Type:' in text:
                        details['type'] = text.split('Type:')[1].strip()
                    elif 'Endpoint:' in text:
                        details['endpoint'] = text.split('Endpoint:')[1].strip()
                    elif 'Method:' in text:
                        details['method'] = text.split('Method:')[1].strip()
                    elif 'Execution Time:' in text:
                        time_str = text.split('Execution Time:')[1].strip().replace('s', '')
                        details['execution_time'] = float(time_str)
                
                # Extract error information if failed
                error_elem = section.find('p', string=lambda text: text and 'Error:' in text)
                if error_elem:
                    details['error'] = error_elem.get_text(strip=True)
                
                # Reconstruct test case
                test_case = {
                    "id": self._generate_test_id(details),
                    "name": test_name,
                    "type": details.get('type', 'functional'),
                    "status": status,
                    "endpoint": details.get('endpoint', ''),
                    "method": details.get('method', ''),
                    "execution_time": details.get('execution_time', 0.0),
                    "error": details.get('error', None)
                }
                
                test_cases.append(test_case)
                
            except Exception as e:
                self.logger.warning(f"Failed to parse test section: {str(e)}")
                continue
        
        return test_cases
    
    def _analyze_patterns(self, test_cases: List[Dict[str, Any]], options: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze patterns in extracted test cases"""
        patterns = {
            "test_types": {},
            "endpoints": {},
            "methods": {},
            "failure_patterns": {},
            "performance_metrics": {}
        }
        
        # Analyze test types
        for test_case in test_cases:
            test_type = test_case.get('type', 'unknown')
            patterns["test_types"][test_type] = patterns["test_types"].get(test_type, 0) + 1
            
            endpoint = test_case.get('endpoint', '')
            if endpoint:
                patterns["endpoints"][endpoint] = patterns["endpoints"].get(endpoint, 0) + 1
            
            method = test_case.get('method', '')
            if method:
                patterns["methods"][method] = patterns["methods"].get(method, 0) + 1
            
            # Analyze failures
            if test_case.get('status') == 'failed':
                error = test_case.get('error', 'Unknown error')
                patterns["failure_patterns"][error] = patterns["failure_patterns"].get(error, 0) + 1
            
            # Analyze performance
            exec_time = test_case.get('execution_time', 0)
            if exec_time > 0:
                if 'slow_tests' not in patterns["performance_metrics"]:
                    patterns["performance_metrics"]["slow_tests"] = []
                if exec_time > 2.0:  # Tests taking more than 2 seconds
                    patterns["performance_metrics"]["slow_tests"].append({
                        "name": test_case.get('name'),
                        "execution_time": exec_time
                    })
        
        return patterns
    
    def _generate_recommendations(self, test_cases: List[Dict[str, Any]], patterns: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        # Test coverage recommendations
        total_tests = len(test_cases)
        failed_tests = len([tc for tc in test_cases if tc.get('status') == 'failed'])
        success_rate = ((total_tests - failed_tests) / total_tests * 100) if total_tests > 0 else 0
        
        if success_rate < 90:
            recommendations.append(f"Success rate is {success_rate:.1f}%. Consider reviewing failed tests for common issues.")
        
        # Performance recommendations
        slow_tests = patterns.get("performance_metrics", {}).get("slow_tests", [])
        if slow_tests:
            avg_slow_time = sum(test["execution_time"] for test in slow_tests) / len(slow_tests)
            recommendations.append(f"Found {len(slow_tests)} slow tests (avg: {avg_slow_time:.2f}s). Consider performance optimization.")
        
        # Endpoint coverage recommendations
        endpoints = list(patterns.get("endpoints", {}).keys())
        if len(endpoints) < 5:
            recommendations.append(f"Only {len(endpoints)} endpoints tested. Consider expanding test coverage.")
        
        # Failure pattern recommendations
        failure_patterns = patterns.get("failure_patterns", {})
        if failure_patterns:
            most_common_error = max(failure_patterns.items(), key=lambda x: x[1])
            recommendations.append(f"Most common error: '{most_common_error[0]}' ({most_common_error[1]} occurrences). Investigate root cause.")
        
        return recommendations
    
    def _convert_to_formats(self, test_cases: List[Dict[str, Any]], options: Dict[str, Any]) -> Dict[str, Any]:
        """Convert extracted tests to different formats"""
        converted = {}
        
        # Convert to test plan format
        if options.get("generate_test_plan", True):
            converted["test_plan"] = self._convert_to_test_plan(test_cases)
        
        # Convert to Allure format
        if options.get("generate_allure", True):
            converted["allure_tests"] = self._convert_to_allure_format(test_cases)
        
        # Convert to Extent format
        if options.get("generate_extent", True):
            converted["extent_tests"] = self._convert_to_extent_format(test_cases)
        
        # Convert to Postman collection
        if options.get("generate_postman", True):
            converted["postman_collection"] = self._convert_to_postman_format(test_cases)
        
        return converted
    
    def _convert_to_test_plan(self, test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Convert to framework test plan format"""
        plan_test_cases = []
        
        for test_case in test_cases:
            plan_case = {
                "id": test_case.get("id", ""),
                "name": test_case.get("name", ""),
                "type": test_case.get("type", "functional"),
                "endpoint": test_case.get("endpoint", ""),
                "method": test_case.get("method", ""),
                "headers": {"Content-Type": "application/json"},
                "test_data": {},
                "assertions": [
                    {
                        "type": "status_code",
                        "expected": [200] if test_case.get("status") == "passed" else [400, 401, 403, 404]
                    }
                ]
            }
            plan_test_cases.append(plan_case)
        
        return {
            "metadata": {
                "created_at": self._get_timestamp(),
                "total_tests": len(plan_test_cases),
                "source": "html_report_analysis"
            },
            "test_cases": plan_test_cases
        }
    
    def _convert_to_allure_format(self, test_cases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert to Allure-compatible format"""
        allure_tests = []
        
        for test_case in test_cases:
            allure_test = {
                "name": test_case.get("name", ""),
                "fullName": f"{test_case.get('type', 'functional')}.{test_case.get('name', '')}",
                "status": {
                    "passed": test_case.get("status") == "passed",
                    "failed": test_case.get("status") == "failed",
                    "broken": False,
                    "skipped": False,
                    "unknown": False
                },
                "stage": {
                    "name": "Test Execution",
                    "status": "finished",
                    "steps": [
                        {
                            "name": f"Execute {test_case.get('method', '')} {test_case.get('endpoint', '')}",
                            "status": "passed",
                            "start": int(datetime.now().timestamp() * 1000),
                            "stop": int(datetime.now().timestamp() * 1000) + 1000
                        }
                    ]
                },
                "labels": [
                    {"name": "testType", "value": test_case.get('type', 'functional')},
                    {"name": "endpoint", "value": test_case.get('endpoint', '')},
                    {"name": "method", "value": test_case.get('method', '')}
                ]
            }
            
            if test_case.get("status") == "failed":
                allure_test["status"]["failed"] = True
                allure_test["status"]["passed"] = False
                allure_test["stage"]["status"] = "failed"
                allure_test["statusMessage"] = test_case.get("error", "Test failed")
                allure_test["statusTrace"] = test_case.get("error", "No trace available")
            
            allure_tests.append(allure_test)
        
        return allure_tests
    
    def _convert_to_extent_format(self, test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Convert to Extent Reports format"""
        extent_tests = []
        
        for test_case in test_cases:
            extent_test = {
                "name": test_case.get("name", ""),
                "title": test_case.get("name", ""),
                "description": f"Test extracted from HTML report",
                "status": test_case.get("status", "failed"),
                "level": "fatal" if test_case.get("status") == "failed" else "pass",
                "category": [
                    {
                        "name": test_case.get("type", "functional"),
                        "assignedTo": []
                    }
                ],
                "author": [
                    {
                        "name": "Report Analyzer",
                        "email": "analyzer@framework.com"
                    }
                ],
                "device": [],
                "log": [],
                "media": [],
                "stage": {
                    "name": "Test Execution",
                    "status": "finished",
                    "steps": [
                        {
                            "name": f"Execute {test_case.get('method', '')} {test_case.get('endpoint', '')}",
                            "status": "passed",
                            "start": int(datetime.now().timestamp() * 1000),
                            "stop": int(datetime.now().timestamp() * 1000) + 1000
                        }
                    ]
                }
            }
            
            if test_case.get("status") == "failed":
                extent_test["status"] = "failed"
                extent_test["level"] = "fatal"
                extent_test["defect"] = {
                    "name": "Test Failure",
                    "url": "",
                    "message": test_case.get("error", "Unknown error"),
                    "type": "BUG"
                }
            
            extent_tests.append(extent_test)
        
        return {
            "info": {
                "projectName": "API Test Analysis",
                "environment": "test",
                "reportName": "HTML Report Analysis",
                "generatedAt": self._get_timestamp()
            },
            "tests": extent_tests
        }
    
    def _convert_to_postman_format(self, test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Convert to Postman collection format"""
        items = []
        
        for test_case in test_cases:
            postman_item = {
                "name": test_case.get("name", ""),
                "request": {
                    "method": test_case.get("method", "GET"),
                    "header": [
                        {
                            "key": "Content-Type",
                            "value": "application/json"
                        }
                    ],
                    "url": {
                        "raw": "{{base_url}}" + test_case.get("endpoint", ""),
                        "host": ["{{base_url}}"]
                    },
                    "description": f"Test extracted from HTML report"
                }
            }
            
            # Add request body if applicable
            if test_case.get("method") in ["POST", "PUT", "PATCH"]:
                postman_item["request"]["body"] = {
                    "mode": "raw",
                    "raw": "{}",
                    "options": {
                        "raw": {
                            "language": "json"
                        }
                    }
                }
            
            items.append(postman_item)
        
        return {
            "info": {
                "name": "API Tests from HTML Report",
                "description": "Test collection extracted from HTML report analysis",
                "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
            },
            "item": items
        }
    
    def _generate_test_id(self, details: Dict[str, Any]) -> str:
        """Generate test ID from details"""
        method = details.get('method', 'GET').lower()
        endpoint = details.get('endpoint', '').replace('/', '_')
        test_type = details.get('type', 'functional')
        
        return f"{method}_{endpoint}_{test_type}"
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()

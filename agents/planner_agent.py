"""
Planner Agent - Responsible for creating API test plans
"""

import json
import requests
from typing import Dict, Any, List
from .base_agent import BaseAgent


class PlannerAgent(BaseAgent):
    """Planner agent that creates API test execution plans"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__("PlannerAgent", config)
        self.test_templates = self._load_test_templates()
    
    def _load_test_templates(self) -> Dict[str, Any]:
        """Load test templates for different API types"""
        return {
            "rest_api": {
                "get": {
                    "method": "GET",
                    "headers": {"Content-Type": "application/json"},
                    "expected_status": [200, 201]
                },
                "post": {
                    "method": "POST",
                    "headers": {"Content-Type": "application/json"},
                    "expected_status": [200, 201, 204]
                },
                "put": {
                    "method": "PUT",
                    "headers": {"Content-Type": "application/json"},
                    "expected_status": [200, 204]
                },
                "delete": {
                    "method": "DELETE",
                    "headers": {"Content-Type": "application/json"},
                    "expected_status": [200, 204, 404]
                }
            }
        }
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process API specification and create test plan
        
        Args:
            input_data: Contains api_spec, test_config, and requirements
            
        Returns:
            Dict containing test plan and metadata
        """
        self.logger.info("Starting test planning process")
        
        if not self.validate_input(input_data, ["api_spec"]):
            return {"error": "Missing api_spec in input data"}
        
        api_spec = input_data["api_spec"]
        test_config = input_data.get("test_config", {})
        requirements = input_data.get("requirements", {})
        
        # Create test plan
        test_plan = self._create_test_plan(api_spec, test_config, requirements)
        
        # Save state
        self.state["last_test_plan"] = test_plan
        self.state["planning_timestamp"] = test_plan["metadata"]["created_at"]
        
        result = {
            "status": "success",
            "test_plan": test_plan,
            "agent": self.name
        }
        
        self.logger.info(f"Test plan created with {len(test_plan['test_cases'])} test cases")
        return result
    
    def _create_test_plan(self, api_spec: Dict[str, Any], test_config: Dict[str, Any], 
                         requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive test plan from API specification"""
        
        test_cases = []
        
        # Extract endpoints from API spec
        endpoints = self._extract_endpoints(api_spec)
        
        for endpoint in endpoints:
            # Generate test cases for each endpoint
            endpoint_tests = self._generate_endpoint_tests(endpoint, test_config)
            test_cases.extend(endpoint_tests)
        
        # Add performance tests if required
        if requirements.get("performance_testing", False):
            performance_tests = self._generate_performance_tests(endpoints, test_config)
            test_cases.extend(performance_tests)
        
        # Add security tests if required
        if requirements.get("security_testing", False):
            security_tests = self._generate_security_tests(endpoints, test_config)
            test_cases.extend(security_tests)
        
        test_plan = {
            "metadata": {
                "created_at": self._get_timestamp(),
                "total_tests": len(test_cases),
                "api_version": api_spec.get("info", {}).get("version", "unknown"),
                "test_environment": test_config.get("environment", "test")
            },
            "test_cases": test_cases,
            "execution_order": self._determine_execution_order(test_cases)
        }
        
        return test_plan
    
    def _extract_endpoints(self, api_spec: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract endpoints from API specification"""
        endpoints = []
        
        # Support OpenAPI/Swagger format
        if "paths" in api_spec:
            for path, path_item in api_spec["paths"].items():
                for method, operation in path_item.items():
                    if method.upper() in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                        endpoints.append({
                            "path": path,
                            "method": method.upper(),
                            "operation": operation,
                            "parameters": operation.get("parameters", []),
                            "request_body": operation.get("requestBody", {}),
                            "responses": operation.get("responses", {})
                        })
        
        # Support simple API spec format
        elif "endpoints" in api_spec:
            endpoints = api_spec["endpoints"]
        
        return endpoints
    
    def _generate_endpoint_tests(self, endpoint: Dict[str, Any], 
                                test_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate test cases for a specific endpoint"""
        test_cases = []
        method = endpoint["method"].lower()
        
        if method in self.test_templates["rest_api"]:
            template = self.test_templates["rest_api"][method]
            
            # Positive test case
            positive_test = {
                "id": f"{method}_{endpoint['path'].replace('/', '_')}_positive",
                "name": f"Positive test for {method} {endpoint['path']}",
                "type": "functional",
                "endpoint": endpoint["path"],
                "method": method.upper(),
                "headers": template["headers"].copy(),
                "expected_status": template["expected_status"],
                "test_data": self._generate_test_data(endpoint, "positive"),
                "assertions": self._generate_assertions(endpoint, "positive")
            }
            test_cases.append(positive_test)
            
            # Negative test case
            negative_test = {
                "id": f"{method}_{endpoint['path'].replace('/', '_')}_negative",
                "name": f"Negative test for {method} {endpoint['path']}",
                "type": "functional",
                "endpoint": endpoint["path"],
                "method": method.upper(),
                "headers": template["headers"].copy(),
                "expected_status": [400, 401, 403, 404, 422],
                "test_data": self._generate_test_data(endpoint, "negative"),
                "assertions": self._generate_assertions(endpoint, "negative")
            }
            test_cases.append(negative_test)
        
        return test_cases
    
    def _generate_test_data(self, endpoint: Dict[str, Any], test_type: str) -> Dict[str, Any]:
        """Generate test data for endpoint"""
        if test_type == "positive":
            # Generate valid test data based on schema
            if endpoint["method"] in ["POST", "PUT"] and endpoint.get("request_body"):
                schema = endpoint["request_body"].get("content", {}).get("application/json", {}).get("schema", {})
                return self._generate_data_from_schema(schema)
            return {}
        else:
            # Generate invalid test data
            return {"invalid": "data", "missing_required": True}
    
    def _generate_data_from_schema(self, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate sample data from JSON schema"""
        if schema.get("type") == "object":
            properties = schema.get("properties", {})
            result = {}
            for prop_name, prop_schema in properties.items():
                result[prop_name] = self._generate_data_from_schema(prop_schema)
            return result
        elif schema.get("type") == "string":
            return "sample_string"
        elif schema.get("type") == "number":
            return 42
        elif schema.get("type") == "boolean":
            return True
        elif schema.get("type") == "array":
            return [1, 2, 3]
        else:
            return {}
    
    def _generate_assertions(self, endpoint: Dict[str, Any], test_type: str) -> List[Dict[str, Any]]:
        """Generate assertions for test cases"""
        assertions = []
        
        if test_type == "positive":
            assertions.append({
                "type": "status_code",
                "expected": endpoint.get("expected_status", [200])
            })
            assertions.append({
                "type": "response_time",
                "expected": {"max": 5000}  # 5 seconds
            })
        else:
            assertions.append({
                "type": "status_code",
                "expected": [400, 401, 403, 404, 422]
            })
        
        return assertions
    
    def _generate_performance_tests(self, endpoints: List[Dict[str, Any]], 
                                  test_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate performance test cases"""
        performance_tests = []
        
        for endpoint in endpoints[:3]:  # Limit to first 3 endpoints for demo
            test = {
                "id": f"perf_{endpoint['method'].lower()}_{endpoint['path'].replace('/', '_')}",
                "name": f"Performance test for {endpoint['method']} {endpoint['path']}",
                "type": "performance",
                "endpoint": endpoint["path"],
                "method": endpoint["method"],
                "headers": {"Content-Type": "application/json"},
                "load_config": {
                    "concurrent_users": test_config.get("concurrent_users", 10),
                    "duration": test_config.get("duration", 60),
                    "ramp_up": test_config.get("ramp_up", 10)
                },
                "assertions": [
                    {"type": "response_time", "expected": {"max": 2000}},
                    {"type": "throughput", "expected": {"min": 100}}
                ]
            }
            performance_tests.append(test)
        
        return performance_tests
    
    def _generate_security_tests(self, endpoints: List[Dict[str, Any]], 
                               test_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate security test cases"""
        security_tests = []
        
        # Test for authentication bypass
        for endpoint in endpoints:
            if endpoint["method"] in ["GET", "POST", "PUT", "DELETE"]:
                test = {
                    "id": f"sec_auth_{endpoint['method'].lower()}_{endpoint['path'].replace('/', '_')}",
                    "name": f"Security test - Auth bypass for {endpoint['method']} {endpoint['path']}",
                    "type": "security",
                    "endpoint": endpoint["path"],
                    "method": endpoint["method"],
                    "headers": {"Content-Type": "application/json"},
                    "auth_required": True,
                    "test_scenarios": [
                        {"name": "no_auth", "remove_auth": True},
                        {"name": "invalid_token", "auth": "Bearer invalid_token"}
                    ],
                    "expected_status": [401, 403]
                }
                security_tests.append(test)
        
        return security_tests
    
    def _determine_execution_order(self, test_cases: List[Dict[str, Any]]) -> List[str]:
        """Determine optimal execution order for test cases"""
        # Order by type: functional first, then performance, then security
        ordered_cases = []
        
        functional = [tc for tc in test_cases if tc["type"] == "functional"]
        performance = [tc for tc in test_cases if tc["type"] == "performance"]
        security = [tc for tc in test_cases if tc["type"] == "security"]
        
        ordered_cases.extend([tc["id"] for tc in functional])
        ordered_cases.extend([tc["id"] for tc in performance])
        ordered_cases.extend([tc["id"] for tc in security])
        
        return ordered_cases
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()

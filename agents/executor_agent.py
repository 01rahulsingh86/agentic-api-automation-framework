"""
Executor Agent - Responsible for executing API tests
"""

import json
import time
import requests
import threading
from typing import Dict, Any, List
from concurrent.futures import ThreadPoolExecutor, as_completed
from .base_agent import BaseAgent


class ExecutorAgent(BaseAgent):
    """Executor agent that runs API test cases"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__("ExecutorAgent", config)
        self.session = requests.Session()
        self.results = []
        self.base_url = config.get("base_url", "http://localhost:8000") if config else "http://localhost:8000"
        
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute test plan and return results
        
        Args:
            input_data: Contains test_plan from planner agent
            
        Returns:
            Dict containing execution results and metadata
        """
        self.logger.info("Starting test execution process")
        
        if not self.validate_input(input_data, ["test_plan"]):
            return {"error": "Missing test_plan in input data"}
        
        test_plan = input_data["test_plan"]
        execution_config = input_data.get("execution_config", {})
        
        # Initialize results storage
        self.results = []
        
        # Execute test cases
        execution_results = self._execute_test_plan(test_plan, execution_config)
        
        # Save state
        self.state["last_execution_results"] = execution_results
        self.state["execution_timestamp"] = execution_results["metadata"]["executed_at"]
        
        result = {
            "status": "success",
            "execution_results": execution_results,
            "agent": self.name
        }
        
        self.logger.info(f"Test execution completed. Total: {execution_results['summary']['total']}, "
                        f"Passed: {execution_results['summary']['passed']}, "
                        f"Failed: {execution_results['summary']['failed']}")
        
        return result
    
    def _execute_test_plan(self, test_plan: Dict[str, Any], 
                          execution_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute all test cases in the test plan"""
        
        test_cases = test_plan["test_cases"]
        execution_order = test_plan.get("execution_order", [tc["id"] for tc in test_cases])
        
        # Sort test cases according to execution order
        ordered_test_cases = []
        for test_id in execution_order:
            for test_case in test_cases:
                if test_case["id"] == test_id:
                    ordered_test_cases.append(test_case)
                    break
        
        # Execute tests based on type
        functional_tests = [tc for tc in ordered_test_cases if tc["type"] == "functional"]
        performance_tests = [tc for tc in ordered_test_cases if tc["type"] == "performance"]
        security_tests = [tc for tc in ordered_test_cases if tc["type"] == "security"]
        
        all_results = []
        
        # Execute functional tests sequentially
        self.logger.info(f"Executing {len(functional_tests)} functional tests")
        functional_results = self._execute_functional_tests(functional_tests, execution_config)
        all_results.extend(functional_results)
        
        # Execute performance tests concurrently
        if performance_tests:
            self.logger.info(f"Executing {len(performance_tests)} performance tests")
            performance_results = self._execute_performance_tests(performance_tests, execution_config)
            all_results.extend(performance_results)
        
        # Execute security tests
        if security_tests:
            self.logger.info(f"Executing {len(security_tests)} security tests")
            security_results = self._execute_security_tests(security_tests, execution_config)
            all_results.extend(security_results)
        
        # Generate summary
        summary = self._generate_summary(all_results)
        
        execution_results = {
            "metadata": {
                "executed_at": self._get_timestamp(),
                "total_tests": len(all_results),
                "test_environment": execution_config.get("environment", "test"),
                "base_url": self.base_url
            },
            "test_results": all_results,
            "summary": summary
        }
        
        return execution_results
    
    def _execute_functional_tests(self, test_cases: List[Dict[str, Any]], 
                                 execution_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute functional test cases"""
        results = []
        
        for test_case in test_cases:
            result = self._execute_single_test(test_case, execution_config)
            results.append(result)
            
            # Add delay between tests if configured
            delay = execution_config.get("test_delay", 0.1)
            if delay > 0:
                time.sleep(delay)
        
        return results
    
    def _execute_performance_tests(self, test_cases: List[Dict[str, Any]], 
                                  execution_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute performance test cases with concurrent users"""
        results = []
        
        for test_case in test_cases:
            load_config = test_case.get("load_config", {})
            concurrent_users = load_config.get("concurrent_users", 10)
            duration = load_config.get("duration", 60)
            
            self.logger.info(f"Running performance test {test_case['id']} with {concurrent_users} concurrent users")
            
            # Execute performance test
            performance_result = self._execute_performance_test(test_case, concurrent_users, duration)
            results.append(performance_result)
        
        return results
    
    def _execute_security_tests(self, test_cases: List[Dict[str, Any]], 
                               execution_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute security test cases"""
        results = []
        
        for test_case in test_cases:
            test_scenarios = test_case.get("test_scenarios", [])
            scenario_results = []
            
            for scenario in test_scenarios:
                # Create modified test case for scenario
                scenario_test_case = test_case.copy()
                scenario_test_case["test_data"] = scenario_test_case.get("test_data", {})
                
                # Apply scenario modifications
                if scenario.get("remove_auth"):
                    scenario_test_case["headers"] = {k: v for k, v in scenario_test_case["headers"].items() 
                                                    if k.lower() != "authorization"}
                elif scenario.get("auth"):
                    scenario_test_case["headers"]["Authorization"] = scenario["auth"]
                
                # Execute scenario
                result = self._execute_single_test(scenario_test_case, execution_config)
                result["scenario"] = scenario["name"]
                scenario_results.append(result)
            
            # Combine scenario results
            combined_result = {
                "test_id": test_case["id"],
                "test_name": test_case["name"],
                "test_type": test_case["type"],
                "endpoint": test_case["endpoint"],
                "method": test_case["method"],
                "scenario_results": scenario_results,
                "passed": all(sr["passed"] for sr in scenario_results),
                "execution_time": sum(sr["execution_time"] for sr in scenario_results)
            }
            results.append(combined_result)
        
        return results
    
    def _execute_single_test(self, test_case: Dict[str, Any], 
                           execution_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single test case"""
        start_time = time.time()
        
        try:
            # Prepare request
            url = f"{self.base_url}{test_case['endpoint']}"
            method = test_case["method"]
            headers = test_case.get("headers", {})
            test_data = test_case.get("test_data", {})
            
            # Add authentication if configured
            if execution_config.get("auth_token"):
                headers["Authorization"] = f"Bearer {execution_config['auth_token']}"
            
            # Make request
            if method in ["GET", "DELETE"]:
                response = self.session.request(method, url, headers=headers, params=test_data)
            else:
                response = self.session.request(method, url, headers=headers, json=test_data)
            
            execution_time = time.time() - start_time
            
            # Evaluate assertions
            assertion_results = self._evaluate_assertions(test_case.get("assertions", []), 
                                                        response, execution_time)
            
            # Determine if test passed
            passed = all(ar["passed"] for ar in assertion_results)
            
            result = {
                "test_id": test_case["id"],
                "test_name": test_case["name"],
                "test_type": test_case["type"],
                "endpoint": test_case["endpoint"],
                "method": test_case["method"],
                "request": {
                    "url": url,
                    "method": method,
                    "headers": headers,
                    "data": test_data
                },
                "response": {
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "body": response.text[:1000] if response.text else "",  # Limit response size
                    "response_time": execution_time
                },
                "assertions": assertion_results,
                "passed": passed,
                "execution_time": execution_time,
                "timestamp": self._get_timestamp()
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            result = {
                "test_id": test_case["id"],
                "test_name": test_case["name"],
                "test_type": test_case["type"],
                "endpoint": test_case["endpoint"],
                "method": test_case["method"],
                "error": str(e),
                "passed": False,
                "execution_time": execution_time,
                "timestamp": self._get_timestamp()
            }
        
        return result
    
    def _execute_performance_test(self, test_case: Dict[str, Any], 
                                 concurrent_users: int, duration: int) -> Dict[str, Any]:
        """Execute performance test with concurrent users"""
        start_time = time.time()
        results = []
        
        def worker():
            """Worker function for concurrent execution"""
            worker_results = []
            end_time = time.time() + duration
            
            while time.time() < end_time:
                result = self._execute_single_test(test_case, {})
                worker_results.append(result)
                
                # Small delay between requests
                time.sleep(0.1)
            
            return worker_results
        
        # Execute with concurrent users
        with ThreadPoolExecutor(max_workers=concurrent_users) as executor:
            futures = [executor.submit(worker) for _ in range(concurrent_users)]
            
            for future in as_completed(futures):
                try:
                    worker_results = future.result()
                    results.extend(worker_results)
                except Exception as e:
                    self.logger.error(f"Performance test worker failed: {e}")
        
        total_execution_time = time.time() - start_time
        
        # Calculate performance metrics
        total_requests = len(results)
        successful_requests = sum(1 for r in results if r["passed"])
        avg_response_times = [r["response"]["response_time"] for r in results if "response" in r and "response_time" in r["response"]]
        avg_response_time = sum(avg_response_times) / len(avg_response_times) if avg_response_times else 0
        throughput = total_requests / total_execution_time if total_execution_time > 0 else 0
        
        # Evaluate performance assertions
        performance_assertions = test_case.get("assertions", [])
        assertion_results = []
        
        for assertion in performance_assertions:
            if assertion["type"] == "response_time":
                max_time = assertion["expected"]["max"]
                assertion_results.append({
                    "type": "response_time",
                    "expected": {"max": max_time},
                    "actual": avg_response_time,
                    "passed": avg_response_time <= max_time
                })
            elif assertion["type"] == "throughput":
                min_throughput = assertion["expected"]["min"]
                assertion_results.append({
                    "type": "throughput",
                    "expected": {"min": min_throughput},
                    "actual": throughput,
                    "passed": throughput >= min_throughput
                })
        
        passed = all(ar["passed"] for ar in assertion_results)
        
        return {
            "test_id": test_case["id"],
            "test_name": test_case["name"],
            "test_type": test_case["type"],
            "endpoint": test_case["endpoint"],
            "method": test_case["method"],
            "performance_metrics": {
                "total_requests": total_requests,
                "successful_requests": successful_requests,
                "failed_requests": total_requests - successful_requests,
                "success_rate": (successful_requests / total_requests * 100) if total_requests > 0 else 0,
                "avg_response_time": avg_response_time,
                "throughput": throughput,
                "duration": total_execution_time
            },
            "assertions": assertion_results,
            "passed": passed,
            "execution_time": total_execution_time,
            "timestamp": self._get_timestamp()
        }
    
    def _evaluate_assertions(self, assertions: List[Dict[str, Any]], 
                           response: requests.Response, execution_time: float) -> List[Dict[str, Any]]:
        """Evaluate test assertions"""
        results = []
        
        for assertion in assertions:
            if assertion["type"] == "status_code":
                expected_codes = assertion["expected"]
                passed = response.status_code in expected_codes
                results.append({
                    "type": "status_code",
                    "expected": expected_codes,
                    "actual": response.status_code,
                    "passed": passed
                })
            
            elif assertion["type"] == "response_time":
                max_time = assertion["expected"]["max"]
                passed = execution_time <= max_time
                results.append({
                    "type": "response_time",
                    "expected": {"max": max_time},
                    "actual": execution_time,
                    "passed": passed
                })
        
        return results
    
    def _generate_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate test execution summary"""
        total_tests = len(results)
        passed_tests = sum(1 for r in results if r["passed"])
        failed_tests = total_tests - passed_tests
        
        # Calculate execution times
        total_execution_time = sum(r["execution_time"] for r in results)
        avg_execution_time = total_execution_time / total_tests if total_tests > 0 else 0
        
        # Group by test type
        by_type = {}
        for result in results:
            test_type = result["test_type"]
            if test_type not in by_type:
                by_type[test_type] = {"total": 0, "passed": 0, "failed": 0}
            by_type[test_type]["total"] += 1
            if result["passed"]:
                by_type[test_type]["passed"] += 1
            else:
                by_type[test_type]["failed"] += 1
        
        return {
            "total": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "success_rate": (passed_tests / total_tests * 100) if total_tests > 0 else 0,
            "total_execution_time": total_execution_time,
            "avg_execution_time": avg_execution_time,
            "by_type": by_type
        }
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()

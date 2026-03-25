#!/usr/bin/env python3
"""
Demo: How the Framework Automatically Generates Tests
This shows the exact process of converting API specs to test cases
"""

import json
import sys
import os
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from agents.planner_agent import PlannerAgent

def demonstrate_test_generation():
    """Show how tests are generated from API specs"""
    
    print("🧪 TEST GENERATION DEMO")
    print("=" * 60)
    
    # Example API specification
    api_spec = {
        "openapi": "3.0.0",
        "info": {"title": "User API", "version": "1.0.0"},
        "paths": {
            "/users": {
                "get": {
                    "summary": "Get all users",
                    "responses": {
                        "200": {"description": "Success"}
                    }
                },
                "post": {
                    "summary": "Create user",
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string"},
                                        "email": {"type": "string"}
                                    },
                                    "required": ["name", "email"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "User created"}
                    }
                }
            },
            "/users/{id}": {
                "get": {
                    "summary": "Get user by ID",
                    "parameters": [
                        {"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}
                    ],
                    "responses": {
                        "200": {"description": "User found"},
                        "404": {"description": "User not found"}
                    }
                }
            }
        }
    }
    
    print("\n📋 INPUT: Your API Specification")
    print("-" * 40)
    print(json.dumps(api_spec, indent=2))
    
    # Initialize planner agent
    planner = PlannerAgent()
    
    print(f"\n🔍 STEP 1: Extract Endpoints")
    print("-" * 40)
    endpoints = planner._extract_endpoints(api_spec)
    
    for i, endpoint in enumerate(endpoints, 1):
        print(f"{i}. {endpoint['method']} {endpoint['path']}")
        print(f"   Operation: {endpoint['operation'].get('summary', 'No summary')}")
        if endpoint.get('request_body'):
            print(f"   Has request body: ✅")
        print(f"   Responses: {list(endpoint['responses'].keys())}")
        print()
    
    print(f"🧪 STEP 2: Generate Test Cases")
    print("-" * 40)
    
    test_config = {"environment": "test"}
    requirements = {
        "functional_testing": {"enabled": True},
        "performance_testing": {"enabled": True},
        "security_testing": {"enabled": True}
    }
    
    # Generate test plan
    input_data = {
        "api_spec": api_spec,
        "test_config": test_config,
        "requirements": requirements
    }
    
    result = planner.process(input_data)
    test_plan = result["test_plan"]
    
    print(f"📊 Generated {len(test_plan['test_cases'])} test cases:")
    print()
    
    # Group tests by type
    functional_tests = [tc for tc in test_plan['test_cases'] if tc['type'] == 'functional']
    performance_tests = [tc for tc in test_plan['test_cases'] if tc['type'] == 'performance']
    security_tests = [tc for tc in test_plan['test_cases'] if tc['type'] == 'security']
    
    print(f"🔧 FUNCTIONAL TESTS ({len(functional_tests)}):")
    for test in functional_tests:
        print(f"   ✅ {test['name']}")
        print(f"      Method: {test['method']} {test['endpoint']}")
        print(f"      Test Data: {test['test_data']}")
        print(f"      Assertions: {len(test['assertions'])} assertions")
        print()
    
    print(f"⚡ PERFORMANCE TESTS ({len(performance_tests)}):")
    for test in performance_tests:
        print(f"   ✅ {test['name']}")
        print(f"      Load Config: {test['load_config']}")
        print(f"      Assertions: {len(test['assertions'])} assertions")
        print()
    
    print(f"🔒 SECURITY TESTS ({len(security_tests)}):")
    for test in security_tests:
        print(f"   ✅ {test['name']}")
        print(f"      Scenarios: {len(test['test_scenarios'])} test scenarios")
        print(f"      Expected Status: {test['expected_status']}")
        print()
    
    print(f"🎯 STEP 3: Test Generation Details")
    print("-" * 40)
    
    # Show how one test is created in detail
    if functional_tests:
        sample_test = functional_tests[0]
        print(f"📝 Sample Test Creation Process:")
        print(f"   1. Endpoint: {sample_test['method']} {sample_test['endpoint']}")
        print(f"   2. Test Type: {sample_test['type']}")
        print(f"   3. Test ID: {sample_test['id']}")
        print(f"   4. Test Data Generated: {sample_test['test_data']}")
        print(f"   5. Assertions Created:")
        
        for assertion in sample_test['assertions']:
            print(f"      - {assertion['type']}: {assertion['expected']}")
    
    print(f"\n🔍 STEP 4: Data Generation Logic")
    print("-" * 40)
    
    # Show how test data is generated
    sample_endpoint = endpoints[1] if len(endpoints) > 1 else endpoints[0]
    
    print(f"📊 Endpoint: {sample_endpoint['method']} {sample_endpoint['path']}")
    
    if sample_endpoint.get('request_body'):
        schema = sample_endpoint['request_body']['content']['application/json']['schema']
        print(f"📋 Schema: {json.dumps(schema, indent=6)}")
        
        generated_data = planner._generate_data_from_schema(schema)
        print(f"🎲 Generated Test Data: {json.dumps(generated_data, indent=6)}")
    
    print(f"\n🎉 SUMMARY")
    print("-" * 40)
    print(f"Input API Spec: 3 endpoints")
    print(f"Generated Tests: {len(test_plan['test_cases'])} total")
    print(f"  - Functional: {len(functional_tests)}")
    print(f"  - Performance: {len(performance_tests)}")
    print(f"  - Security: {len(security_tests)}")
    print(f"Zero manual test writing required! 🚀")

if __name__ == "__main__":
    demonstrate_test_generation()

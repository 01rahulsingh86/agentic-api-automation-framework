#!/usr/bin/env python3
"""
API Chaining Demo Script
Demonstrates how to use the agentic framework for complex API workflows
"""

import json
import time
import requests
from typing import Dict, Any, List

class APIChainExecutor:
    """Simple API chain executor to demonstrate chaining concepts"""
    
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.variables = {}
        self.session = requests.Session()
    
    def execute_chain(self, chain_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single API chain"""
        print(f"\n🔗 Executing chain: {chain_config['name']}")
        print(f"📝 Description: {chain_config['description']}")
        
        results = []
        start_time = time.time()
        
        for step in chain_config['steps']:
            print(f"\n  📋 Step: {step['name']}")
            
            try:
                # Substitute variables in the step
                processed_step = self._substitute_variables(step)
                
                # Execute the API call
                result = self._execute_step(processed_step)
                
                # Extract variables for next steps
                if 'extract' in step:
                    self._extract_variables(step['extract'], result)
                
                # Validate the response
                validation_passed = self._validate_response(step.get('validate', {}), result)
                
                step_result = {
                    'step': step['name'],
                    'status': 'passed' if validation_passed else 'failed',
                    'response': result,
                    'validation_passed': validation_passed
                }
                
                results.append(step_result)
                
                if validation_passed:
                    print(f"    ✅ {step['name']} completed successfully")
                else:
                    print(f"    ❌ {step['name']} validation failed")
                
            except Exception as e:
                print(f"    💥 {step['name']} failed with error: {str(e)}")
                results.append({
                    'step': step['name'],
                    'status': 'error',
                    'error': str(e)
                })
        
        execution_time = time.time() - start_time
        
        return {
            'chain_name': chain_config['name'],
            'execution_time': execution_time,
            'total_steps': len(chain_config['steps']),
            'passed_steps': len([r for r in results if r['status'] == 'passed']),
            'failed_steps': len([r for r in results if r['status'] in ['failed', 'error']]),
            'results': results,
            'variables': self.variables.copy()
        }
    
    def _substitute_variables(self, step: Dict[str, Any]) -> Dict[str, Any]:
        """Replace {{variable}} placeholders with actual values"""
        step_str = json.dumps(step)
        
        for var_name, var_value in self.variables.items():
            step_str = step_str.replace(f"{{{{{var_name}}}}}", str(var_value))
        
        return json.loads(step_str)
    
    def _execute_step(self, step: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single API step"""
        url = f"{self.base_url}{step['endpoint']}"
        method = step['method']
        headers = step.get('headers', {})
        data = step.get('data', {})
        
        print(f"    🌐 {method} {url}")
        
        if method in ['GET', 'DELETE']:
            response = self.session.request(method, url, headers=headers, params=data)
        else:
            response = self.session.request(method, url, headers=headers, json=data)
        
        return {
            'status_code': response.status_code,
            'headers': dict(response.headers),
            'body': response.json() if response.text else {},
            'response_time': response.elapsed.total_seconds()
        }
    
    def _extract_variables(self, extract_config: Dict[str, str], response: Dict[str, Any]):
        """Extract variables from API response"""
        for var_name, path in extract_config.items():
            try:
                value = self._get_nested_value(response, path)
                self.variables[var_name] = value
                print(f"    📦 Extracted {var_name}: {value}")
            except Exception as e:
                print(f"    ⚠️  Failed to extract {var_name}: {str(e)}")
                # Try alternative path format
                try:
                    alt_path = path.replace('response.body.', 'body.')
                    value = self._get_nested_value(response, alt_path)
                    self.variables[var_name] = value
                    print(f"    📦 Extracted {var_name} (alt path): {value}")
                except Exception as e2:
                    print(f"    ⚠️  Alternative extraction also failed: {str(e2)}")
    
    def _get_nested_value(self, obj: Dict[str, Any], path: str) -> Any:
        """Get nested value from object using dot notation"""
        keys = path.split('.')
        current = obj
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                raise KeyError(f"Key '{key}' not found in path '{path}'")
        
        return current
    
    def _validate_response(self, validate_config: Dict[str, Any], response: Dict[str, Any]) -> bool:
        """Validate API response against configuration"""
        if not validate_config:
            return True
        
        validations_passed = []
        
        # Status code validation
        if 'status_code' in validate_config:
            expected_codes = validate_config['status_code']
            if isinstance(expected_codes, list):
                passed = response['status_code'] in expected_codes
            else:
                passed = response['status_code'] == expected_codes
            validations_passed.append(passed)
            print(f"    🔍 Status code: {response['status_code']} (expected: {expected_codes}) - {'✅' if passed else '❌'}")
        
        # Response body validation
        if 'response_body_contains' in validate_config:
            expected_content = validate_config['response_body_contains']
            response_text = json.dumps(response['body'])
            
            if isinstance(expected_content, list):
                passed = all(item in response_text for item in expected_content)
            else:
                passed = expected_content in response_text
            
            validations_passed.append(passed)
            print(f"    🔍 Body contains: {expected_content} - {'✅' if passed else '❌'}")
        
        return all(validations_passed)


def main():
    """Main demo function"""
    print("🔗 API Chaining Demo")
    print("=" * 50)
    
    # Load API chains configuration
    try:
        with open('examples/api_chains.json', 'r') as f:
            chains_config = json.load(f)
    except FileNotFoundError:
        print("❌ Error: examples/api_chains.json not found")
        return
    
    # Initialize chain executor
    base_url = "http://localhost:8000"
    executor = APIChainExecutor(base_url)
    
    # Execute all chains
    all_results = []
    
    for chain in chains_config['api_chains']:
        result = executor.execute_chain(chain)
        all_results.append(result)
        
        # Print chain summary
        print(f"\n📊 Chain Summary:")
        print(f"   Total steps: {result['total_steps']}")
        print(f"   Passed: {result['passed_steps']}")
        print(f"   Failed: {result['failed_steps']}")
        print(f"   Execution time: {result['execution_time']:.2f}s")
    
    # Print overall summary
    print(f"\n🎯 Overall Summary:")
    total_chains = len(all_results)
    total_passed = len([r for r in all_results if r['failed_steps'] == 0])
    total_failed = total_chains - total_passed
    
    print(f"   Total chains: {total_chains}")
    print(f"   Passed: {total_passed}")
    print(f"   Failed: {total_failed}")
    print(f"   Success rate: {(total_passed / total_chains * 100):.1f}%")
    
    # Save results
    with open('api_chaining_results.json', 'w') as f:
        json.dump({
            'summary': {
                'total_chains': total_chains,
                'passed_chains': total_passed,
                'failed_chains': total_failed,
                'success_rate': total_passed / total_chains * 100
            },
            'results': all_results
        }, f, indent=2)
    
    print(f"\n💾 Results saved to: api_chaining_results.json")


if __name__ == "__main__":
    main()

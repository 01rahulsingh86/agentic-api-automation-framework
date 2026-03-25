#!/usr/bin/env python3
"""
Demo script to showcase the Agentic API Automation Framework
This script demonstrates the complete workflow with a real example
"""

import json
import time
import subprocess
import sys
import os
from pathlib import Path
from threading import Thread

def start_mock_server():
    """Start the mock API server in a separate process"""
    print("🚀 Starting mock API server...")
    try:
        # Change to examples directory and start server
        os.chdir("examples")
        process = subprocess.Popen([sys.executable, "mock_api_server.py"], 
                                 stdout=subprocess.PIPE, 
                                 stderr=subprocess.PIPE)
        
        # Give server time to start
        time.sleep(3)
        
        # Check if server started successfully
        if process.poll() is None:
            print("✅ Mock API server started successfully")
            return process
        else:
            stdout, stderr = process.communicate()
            print(f"❌ Failed to start mock server: {stderr.decode()}")
            return None
    except Exception as e:
        print(f"❌ Error starting mock server: {e}")
        return None

def run_framework_demo():
    """Run the complete framework demo"""
    print("\n" + "="*60)
    print("🤖 AGENTIC API AUTOMATION FRAMEWORK DEMO")
    print("="*60)
    
    # Change back to project root
    os.chdir("..")
    
    # Check if required files exist
    required_files = [
        "examples/api_spec.json",
        "examples/test_config.json", 
        "examples/requirements.json",
        "orchestrator.py"
    ]
    
    for file in required_files:
        if not os.path.exists(file):
            print(f"❌ Required file not found: {file}")
            return False
    
    print("\n📋 Step 1: Running Planner Agent...")
    print("   Analyzing API specification and generating test plan...")
    
    # Run the framework
    try:
        result = subprocess.run([
            sys.executable, "orchestrator.py",
            "--api-spec", "examples/api_spec.json",
            "--test-config", "examples/test_config.json",
            "--requirements", "examples/requirements.json"
        ], capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print("✅ Framework execution completed successfully!")
            print("\n📊 Results:")
            print(result.stdout)
            
            # Show generated files
            print("\n📁 Generated Files:")
            
            # Check for artifacts
            if os.path.exists("artifacts"):
                print("   📦 Artifacts:")
                for file in os.listdir("artifacts"):
                    print(f"      - artifacts/{file}")
            
            # Check for reports
            if os.path.exists("reports"):
                print("   📊 Reports:")
                for file in os.listdir("reports"):
                    print(f"      - reports/{file}")
            
            # Show summary from pipeline result
            if os.path.exists("pipeline_result.json"):
                with open("pipeline_result.json", 'r') as f:
                    pipeline_result = json.load(f)
                
                if pipeline_result.get("status") == "success":
                    execution_results = pipeline_result.get("execution_results", {})
                    if execution_results and "summary" in execution_results:
                        summary = execution_results["summary"]
                        print(f"\n🎯 Test Summary:")
                        print(f"   Total Tests: {summary.get('total', 0)}")
                        print(f"   Passed: {summary.get('passed', 0)}")
                        print(f"   Failed: {summary.get('failed', 0)}")
                        print(f"   Success Rate: {summary.get('success_rate', 0):.1f}%")
                        
                        # Show test breakdown by type
                        by_type = summary.get('by_type', {})
                        if by_type:
                            print(f"\n📈 Results by Test Type:")
                            for test_type, stats in by_type.items():
                                success_rate = (stats['passed'] / stats['total'] * 100) if stats['total'] > 0 else 0
                                print(f"   {test_type.title()}: {stats['passed']}/{stats['total']} ({success_rate:.1f}%)")
            
            return True
            
        else:
            print("❌ Framework execution failed!")
            print("Error output:")
            print(result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Framework execution timed out!")
        return False
    except Exception as e:
        print(f"❌ Error running framework: {e}")
        return False

def show_next_steps():
    """Show next steps for the user"""
    print("\n" + "="*60)
    print("🎉 DEMO COMPLETED!")
    print("="*60)
    
    print("\n📚 What you can do next:")
    print("1. 📖 View the detailed HTML report:")
    print("   open reports/test_report_*.html")
    
    print("\n2. 🔍 Examine the test plan:")
    print("   cat artifacts/test_plan.json | jq .")
    
    print("\n3. 📊 Check execution results:")
    print("   cat artifacts/execution_results.json | jq .summary")
    
    print("\n4. 🚀 Use with your own API:")
    print("   - Replace examples/api_spec.json with your API spec")
    print("   - Update examples/test_config.json with your API URL")
    print("   - Run: python orchestrator.py --api-spec your_api_spec.json")
    
    print("\n5. 🔧 GitLab CI/CD Integration:")
    print("   - The .gitlab-ci.yml is ready to use")
    print("   - Set environment variables in your GitLab project")
    print("   - Push to trigger the pipeline")
    
    print("\n6. 🧪 Customize the framework:")
    print("   - Modify agents/ for custom behavior")
    print("   - Add new test templates")
    print("   - Extend report formats")

def main():
    """Main demo function"""
    print("🤖 Welcome to the Agentic API Automation Framework Demo!")
    print("This demo will showcase the complete workflow with all three agents.")
    
    # Check if we're in the right directory
    if not os.path.exists("orchestrator.py"):
        print("❌ Please run this demo from the project root directory")
        print("   (where orchestrator.py is located)")
        return
    
    # Start mock server
    mock_server_process = start_mock_server()
    
    if not mock_server_process:
        print("❌ Cannot proceed without mock API server")
        return
    
    try:
        # Run the framework demo
        success = run_framework_demo()
        
        if success:
            show_next_steps()
        else:
            print("\n❌ Demo failed. Please check the error messages above.")
    
    finally:
        # Clean up mock server
        if mock_server_process:
            print("\n🛑 Stopping mock API server...")
            mock_server_process.terminate()
            mock_server_process.wait()
            print("✅ Mock server stopped")

if __name__ == "__main__":
    main()

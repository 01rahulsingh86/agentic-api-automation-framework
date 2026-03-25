"""
Orchestrator - Coordinates the execution of all agents in the framework
"""

import json
import os
import argparse
from typing import Dict, Any, List
from datetime import datetime

from agents.planner_agent import PlannerAgent
from agents.executor_agent import ExecutorAgent
from agents.reporter_agent import ReporterAgent


class FrameworkOrchestrator:
    """Orchestrates the execution of Planner, Executor, and Reporter agents"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or self._load_default_config()
        self.agents = self._initialize_agents()
        self.pipeline_state = {}
        
    def _load_default_config(self) -> Dict[str, Any]:
        """Load default framework configuration"""
        return {
            "planner": {
                "output_dir": "./artifacts",
                "test_templates": "default"
            },
            "executor": {
                "base_url": os.getenv("API_BASE_URL", "http://localhost:8000"),
                "concurrent_users": int(os.getenv("CONCURRENT_USERS", "10")),
                "test_delay": float(os.getenv("TEST_DELAY", "0.1")),
                "auth_token": os.getenv("API_AUTH_TOKEN"),
                "timeout": int(os.getenv("REQUEST_TIMEOUT", "30"))
            },
            "reporter": {
                "output_dir": "./reports",
                "report_formats": ["json", "html", "junit"],
                "include_recommendations": True
            },
            "pipeline": {
                "save_intermediate_results": True,
                "continue_on_failure": False,
                "output_artifacts_dir": "./artifacts"
            }
        }
    
    def _initialize_agents(self) -> Dict[str, Any]:
        """Initialize all agents with their configurations"""
        return {
            "planner": PlannerAgent(self.config.get("planner", {})),
            "executor": ExecutorAgent(self.config.get("executor", {})),
            "reporter": ReporterAgent(self.config.get("reporter", {}))
        }
    
    def run_full_pipeline(self, api_spec_path: str, test_config_path: str = None, 
                         requirements_path: str = None) -> Dict[str, Any]:
        """
        Run the complete pipeline: Planner -> Executor -> Reporter
        
        Args:
            api_spec_path: Path to API specification file
            test_config_path: Optional path to test configuration file
            requirements_path: Optional path to requirements file
            
        Returns:
            Dict containing final results and metadata
        """
        print("🚀 Starting Agentic API Automation Pipeline")
        print(f"📅 Started at: {datetime.now().isoformat()}")
        
        try:
            # Load input files
            api_spec = self._load_json_file(api_spec_path)
            test_config = self._load_json_file(test_config_path) if test_config_path else {}
            requirements = self._load_json_file(requirements_path) if requirements_path else {}
            
            # Step 1: Planner Agent - Create test plan
            print("\n📋 Step 1: Running Planner Agent...")
            planner_input = {
                "api_spec": api_spec,
                "test_config": test_config,
                "requirements": requirements
            }
            
            planner_result = self.agents["planner"].process(planner_input)
            
            if planner_result.get("error"):
                raise Exception(f"Planner agent failed: {planner_result['error']}")
            
            test_plan = planner_result["test_plan"]
            self.pipeline_state["test_plan"] = test_plan
            
            print(f"✅ Planner completed successfully")
            print(f"   Generated {len(test_plan['test_cases'])} test cases")
            
            # Save intermediate results if configured
            if self.config["pipeline"]["save_intermediate_results"]:
                self._save_artifact("test_plan.json", test_plan)
            
            # Step 2: Executor Agent - Run tests
            print("\n🏃 Step 2: Running Executor Agent...")
            executor_input = {
                "test_plan": test_plan,
                "execution_config": self.config["executor"]
            }
            
            executor_result = self.agents["executor"].process(executor_input)
            
            if executor_result.get("error"):
                if not self.config["pipeline"]["continue_on_failure"]:
                    raise Exception(f"Executor agent failed: {executor_result['error']}")
                else:
                    print(f"⚠️ Executor agent failed: {executor_result['error']}")
                    print("   Continuing pipeline as per configuration...")
            
            execution_results = executor_result.get("execution_results", {})
            self.pipeline_state["execution_results"] = execution_results
            
            if execution_results:
                summary = execution_results.get("summary", {})
                print(f"✅ Executor completed successfully")
                print(f"   Total tests: {summary.get('total', 0)}")
                print(f"   Passed: {summary.get('passed', 0)}")
                print(f"   Failed: {summary.get('failed', 0)}")
                print(f"   Success rate: {summary.get('success_rate', 0):.1f}%")
            
            # Save intermediate results if configured
            if self.config["pipeline"]["save_intermediate_results"]:
                self._save_artifact("execution_results.json", execution_results)
            
            # Step 3: Reporter Agent - Generate reports
            print("\n📊 Step 3: Running Reporter Agent...")
            reporter_input = {
                "execution_results": execution_results,
                "test_plan": test_plan,
                "report_config": self.config["reporter"]
            }
            
            reporter_result = self.agents["reporter"].process(reporter_input)
            
            if reporter_result.get("error"):
                raise Exception(f"Reporter agent failed: {reporter_result['error']}")
            
            reports = reporter_result["reports"]
            self.pipeline_state["reports"] = reports
            
            print(f"✅ Reporter completed successfully")
            for format_name, report_info in reports.items():
                print(f"   {format_name.upper()} report: {report_info['filename']}")
            
            # Final pipeline summary
            pipeline_result = {
                "status": "success",
                "pipeline_metadata": {
                    "started_at": self.pipeline_state.get("started_at", datetime.now().isoformat()),
                    "completed_at": datetime.now().isoformat(),
                    "framework_version": "1.0.0",
                    "agents_executed": ["planner", "executor", "reporter"]
                },
                "test_plan": test_plan,
                "execution_results": execution_results,
                "reports": reports,
                "pipeline_state": self.pipeline_state
            }
            
            print(f"\n🎉 Pipeline completed successfully!")
            print(f"📊 Final summary:")
            if execution_results and "summary" in execution_results:
                summary = execution_results["summary"]
                print(f"   Total tests executed: {summary.get('total', 0)}")
                print(f"   Success rate: {summary.get('success_rate', 0):.1f}%")
            print(f"   Reports generated: {len(reports)}")
            
            return pipeline_result
            
        except Exception as e:
            error_result = {
                "status": "error",
                "error": str(e),
                "pipeline_state": self.pipeline_state,
                "timestamp": datetime.now().isoformat()
            }
            
            print(f"\n❌ Pipeline failed: {str(e)}")
            return error_result
    
    def run_single_agent(self, agent_name: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single agent with provided input data"""
        if agent_name not in self.agents:
            return {"error": f"Unknown agent: {agent_name}"}
        
        print(f"🔄 Running {agent_name.title()} Agent...")
        
        try:
            result = self.agents[agent_name].process(input_data)
            
            if result.get("error"):
                print(f"❌ {agent_name.title()} Agent failed: {result['error']}")
            else:
                print(f"✅ {agent_name.title()} Agent completed successfully")
            
            return result
            
        except Exception as e:
            error_result = {"error": str(e), "agent": agent_name}
            print(f"❌ {agent_name.title()} Agent failed: {str(e)}")
            return error_result
    
    def _load_json_file(self, filepath: str) -> Dict[str, Any]:
        """Load JSON file and return its contents"""
        if not filepath or not os.path.exists(filepath):
            return {}
        
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load file {filepath}: {str(e)}")
            return {}
    
    def _save_artifact(self, filename: str, data: Any):
        """Save artifact to the artifacts directory"""
        artifacts_dir = self.config["pipeline"]["output_artifacts_dir"]
        os.makedirs(artifacts_dir, exist_ok=True)
        
        filepath = os.path.join(artifacts_dir, filename)
        
        try:
            with open(filepath, 'w') as f:
                if isinstance(data, (dict, list)):
                    json.dump(data, f, indent=2)
                else:
                    f.write(str(data))
            print(f"💾 Artifact saved: {filepath}")
        except Exception as e:
            print(f"Warning: Could not save artifact {filepath}: {str(e)}")
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get current pipeline status and state"""
        return {
            "agents_initialized": list(self.agents.keys()),
            "pipeline_state": self.pipeline_state,
            "config": self.config
        }


def main():
    """Main entry point for the framework"""
    parser = argparse.ArgumentParser(description="Agentic API Automation Framework")
    parser.add_argument("--api-spec", required=True, help="Path to API specification file")
    parser.add_argument("--test-config", help="Path to test configuration file")
    parser.add_argument("--requirements", help="Path to requirements file")
    parser.add_argument("--agent", help="Run single agent (planner|executor|reporter)")
    parser.add_argument("--input", help="Input data for single agent execution (JSON string)")
    parser.add_argument("--config", help="Framework configuration file")
    parser.add_argument("--mode", choices=["full", "single"], default="full", 
                       help="Execution mode")
    
    args = parser.parse_args()
    
    # Load configuration if provided
    config = None
    if args.config:
        config = json.loads(open(args.config).read())
    
    # Initialize orchestrator
    orchestrator = FrameworkOrchestrator(config)
    
    if args.mode == "single" and args.agent:
        # Run single agent
        if not args.input:
            print("Error: --input is required when running single agent")
            return
        
        input_data = json.loads(args.input)
        result = orchestrator.run_single_agent(args.agent, input_data)
        
        # Save result
        output_file = f"single_agent_{args.agent}_result.json"
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)
        
        print(f"Result saved to: {output_file}")
        
    else:
        # Run full pipeline
        result = orchestrator.run_full_pipeline(
            api_spec_path=args.api_spec,
            test_config_path=args.test_config,
            requirements_path=args.requirements
        )
        
        # Save final result
        output_file = "pipeline_result.json"
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)
        
        print(f"Pipeline result saved to: {output_file}")
        
        # Exit with appropriate code
        if result.get("status") == "error":
            exit(1)
        else:
            exit(0)


if __name__ == "__main__":
    main()

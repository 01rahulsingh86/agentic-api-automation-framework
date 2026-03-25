"""
Base Agent class for the agentic framework
"""

import json
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all agents in the framework"""
    
    def __init__(self, name: str, config: Dict[str, Any] = None):
        self.name = name
        self.config = config or {}
        self.state = {}
        self.logger = logging.getLogger(f"{__name__}.{name}")
        
    @abstractmethod
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process input data and return results"""
        pass
    
    def save_state(self, filepath: str):
        """Save agent state to file"""
        state_data = {
            "agent": self.name,
            "timestamp": datetime.now().isoformat(),
            "state": self.state
        }
        with open(filepath, 'w') as f:
            json.dump(state_data, f, indent=2)
        self.logger.info(f"State saved to {filepath}")
    
    def load_state(self, filepath: str):
        """Load agent state from file"""
        try:
            with open(filepath, 'r') as f:
                state_data = json.load(f)
            self.state = state_data.get('state', {})
            self.logger.info(f"State loaded from {filepath}")
        except FileNotFoundError:
            self.logger.warning(f"State file {filepath} not found")
    
    def validate_input(self, input_data: Dict[str, Any], required_keys: List[str]) -> bool:
        """Validate that input data contains required keys"""
        missing_keys = [key for key in required_keys if key not in input_data]
        if missing_keys:
            self.logger.error(f"Missing required keys: {missing_keys}")
            return False
        return True

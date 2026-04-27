"""
Base Agent class for all Axiom agents.
Implements the Perceive-Reason-Act architecture.
"""

import time
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from pydantic import BaseModel

from config.settings import AgentConfig, LLMModel, get_settings
from core.llm_client import LLMClient, LLMResponse

logger = logging.getLogger(__name__)


@dataclass
class AgentStep:
    """A single step in an agent's execution."""
    step_type: str  # 'perceive', 'reason', 'act'
    description: str
    input_data: Any
    output_data: Any
    llm_response: Optional[LLMResponse] = None
    execution_time: float = 0.0
    timestamp: float = field(default_factory=time.time)


@dataclass
class AgentOutput:
    """Output from an agent's execution with full debug information."""
    agent_name: str
    result: Any
    confidence_score: float
    steps: List[AgentStep] = field(default_factory=list)
    total_execution_time: float = 0.0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "agent_name": self.agent_name,
            "result": self.result,
            "confidence_score": self.confidence_score,
            "steps": [
                {
                    "step_type": s.step_type,
                    "description": s.description,
                    "input_data": str(s.input_data)[:500],  # Truncate for display
                    "output_data": str(s.output_data)[:500],
                    "execution_time": s.execution_time,
                }
                for s in self.steps
            ],
            "total_execution_time": self.total_execution_time,
            "error": self.error,
        }


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the Axiom system.
    
    Implements the Perceive-Reason-Act architecture from the paper:
    1. Perceive: Ingest and normalize input data
    2. Reason: Analyze data using LLM with Chain-of-Thought
    3. Act: Generate output based on reasoning
    """
    
    def __init__(
        self,
        name: str,
        config: Optional[AgentConfig] = None,
        llm_client: Optional[LLMClient] = None,
    ):
        self.name = name
        self.config = config or AgentConfig()
        self.llm_client = llm_client or LLMClient(default_model=self.config.model)
        self.steps: List[AgentStep] = []
        self._start_time: float = 0.0
    
    def _log_step(
        self,
        step_type: str,
        description: str,
        input_data: Any,
        output_data: Any,
        llm_response: Optional[LLMResponse] = None,
        execution_time: float = 0.0,
    ) -> None:
        """Log a step in the agent's execution."""
        self.steps.append(AgentStep(
            step_type=step_type,
            description=description,
            input_data=input_data,
            output_data=output_data,
            llm_response=llm_response,
            execution_time=execution_time,
        ))
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        pass
    
    @abstractmethod
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        """
        Perceive: Process and normalize input data.
        Returns structured data for reasoning.
        """
        pass
    
    @abstractmethod
    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        """
        Reason: Analyze data using LLM with Chain-of-Thought.
        Returns the LLM response.
        """
        pass
    
    @abstractmethod
    def act(self, reasoning_result: LLMResponse) -> Any:
        """
        Act: Generate final output based on reasoning.
        Returns the agent's output.
        """
        pass
    
    def calculate_confidence(self, result: Any) -> float:
        """
        Calculate a confidence score for the result.
        Override in subclasses for specific logic.
        Default implementation returns 0.7.
        """
        return 0.7
    
    def execute(self, input_data: Any) -> AgentOutput:
        """
        Execute the full Perceive-Reason-Act cycle.
        Returns AgentOutput with full debug information.
        """
        self.steps = []
        self._start_time = time.time()
        error = None
        result = None
        confidence = 0.0
        
        try:
            # Step 1: Perceive
            perceive_start = time.time()
            perceived_data = self.perceive(input_data)
            self._log_step(
                step_type="perceive",
                description=f"{self.name} perceiving input data",
                input_data=input_data,
                output_data=perceived_data,
                execution_time=time.time() - perceive_start,
            )
            
            # Step 2: Reason
            reason_start = time.time()
            reasoning_result = self.reason(perceived_data)
            self._log_step(
                step_type="reason",
                description=f"{self.name} reasoning with LLM",
                input_data=perceived_data,
                output_data=reasoning_result.content,
                llm_response=reasoning_result,
                execution_time=time.time() - reason_start,
            )
            
            # Step 3: Act
            act_start = time.time()
            result = self.act(reasoning_result)
            self._log_step(
                step_type="act",
                description=f"{self.name} generating output",
                input_data=reasoning_result.content,
                output_data=result,
                execution_time=time.time() - act_start,
            )
            
            # Calculate confidence
            confidence = self.calculate_confidence(result)
            
        except Exception as e:
            logger.error(
                "[%s] Agent execution failed: %s", self.name, e, exc_info=True
            )
            error = str(e)
            result = None
        
        total_time = time.time() - self._start_time
        
        return AgentOutput(
            agent_name=self.name,
            result=result,
            confidence_score=confidence,
            steps=self.steps,
            total_execution_time=total_time,
            error=error,
        )
    
    def _call_llm(
        self,
        prompt: str,
        use_cot: bool = True,
    ) -> LLMResponse:
        """Helper to call the LLM with the agent's configuration."""
        if use_cot:
            return self.llm_client.generate_with_cot(
                prompt=prompt,
                model=self.config.model,
                system_prompt=self.get_system_prompt(),
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                top_p=self.config.top_p,
                top_k=self.config.top_k,
            )
        else:
            return self.llm_client.generate(
                prompt=prompt,
                model=self.config.model,
                system_prompt=self.get_system_prompt(),
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                top_p=self.config.top_p,
                top_k=self.config.top_k,
            )


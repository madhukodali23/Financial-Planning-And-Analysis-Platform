"""
Base FP&A Agent class using Agno Framework
All specialized agents inherit from this class to ensure consistency

Key features:
- Proper Agno Agent integration with tools
- Structured output validation with Pydantic
- Error handling and retry logic
- Agent logging and monitoring
- Memory/conversation history
"""

import os
import logging
from typing import Any, Callable, Optional, Dict, List
from datetime import datetime
from functools import wraps
import time

from agno.agent import Agent
from agno.models.google import Gemini
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)


class Tool:
    """Decorator for agent tools"""
    def __init__(self, description: str):
        self.description = description

    def __call__(self, func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        wrapper._is_tool = True
        wrapper._description = self.description
        return wrapper


class FPAAgent(Agent):
    """
    Base class for all FP&A agents using Agno Framework

    Features:
    - Agno Agent integration
    - Tool/skill definitions
    - Structured output with Pydantic validation
    - Error handling and retry logic
    - Execution tracking and logging
    - Memory management (conversation history)
    """

    def __init__(
        self,
        agent_name: str,
        agent_role: str,
        description: str,
        output_model: Optional[BaseModel] = None,
        **kwargs
    ):
        """
        Initialize FPA Agent

        Args:
            agent_name: Unique agent identifier
            agent_role: Role description (e.g., "Revenue Forecaster")
            description: Agent's purpose and responsibilities
            output_model: Pydantic model for structured output validation
            **kwargs: Additional Agno Agent initialization parameters
        """
        # Initialize Agno Agent with Google Gemini model
        api_key = os.getenv("GEMINI_API_KEY")
        model_id = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")

        super().__init__(
            name=agent_name,
            role=agent_role,
            instructions=description,
            model=Gemini(id=model_id, api_key=api_key),
            markdown=False,
            **kwargs
        )

        self.agent_name = agent_name
        self.agent_role = agent_role
        self.output_model = output_model

        # Execution tracking
        self.execution_start_time: Optional[datetime] = None
        self.execution_end_time: Optional[datetime] = None
        self.last_error: Optional[str] = None

        logger.info(f"✓ Initialized {self.agent_name} agent ({self.agent_role})")

    def _log_execution(self, message: str, level: str = "info"):
        """Log execution messages with agent context"""
        log_func = getattr(logger, level)
        log_func(f"[{self.agent_name}] {message}")

    def start_execution(self):
        """Mark start of agent execution"""
        self.execution_start_time = datetime.now()
        self._log_execution("Execution started")

    def end_execution(self) -> float:
        """Mark end of execution and return duration in ms"""
        self.execution_end_time = datetime.now()
        if self.execution_start_time:
            duration_ms = (self.execution_end_time - self.execution_start_time).total_seconds() * 1000
            self._log_execution(f"Execution completed in {duration_ms:.1f}ms")
            return duration_ms
        return 0.0

    def validate_output(self, output: Any) -> bool:
        """
        Validate output against Pydantic model if defined

        Args:
            output: Output to validate

        Returns:
            True if valid or no model defined, False otherwise
        """
        if not self.output_model:
            return True

        try:
            if isinstance(output, dict):
                self.output_model(**output)
            else:
                self.output_model.model_validate(output)
            self._log_execution("Output validation passed")
            return True
        except ValidationError as e:
            self.last_error = str(e)
            self._log_execution(f"Output validation failed: {e}", "error")
            return False

    async def execute_with_retry(
        self,
        prompt: str,
        max_retries: int = 2,
        retry_delay_seconds: float = 1.0
    ) -> Optional[str]:
        """
        Execute agent with retry logic

        Args:
            prompt: Input prompt for agent
            max_retries: Maximum retry attempts
            retry_delay_seconds: Delay between retries

        Returns:
            Agent response or None if all retries failed
        """
        self.start_execution()

        for attempt in range(max_retries + 1):
            try:
                self._log_execution(f"Attempt {attempt + 1}/{max_retries + 1}")

                # Run agent
                response = self.run(prompt)

                if response and response.content:
                    output_text = response.get_content_as_string().strip()
                    self._log_execution(f"Response received ({len(output_text)} chars)")
                    self.end_execution()
                    return output_text
                else:
                    raise ValueError("Empty response from agent")

            except Exception as e:
                self.last_error = str(e)
                self._log_execution(f"Error on attempt {attempt + 1}: {e}", "warning")

                if attempt < max_retries:
                    self._log_execution(f"Retrying in {retry_delay_seconds}s...")
                    await asyncio.sleep(retry_delay_seconds)
                else:
                    self._log_execution(f"All {max_retries + 1} attempts failed", "error")
                    self.end_execution()
                    return None

        return None

    def run_synchronous(self, prompt: str, **kwargs) -> str:
        """
        Run agent synchronously (wrapper for run method)

        Args:
            prompt: Input prompt
            **kwargs: Additional arguments

        Returns:
            Agent response as string
        """
        self.start_execution()

        try:
            response = self.run(prompt, **kwargs)
            if response and response.content:
                output = response.get_content_as_string().strip()
                self.end_execution()
                return output
            else:
                raise ValueError("Empty response from agent")

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Execution failed: {e}", "error")
            self.end_execution()
            raise

    def add_database_tool(self, query_function: Callable, description: str):
        """
        Add database query tool to agent

        Args:
            query_function: Function to execute database query
            description: Tool description
        """
        @self.tool
        def database_query(sql_template: str, params: Dict[str, Any] = None) -> str:
            """Execute database query"""
            try:
                result = query_function(sql_template, params or {})
                return str(result)
            except Exception as e:
                self._log_execution(f"Database query failed: {e}", "error")
                return f"Error: {e}"

        database_query.__doc__ = description

    def add_calculation_tool(self, calc_function: Callable, description: str):
        """
        Add financial calculation tool to agent

        Args:
            calc_function: Function to perform calculation
            description: Tool description
        """
        @self.tool
        def calculate(operation: str, params: Dict[str, Any]) -> str:
            """Perform financial calculation"""
            try:
                result = calc_function(operation, params)
                return str(result)
            except Exception as e:
                self._log_execution(f"Calculation failed: {e}", "error")
                return f"Error: {e}"

        calculate.__doc__ = description

    def get_execution_info(self) -> Dict[str, Any]:
        """Get execution information for logging/tracking"""
        duration = 0.0
        if self.execution_start_time and self.execution_end_time:
            duration = (self.execution_end_time - self.execution_start_time).total_seconds() * 1000

        return {
            "agent_name": self.agent_name,
            "agent_role": self.agent_role,
            "execution_time_ms": duration,
            "has_error": self.last_error is not None,
            "last_error": self.last_error,
            "executed_at": self.execution_start_time,
        }


# Import asyncio for retry logic
import asyncio

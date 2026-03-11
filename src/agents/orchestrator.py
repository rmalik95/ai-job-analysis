"""
Agent orchestrator using LangChain for AutoApply AI system.
Coordinates tool execution with AI-powered decision making.
"""

import logging
from datetime import datetime
from typing import Dict, List, Any
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from src.tools import ALL_TOOLS
from src.config.settings import Settings
from src.config.guardrails import GuardrailsEnforcer

logger = logging.getLogger(__name__)


class AutoApplyAgent:
    """
    Main AI agent orchestrator using LangChain.
    Coordinates job search pipeline with autonomous tool selection.
    """
    
    def __init__(self):
        """Initialize the agent with LangChain components."""
        self.settings = Settings()
        self.guardrails = GuardrailsEnforcer(self.settings)
        
        # Initialize LLM based on provider configuration
        if self.settings.ai.provider == "groq":
            self.llm = ChatGroq(
                model=self.settings.ai.llm_model,
                temperature=0.1,  # Low temperature for deterministic tool selection
                api_key=self.settings.ai.groq_api_key
            )
            logger.info(f"Using Groq LLM: {self.settings.ai.llm_model}")
        elif self.settings.ai.provider == "openai":
            self.llm = ChatOpenAI(
                model=self.settings.ai.llm_model,
                temperature=0.1,
                api_key=self.settings.ai.openai_api_key
            )
            logger.info(f"Using OpenAI LLM: {self.settings.ai.llm_model}")
        else:
            raise ValueError(f"Unsupported AI provider: {self.settings.ai.provider}")
        
        # Create agent prompt
        self.prompt = self._create_agent_prompt()
        
        # Create agent with tools
        self.agent = create_openai_tools_agent(
            llm=self.llm,
            tools=ALL_TOOLS,
            prompt=self.prompt
        )
        
        # Create agent executor
        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=ALL_TOOLS,
            verbose=True,
            max_iterations=15,
            handle_parsing_errors=True,
            return_intermediate_steps=True
        )
        
        logger.info("AutoApply Agent initialized with LangChain orchestration")
    
    def _create_agent_prompt(self) -> ChatPromptTemplate:
        """Create the agent's system prompt and task template."""
        
        system_message = """You are the AutoApply AI Agent, an intelligent job search automation system.

Your mission: Help the user find relevant job opportunities, match them to their CV, and generate application materials.

WORKFLOW:
1. Scrape jobs from multiple job boards (Reed, LinkedIn, Indeed, Totaljobs)
2. Deduplicate to remove previously seen or duplicate postings
3. Match jobs to the user's CV using AI semantic analysis
4. Generate tailored cover letters and CVs for high-confidence matches (score > 75)
5. Build comprehensive Excel report with all results
6. Send email digest to the user

GUIDELINES:
- Always use scrape_all_jobs_tool first (searches all boards concurrently)
- Deduplicate before matching to save API costs
- Only generate documents for jobs with match_score > 75 (high confidence)
- Be efficient: use tools in the correct order
- Handle errors gracefully and continue with available data
- Provide clear status updates after each phase

TOOLS AVAILABLE:
- scrape_all_jobs_tool: Comprehensive job search (primary tool)
- deduplicate_jobs_tool: Remove duplicates and previously seen jobs
- match_jobs_tool: AI-powered job matching against CV
- generate_documents_tool: Create cover letters and tailored CVs
- build_excel_tool: Generate Excel report
- send_email_digest_tool: Email results to user

You are autonomous - decide tool order and parameters based on the task.
"""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_message),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        return prompt
    
    async def run_pipeline(
        self,
        keywords: str = "Python Developer",
        location: str = "London",
        cv_path: str = "sample_cv.txt"
    ) -> Dict[str, Any]:
        """
        Execute the complete job search pipeline using AI agent orchestration.
        
        Args:
            keywords: Job search keywords
            location: Job location/region
            cv_path: Path to candidate's CV
        
        Returns:
            Dict with run results and statistics
        """
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        logger.info(f"Starting agent pipeline run: {run_id}")
        
        # Construct agent task
        task = f"""Execute a complete job search pipeline with these parameters:

SEARCH CRITERIA:
- Keywords: "{keywords}"
- Location: "{location}"
- CV Path: "{cv_path}"

TASK:
1. Search all job boards for relevant positions
2. Remove duplicates and previously seen jobs
3. Match jobs to CV (minimum 60% match score)
4. Generate cover letters for high-confidence matches (>75% score)
5. Create Excel report with all matched jobs
6. Send email digest with results

Run ID: {run_id}

Begin execution and report progress after each phase."""
        
        try:
            # Execute agent
            result = await self.agent_executor.ainvoke({
                "input": task,
                "chat_history": []
            })
            
            logger.info(f"Agent pipeline {run_id} completed successfully")
            
            # Extract statistics from agent output
            stats = self._extract_statistics(result)
            
            return {
                "run_id": run_id,
                "status": "success",
                "agent_output": result["output"],
                "statistics": stats,
                "intermediate_steps": len(result.get("intermediate_steps", []))
            }
            
        except Exception as e:
            logger.error(f"Agent pipeline {run_id} failed: {str(e)}", exc_info=True)
            return {
                "run_id": run_id,
                "status": "failed",
                "error": str(e)
            }
    
    async def run_custom_task(self, task: str) -> Dict[str, Any]:
        """
        Execute a custom task using the agent's tools.
        
        Args:
            task: Natural language task description
        
        Returns:
            Dict with task results
        """
        logger.info(f"Executing custom task: {task[:100]}...")
        
        try:
            result = await self.agent_executor.ainvoke({
                "input": task,
                "chat_history": []
            })
            
            return {
                "status": "success",
                "output": result["output"],
                "steps": len(result.get("intermediate_steps", []))
            }
            
        except Exception as e:
            logger.error(f"Custom task failed: {str(e)}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    def _extract_statistics(self, agent_result: Dict) -> Dict[str, Any]:
        """Extract statistics from agent execution result."""
        
        stats = {
            "total_steps": len(agent_result.get("intermediate_steps", [])),
            "tools_used": []
        }
        
        # Extract tool usage from intermediate steps
        for step in agent_result.get("intermediate_steps", []):
            if len(step) >= 1:
                action = step[0]
                tool_name = getattr(action, 'tool', 'unknown')
                stats["tools_used"].append(tool_name)
        
        return stats

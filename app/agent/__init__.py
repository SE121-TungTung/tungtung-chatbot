"""
Agent Core Module (KLTN-0007 / SCRUM-93).
Cung cấp AgentOrchestrator, bộ công cụ (tools) và kiểm soát hạn mức free tier cho học viên.
"""

from app.agent.orchestrator import (
    AgentOrchestrator,
    agent_orchestrator,
    check_and_consume_agent_quota,
    reset_agent_quota_for_user,
)
from app.agent.tools import (
    STUDENT_NAVIGATE_ROUTES,
    STUDENT_TOOL_NAMES,
    get_allowed_tools_for_role,
    execute_agent_tool,
)

__all__ = [
    "AgentOrchestrator",
    "agent_orchestrator",
    "check_and_consume_agent_quota",
    "reset_agent_quota_for_user",
    "STUDENT_NAVIGATE_ROUTES",
    "STUDENT_TOOL_NAMES",
    "get_allowed_tools_for_role",
    "execute_agent_tool",
]


"""
智能体核心模块
- tools.py: 工具系统（检索、解读、文案、表情包、短视频）
- task_decomposer.py: 任务拆解器（意图识别、计划生成）
- agent.py: 智能体核心编排器（多工具调度、流程编排）
"""

from .tools import (
    ToolResult,
    BaseTool,
    ToolManager,
    create_default_tool_manager,
    SearchTool,
    ExplanationTool,
    CopywritingTool,
    EmojiGeneratorTool,
    VideoGeneratorTool
)

from .task_decomposer import (
    TaskStep,
    TaskPlan,
    TaskDecomposer
)

from .agent import (
    ExecutionLog,
    AgentResponse,
    MemeMasterAgent,
    get_meme_master_agent
)

__all__ = [
    # 工具系统
    "ToolResult",
    "BaseTool",
    "ToolManager",
    "create_default_tool_manager",
    "SearchTool",
    "ExplanationTool",
    "CopywritingTool",
    "EmojiGeneratorTool",
    "VideoGeneratorTool",
    # 任务拆解
    "TaskStep",
    "TaskPlan",
    "TaskDecomposer",
    # 智能体核心
    "ExecutionLog",
    "AgentResponse",
    "MemeMasterAgent",
    "get_meme_master_agent"
]

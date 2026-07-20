"""
智能体核心编排器 - MemeMaster Agent
负责：任务拆解、工具调度、流程编排、结果整合
体现"多工具自动协同"的智能体核心特性
"""

import os
import sys
import time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

# 添加项目根目录
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from .tools import ToolManager, create_default_tool_manager, ToolResult
from .task_decomposer import TaskDecomposer, TaskPlan, TaskStep


@dataclass
class ExecutionLog:
    """执行日志 - 记录每一步的执行情况"""
    step_id: int
    tool_name: str
    description: str
    start_time: float
    end_time: float = 0
    success: bool = False
    result_summary: str = ""
    error_message: str = ""
    
    @property
    def duration(self) -> float:
        return self.end_time - self.start_time


@dataclass
class AgentResponse:
    """智能体最终响应"""
    success: bool
    query: str
    plan_summary: str
    execution_logs: List[ExecutionLog]
    results: Dict[str, Any] = field(default_factory=dict)
    total_time: float = 0
    message: str = ""


class MemeMasterAgent:
    """
    AI梗王大师 - 多工具协同智能体核心
    
    核心链路：
    用户输入 → 语义理解 → 任务拆解 → 双库检索（校园优先）
            → 梗解读 → 文案生成 → 表情包生成 → 短视频生成 → 结果整合
    """
    
    def __init__(self, database, safety_checker=None):
        """
        初始化智能体
        :param database: 数据库实例
        :param safety_checker: 安全审核器实例
        """
        self.database = database
        self.safety_checker = safety_checker
        
        # 初始化工具管理器
        self.tool_manager = create_default_tool_manager(database)
        
        # 初始化任务拆解器
        self.task_decomposer = TaskDecomposer()
        
        # 执行历史
        self.execution_history: List[AgentResponse] = []
        
        # 用户偏好记录（用于个性化推送）
        self.user_preferences = {
            "search_history": [],
            "favorite_categories": set(),
            "used_scenes": set()
        }
    
    def process_query(self, query: str) -> AgentResponse:
        """
        处理用户查询 - 智能体主入口
        :param query: 用户输入
        :return: 完整的智能体响应
        """
        start_time = time.time()
        print(f"\n{'='*50}")
        print(f"[AI梗王大师] 收到查询: {query}")
        print(f"{'='*50}")
        
        # 1. 安全审核：输入内容检查
        if self.safety_checker and not self.safety_checker.check_content(query):
            return AgentResponse(
                success=False,
                query=query,
                plan_summary="输入内容违规，已拦截",
                execution_logs=[],
                message="您的输入包含违规内容，请重新输入"
            )
        
        # 2. 任务拆解：生成执行计划
        print("\n[步骤1] 任务拆解中...")
        plan = self.task_decomposer.create_plan(query)
        print(f"[计划] {plan.summary}")
        print(f"[计划] 共 {len(plan.steps)} 个执行步骤")
        
        # 3. 执行计划：按依赖调度工具
        print("\n[步骤2] 开始执行任务...")
        execution_logs = []
        step_results: Dict[int, ToolResult] = {}
        
        for step in plan.steps:
            # 等待依赖完成
            for dep_id in step.depends_on:
                if dep_id not in step_results:
                    print(f"  ⚠️  步骤 {step.step_id} 缺少依赖步骤 {dep_id}，跳过")
                    continue
            
            # 执行当前步骤
            log = self._execute_step(step, step_results)
            execution_logs.append(log)
            
            if not log.success:
                print(f"  ❌ 步骤 {step.step_id} 执行失败: {log.error_message}")
                # 失败步骤也占位，避免后续依赖步骤报错
                step_results[step.step_id] = {}
        
        # 4. 结果整合
        print("\n[步骤3] 整合结果...")
        final_results = self._integrate_results(plan, step_results, execution_logs)
        
        # 5. 输出安全审核
        if self.safety_checker:
            # 对生成的文本内容进行审核
            text_content = str(final_results.get("explanation", "")) + \
                          str(final_results.get("copywriting", ""))
            if not self.safety_checker.check_content(text_content):
                final_results["safety_warning"] = "部分生成内容已被安全审核过滤"
        
        # 6. 更新用户偏好
        self._update_preferences(query, final_results)
        
        total_time = time.time() - start_time
        
        # 构建响应
        response = AgentResponse(
            success=True,
            query=query,
            plan_summary=plan.summary,
            execution_logs=execution_logs,
            results=final_results,
            total_time=total_time,
            message=f"任务完成，共执行 {len(execution_logs)} 个步骤，耗时 {total_time:.2f} 秒"
        )
        
        # 记录历史
        self.execution_history.append(response)
        
        print(f"\n{'='*50}")
        print(f"[完成] {response.message}")
        print(f"{'='*50}\n")
        
        return response
    
    def _execute_step(self, step: TaskStep, step_results: Dict) -> ExecutionLog:
        """
        执行单个任务步骤
        :param step: 任务步骤
        :param step_results: 已完成的步骤结果
        :return: 执行日志
        """
        log = ExecutionLog(
            step_id=step.step_id,
            tool_name=step.tool_name,
            description=step.description,
            start_time=time.time()
        )
        
        print(f"\n  🔧 执行步骤 {step.step_id}: {step.description}")
        print(f"     工具: {step.tool_name}")
        
        try:
            # 准备参数：从依赖步骤的结果中提取数据
            params = step.params.copy()
            
            # 如果依赖检索步骤，传入检索到的第一个梗数据
            if step.tool_name in ["meme_explain", "copywriting_generate", "video_generate", "emoji_generate"]:
                # 找到检索步骤的结果
                for dep_id in step.depends_on:
                    if dep_id in step_results:
                        search_data = step_results.get(dep_id)
                        if isinstance(search_data, dict) and "first_meme" in search_data:
                            params["meme_data"] = search_data["first_meme"]
                        if step.tool_name == "emoji_generate" and isinstance(search_data, dict):
                            params["keyword"] = search_data.get("keyword", params.get("keyword", ""))
                        break
            
            # 执行工具
            result = self.tool_manager.execute_tool(step.tool_name, **params)
            
            log.end_time = time.time()
            log.success = result.success
            
            if result.success:
                # 存储摘要结果供后续步骤使用
                if step.tool_name == "meme_search":
                    # 检索工具：提取第一个梗供后续使用
                    campus_memes = result.data.get("campus_memes", [])
                    internet_memes = result.data.get("internet_memes", [])
                    
                    # 优先选校园梗
                    first_meme = campus_memes[0] if campus_memes else (internet_memes[0] if internet_memes else {})
                    
                    step_results[step.step_id] = {
                        "keyword": result.data.get("keyword", ""),
                        "first_meme": first_meme,
                        "has_campus": len(campus_memes) > 0,
                        "campus_count": len(campus_memes),
                        "internet_count": len(internet_memes)
                    }
                    log.result_summary = f"找到{len(campus_memes)}条校园梗，{len(internet_memes)}条全网梗"
                else:
                    step_results[step.step_id] = result.data
                    log.result_summary = result.message
                
                print(f"     ✅ 成功: {log.result_summary}")
            else:
                log.error_message = result.message
                print(f"     ❌ 失败: {result.message}")
            
        except Exception as e:
            log.end_time = time.time()
            log.success = False
            log.error_message = str(e)
            print(f"     ❌ 异常: {e}")
        
        return log
    
    def _integrate_results(self, plan: TaskPlan, step_results: Dict, logs: List[ExecutionLog]) -> Dict:
        """
        整合所有步骤的结果
        """
        integrated = {
            "plan_summary": plan.summary,
            "steps_count": len(plan.steps),
            "success_count": sum(1 for log in logs if log.success)
        }
        
        # 提取检索结果
        search_result = None
        for step_id, result in step_results.items():
            if isinstance(result, dict) and "first_meme" in result:
                search_result = result
                integrated["search_info"] = {
                    "keyword": result.get("keyword", ""),
                    "has_campus_match": result.get("has_campus", False),
                    "campus_meme_count": result.get("campus_count", 0),
                    "internet_meme_count": result.get("internet_count", 0)
                }
                # 优先展示校园梗
                integrated["primary_meme"] = result.get("first_meme", {})
                break
        
        # 提取各工具结果
        for log in logs:
            if not log.success:
                continue
            
            tool_name = log.tool_name
            
            if tool_name == "meme_explain":
                data = step_results.get(log.step_id, {})
                if isinstance(data, dict):
                    integrated["explanation"] = data.get("explanation", "")
            
            elif tool_name == "copywriting_generate":
                data = step_results.get(log.step_id, {})
                if isinstance(data, dict):
                    integrated["copywriting"] = {
                        "scene": data.get("scene", ""),
                        "copies": data.get("copies", [])
                    }
            
            elif tool_name == "emoji_generate":
                data = step_results.get(log.step_id, {})
                if isinstance(data, dict):
                    integrated["emojis"] = data.get("emojis", [])
            
            elif tool_name == "video_generate":
                data = step_results.get(log.step_id, {})
                if isinstance(data, dict):
                    integrated["video"] = data
        
        return integrated
    
    def _update_preferences(self, query: str, results: Dict):
        """更新用户偏好（用于个性化推送）"""
        self.user_preferences["search_history"].append(query)
        
        # 记录偏好分类
        primary_meme = results.get("primary_meme", {})
        if "category" in primary_meme:
            self.user_preferences["favorite_categories"].add(primary_meme["category"])
    
    def get_recommendations(self, count: int = 5) -> List[Dict]:
        """
        基于用户偏好的个性化推荐
        :param count: 推荐数量
        :return: 推荐梗列表
        """
        # 简单实现：随机推荐，校园梗优先
        return self.database.get_random_memes(count=count, campus_ratio=0.7)
    
    def get_execution_trace(self, response: AgentResponse) -> str:
        """
        生成执行轨迹字符串（用于答辩展示多工具调度过程）
        """
        trace = f"""
━━━ AI梗王大师 执行轨迹 ━━━
查询: {response.query}
计划: {response.plan_summary}
总耗时: {response.total_time:.2f}秒

执行步骤:
"""
        for i, log in enumerate(response.execution_logs, 1):
            status = "✅" if log.success else "❌"
            trace += f"""
  {i}. [{status}] {log.description}
     工具: {log.tool_name}
     结果: {log.result_summary or log.error_message}
     耗时: {log.duration:.3f}秒
"""
        
        trace += f"\n━━━ 执行完成 ━━━"
        return trace
    
    def list_available_tools(self) -> List[Dict]:
        """列出所有可用工具"""
        return self.tool_manager.list_tools()


# 单例模式
_agent_instance: Optional[MemeMasterAgent] = None

def get_meme_master_agent(database=None, safety_checker=None) -> MemeMasterAgent:
    """获取智能体单例"""
    global _agent_instance
    if _agent_instance is None:
        from database import get_database
        from safety_check import get_safety_checker
        
        db = database or get_database()
        checker = safety_checker or get_safety_checker()
        _agent_instance = MemeMasterAgent(db, checker)
    return _agent_instance


# 测试
if __name__ == "__main__":
    from database import get_database
    from safety_check import get_safety_checker
    
    db = get_database()
    checker = get_safety_checker()
    
    agent = MemeMasterAgent(db, checker)
    
    # 测试完整流程
    print("\n" + "="*60)
    print("测试1：查询校园梗")
    print("="*60)
    result = agent.process_query("军工操场是什么梗")
    print(agent.get_execution_trace(result))
    
    print("\n" + "="*60)
    print("测试2：生成朋友圈文案")
    print("="*60)
    result = agent.process_query("早八 朋友圈文案")
    print(agent.get_execution_trace(result))

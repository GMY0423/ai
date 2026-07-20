"""
任务拆解器 - 分析用户意图，拆解为执行步骤
是智能体"思考"的核心模块
"""

import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field


@dataclass
class TaskStep:
    """任务步骤"""
    step_id: int
    tool_name: str
    description: str
    params: Dict = field(default_factory=dict)
    depends_on: List[int] = field(default_factory=list)  # 依赖的步骤ID


@dataclass
class TaskPlan:
    """任务计划"""
    original_query: str
    intent: str
    steps: List[TaskStep]
    summary: str = ""


class TaskDecomposer:
    """任务拆解器 - 将用户输入拆解为多步执行计划"""
    
    def __init__(self):
        # 意图识别关键词
        self.intent_patterns = {
            "full_pipeline": [
                r"完整.*生成",
                r"全套.*素材",
                r"一条龙",
                r"全部"
            ],
            "search_explain": [
                r"什么意思",
                r"是什么梗",
                r"解释一下",
                r"科普",
                r"解读"
            ],
            "copywriting": [
                r"文案",
                r"朋友圈",
                r"怎么说",
                r"配文",
                r"宿舍群",
                r"班级群"
            ],
            "emoji": [
                r"表情包",
                r"表情",
                r"图"
            ],
            "video": [
                r"视频",
                r"短视频",
                r"科普视频"
            ],
            "search_only": [
                r"搜一下",
                r"查找",
                r"有什么梗"
            ]
        }
    
    def analyze_intent(self, query: str) -> Tuple[str, Dict]:
        """
        分析用户意图
        :param query: 用户输入
        :return: (意图类型, 提取的参数)
        """
        query_lower = query.lower()
        params = {}
        
        # 提取关键词（第一个名词/短语作为梗关键词）
        keyword = self._extract_keyword(query)
        params["keyword"] = keyword
        
        # 提取场景
        scene = self._extract_scene(query)
        if scene:
            params["scene"] = scene
        
        # 匹配意图
        matched_intents = []
        
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query_lower):
                    matched_intents.append(intent)
                    break
        
        # 决策意图优先级
        if "full_pipeline" in matched_intents:
            return "full_pipeline", params
        elif len(matched_intents) >= 2:
            # 多个意图，执行多步
            return "multi_step", params
        elif len(matched_intents) == 1:
            return matched_intents[0], params
        else:
            # 默认执行完整流程
            return "full_pipeline", params
    
    def _extract_keyword(self, query: str) -> str:
        """从查询中提取关键词"""
        # 移除疑问词和常用词
        clean_query = re.sub(r"(什么|怎么|是|的|梗|意思|解释|一下|科普|搜|查找|有|这个|那个)", "", query)
        clean_query = clean_query.strip()
        
        if clean_query:
            # 取前10个字作为关键词
            return clean_query[:10]
        return query[:10]
    
    def _extract_scene(self, query: str) -> Optional[str]:
        """提取场景参数"""
        query_lower = query.lower()
        
        scene_mapping = {
            "朋友圈": "moments",
            "宿舍": "dorm",
            "宿舍群": "dorm",
            "班级": "class",
            "班级群": "class",
            "社团": "promotion",
            "宣传": "promotion"
        }
        
        for keyword, scene in scene_mapping.items():
            if keyword in query:
                return scene
        
        return None
    
    def create_plan(self, query: str) -> TaskPlan:
        """
        创建完整的任务执行计划
        :param query: 用户输入
        :return: 任务计划
        """
        intent, params = self.analyze_intent(query)
        keyword = params.get("keyword", "")
        scene = params.get("scene", "moments")
        
        steps = []
        step_id = 1
        
        if intent == "full_pipeline":
            # 完整流程：检索 → 解读 → 文案 → 表情包 → 短视频
            summary = f"为「{keyword}」生成完整素材包：解读+文案+表情包+短视频"
            
            # 步骤1：双库检索
            steps.append(TaskStep(
                step_id=step_id,
                tool_name="meme_search",
                description=f"从双库检索「{keyword}」相关梗",
                params={"keyword": keyword, "top_k": 3}
            ))
            step_id += 1
            
            # 步骤2：梗解读
            steps.append(TaskStep(
                step_id=step_id,
                tool_name="meme_explain",
                description="生成梗的通俗解读",
                params={"style": "funny"},
                depends_on=[1]
            ))
            step_id += 1
            
            # 步骤3：场景文案生成
            steps.append(TaskStep(
                step_id=step_id,
                tool_name="copywriting_generate",
                description=f"生成{scene}场景文案",
                params={"scene": scene},
                depends_on=[1]
            ))
            step_id += 1
            
            # 步骤4：表情包生成
            steps.append(TaskStep(
                step_id=step_id,
                tool_name="emoji_generate",
                description="生成定制表情包",
                params={"style": "cute"},
                depends_on=[1]
            ))
            step_id += 1
            
            # 步骤5：短视频生成
            steps.append(TaskStep(
                step_id=step_id,
                tool_name="video_generate",
                description="生成科普短视频",
                params={"duration": 15},
                depends_on=[1, 2]
            ))
        
        elif intent == "search_explain":
            # 仅检索+解读
            summary = f"查询「{keyword}」的含义和用法"
            
            steps.append(TaskStep(
                step_id=1,
                tool_name="meme_search",
                description=f"检索「{keyword}」",
                params={"keyword": keyword, "top_k": 3}
            ))
            steps.append(TaskStep(
                step_id=2,
                tool_name="meme_explain",
                description="生成详细解读",
                params={"style": "normal"},
                depends_on=[1]
            ))
        
        elif intent == "copywriting":
            # 文案生成
            summary = f"为「{keyword}」生成{scene}场景文案"
            
            steps.append(TaskStep(
                step_id=1,
                tool_name="meme_search",
                description=f"检索「{keyword}」获取素材",
                params={"keyword": keyword, "top_k": 1}
            ))
            steps.append(TaskStep(
                step_id=2,
                tool_name="copywriting_generate",
                description=f"生成{scene}文案",
                params={"scene": scene},
                depends_on=[1]
            ))
        
        elif intent == "emoji":
            # 表情包生成
            summary = f"为「{keyword}」生成表情包"
            
            steps.append(TaskStep(
                step_id=1,
                tool_name="meme_search",
                description=f"检索「{keyword}」",
                params={"keyword": keyword, "top_k": 1}
            ))
            steps.append(TaskStep(
                step_id=2,
                tool_name="emoji_generate",
                description="生成表情包",
                params={"style": "funny"},
                depends_on=[1]
            ))
        
        elif intent == "video":
            # 短视频生成
            summary = f"为「{keyword}」生成科普短视频"
            
            steps.append(TaskStep(
                step_id=1,
                tool_name="meme_search",
                description=f"检索「{keyword}」",
                params={"keyword": keyword, "top_k": 1}
            ))
            steps.append(TaskStep(
                step_id=2,
                tool_name="video_generate",
                description="生成短视频",
                params={"duration": 15},
                depends_on=[1]
            ))
        
        else:
            # 默认：搜索
            summary = f"搜索「{keyword}」相关的梗"
            steps.append(TaskStep(
                step_id=1,
                tool_name="meme_search",
                description=f"检索「{keyword}」",
                params={"keyword": keyword, "top_k": 5}
            ))
        
        return TaskPlan(
            original_query=query,
            intent=intent,
            steps=steps,
            summary=summary
        )
    
    def optimize_plan(self, plan: TaskPlan, search_result: Dict) -> TaskPlan:
        """
        根据检索结果优化执行计划
        比如校园梗匹配到了就优先用校园梗
        """
        # 检查是否有校园梗匹配
        has_campus = search_result.get("has_campus_match", False)
        
        if has_campus:
            # 有校园梗，添加校园特色标记
            plan.summary += "（优先展示校园专属梗）"
        
        return plan

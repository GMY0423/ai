"""
工具系统 - 智能体可调用的工具集合
采用注册机制，便于扩展新工具
"""

import os
import sys
from typing import Dict, Any, Callable, Optional, List
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    data: Any = None
    message: str = ""
    tool_name: str = ""


class BaseTool(ABC):
    """工具基类"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
    
    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """执行工具"""
        pass
    
    def get_info(self) -> Dict:
        """获取工具信息"""
        return {
            "name": self.name,
            "description": self.description
        }


class SearchTool(BaseTool):
    """知识库检索工具 - 双库检索（校园优先）"""
    
    def __init__(self, database):
        super().__init__(
            name="meme_search",
            description="从双库（校园梗库+全网梗库）中检索热梗，校园梗优先级更高"
        )
        self.database = database
    
    def execute(self, keyword: str, top_k: int = 3) -> ToolResult:
        """
        执行检索
        :param keyword: 搜索关键词
        :param top_k: 返回数量
        :return: 检索结果
        """
        try:
            campus_results, internet_results = self.database.search(keyword, top_k=top_k)
            
            result_data = {
                "keyword": keyword,
                "campus_memes": campus_results,
                "internet_memes": internet_results,
                "has_campus_match": len(campus_results) > 0,
                "total_matches": len(campus_results) + len(internet_results)
            }
            
            return ToolResult(
                success=True,
                data=result_data,
                message=f"找到 {len(campus_results)} 条校园梗，{len(internet_results)} 条全网梗",
                tool_name=self.name
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"检索失败: {str(e)}",
                tool_name=self.name
            )


class ExplanationTool(BaseTool):
    """梗解读工具 - 生成通俗易懂的梗科普"""
    
    def __init__(self):
        super().__init__(
            name="meme_explain",
            description="对梗进行通俗解读，生成梗源科普内容"
        )
    
    def execute(self, meme_data: Dict, style: str = "normal") -> ToolResult:
        """
        生成解读内容
        :param meme_data: 梗数据
        :param style: 解读风格（normal/funny/academic）
        :return: 解读文本
        """
        try:
            keyword = meme_data.get("keyword", "未知梗")
            origin = meme_data.get("origin", "网络流传")
            explanation = meme_data.get("explanation", "")
            scenarios = meme_data.get("scenarios", [])
            
            if style == "funny":
                # 搞笑风格
                explanation_text = f"""
【{keyword}】是什么梗？
━━━━━━━━━━━━━━
📌 梗源：{origin}

💡 人话翻译：
{explanation}

🎯 什么时候用：
{chr(10).join('  • ' + s for s in scenarios)}

一句话总结：懂的都懂，不懂的解释了也不懂（不是）
"""
            elif style == "academic":
                # 学术风格
                explanation_text = f"""
【{keyword}】网络流行语研究报告
━━━━━━━━━━━━━━
一、词源考证
  该词汇起源于{origin}，属于当代网络文化的典型产物。

二、语义解析
  {explanation}

三、语用场景
  该表达主要应用于以下语境：
{chr(10).join('  ' + str(i+1) + '. ' + s for i, s in enumerate(scenarios))}
"""
            else:
                # 普通风格
                explanation_text = f"""
【{keyword}】
━━━━━━━━━━━━━━
📌 来源：{origin}

💡 意思是：
{explanation}

🎯 适用场景：{', '.join(scenarios)}
"""
            
            return ToolResult(
                success=True,
                data={
                    "keyword": keyword,
                    "explanation": explanation_text.strip(),
                    "style": style
                },
                message="解读生成成功",
                tool_name=self.name
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"解读生成失败: {str(e)}",
                tool_name=self.name
            )


class CopywritingTool(BaseTool):
    """场景文案生成工具 - 生成朋友圈/宿舍/班级群等场景文案"""
    
    def __init__(self):
        super().__init__(
            name="copywriting_generate",
            description="根据梗和场景生成定制化文案，支持朋友圈、宿舍群、班级群等多种场景"
        )
    
    def execute(self, meme_data: Dict, scene: str = "moments") -> ToolResult:
        """
        生成场景文案
        :param meme_data: 梗数据
        :param scene: 场景（moments/dorm/class/group/promotion）
        :return: 生成的文案列表
        """
        try:
            keyword = meme_data.get("keyword", "")
            explanation = meme_data.get("explanation", "")
            
            copies = []
            
            if scene == "moments":
                # 朋友圈文案
                copies = [
                    f"今日份知识点：{keyword}🤔\n{explanation[:50]}...\n#今日份梗知识 #涨知识了",
                    f"原来「{keyword}」是这个意思！\n今天也是5G冲浪的一天🏄‍♀️",
                    f"谁懂啊，{keyword}真的太上头了😂\n（附解读：{explanation[:30]}）"
                ]
            elif scene == "dorm":
                # 宿舍群文案
                copies = [
                    f"家人们，{keyword}是什么意思？在线等挺急的",
                    f"笑死，{keyword}也太真实了吧@全体室友",
                    f"今日宿舍群热梗：{keyword}\n都给我用起来！"
                ]
            elif scene == "class":
                # 班级群文案
                copies = [
                    f"班级群新梗科普：{keyword}\n{explanation}",
                    f"家人们谁懂啊，{keyword}真的绝了",
                    f"通知：本周班级热梗定为「{keyword}」，请同学们熟练掌握并灵活运用"
                ]
            elif scene == "promotion":
                # 社团宣传文案
                copies = [
                    f"还不知道{keyword}？你out了！\n加入我们，一起走在冲浪第一线🌊",
                    f"{keyword}是什么？来XX社团，带你玩转所有热梗！\n我们不仅会玩，更会创造！"
                ]
            else:
                copies = [
                    f"{keyword}：{explanation}",
                    f"今日热梗分享：{keyword}"
                ]
            
            return ToolResult(
                success=True,
                data={
                    "scene": scene,
                    "keyword": keyword,
                    "copies": copies
                },
                message=f"生成了 {len(copies)} 条{scene}场景文案",
                tool_name=self.name
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"文案生成失败: {str(e)}",
                tool_name=self.name
            )


class EmojiGeneratorTool(BaseTool):
    """表情包生成工具 - 文生图接口（模拟实现）"""
    
    def __init__(self):
        super().__init__(
            name="emoji_generate",
            description="根据梗内容生成定制表情包（文生图）"
        )
    
    def execute(self, keyword: str, style: str = "cute") -> ToolResult:
        """
        生成表情包（模拟）
        :param keyword: 梗关键词
        :param style: 风格（cute/funny/cool）
        :return: 生成的表情包信息
        """
        # 实际项目中调用文生图API
        # 演示版本返回模拟数据
        mock_emojis = [
            {
                "id": f"emoji_{keyword}_1",
                "style": style,
                "text": keyword,
                "preview_url": f"/static/emojis/{keyword}_1.png",
                "description": f"{keyword}表情包 - {style}风格"
            },
            {
                "id": f"emoji_{keyword}_2",
                "style": style,
                "text": f"这也太{keyword}了",
                "preview_url": f"/static/emojis/{keyword}_2.png",
                "description": f"{keyword}表情包2"
            }
        ]
        
        return ToolResult(
            success=True,
            data={
                "keyword": keyword,
                "style": style,
                "emojis": mock_emojis,
                "count": len(mock_emojis),
                "note": "演示模式：实际使用需接入文生图API"
            },
            message=f"生成了 {len(mock_emojis)} 张表情包",
            tool_name=self.name
        )


class VideoGeneratorTool(BaseTool):
    """短视频生成工具 - 科普短视频生成（模拟实现）"""
    
    def __init__(self):
        super().__init__(
            name="video_generate",
            description="自动生成梗科普短视频（文字+配音+字幕）"
        )
    
    def execute(self, meme_data: Dict, duration: int = 15) -> ToolResult:
        """
        生成短视频（模拟）
        :param meme_data: 梗数据
        :param duration: 视频时长（秒）
        :return: 视频信息
        """
        keyword = meme_data.get("keyword", "热梗")
        explanation = meme_data.get("explanation", "")
        
        # 模拟视频生成
        video_info = {
            "id": f"video_{keyword}",
            "title": f"【{keyword}】是什么梗？{duration}秒带你看懂",
            "duration": duration,
            "script": [
                f"你知道「{keyword}」是什么意思吗？",
                explanation[:50],
                "关注我，每天一个热梗小知识！"
            ],
            "video_url": f"/static/videos/{keyword}.mp4",
            "thumbnail_url": f"/static/videos/{keyword}_cover.jpg",
            "note": "演示模式：实际使用需接入视频生成API"
        }
        
        return ToolResult(
            success=True,
            data=video_info,
            message=f"短视频生成完成，时长{duration}秒",
            tool_name=self.name
        )


class ToolManager:
    """工具管理器 - 注册、查找、执行工具"""
    
    def __init__(self):
        self.tools: Dict[str, BaseTool] = {}
    
    def register_tool(self, tool: BaseTool):
        """注册工具"""
        self.tools[tool.name] = tool
    
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """获取工具"""
        return self.tools.get(name)
    
    def execute_tool(self, tool_name: str, **kwargs) -> ToolResult:
        """执行指定工具"""
        tool = self.get_tool(tool_name)
        if not tool:
            return ToolResult(
                success=False,
                message=f"工具不存在: {tool_name}"
            )
        return tool.execute(**kwargs)
    
    def list_tools(self) -> List[Dict]:
        """列出所有可用工具"""
        return [tool.get_info() for tool in self.tools.values()]


def create_default_tool_manager(database) -> ToolManager:
    """创建默认工具管理器，注册所有基础工具"""
    manager = ToolManager()
    
    # 注册检索工具
    manager.register_tool(SearchTool(database))
    
    # 注册解读工具
    manager.register_tool(ExplanationTool())
    
    # 注册文案生成工具
    manager.register_tool(CopywritingTool())
    
    # 注册表情包生成工具
    manager.register_tool(EmojiGeneratorTool())
    
    # 注册短视频生成工具
    manager.register_tool(VideoGeneratorTool())
    
    return manager

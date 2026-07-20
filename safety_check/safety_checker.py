"""
安全审核模块 - 双重审核机制
第一层：关键词过滤（快速拦截）
第二层：AI语义审核（深度识别）
用于入库前内容审核、生成内容审核
"""

import re
import os
from typing import Tuple, List, Dict, Optional
from enum import Enum


class RiskLevel(Enum):
    """风险等级"""
    SAFE = "safe"           # 安全
    LOW = "low"             # 低风险（需关注）
    MEDIUM = "medium"       # 中风险（建议拦截）
    HIGH = "high"           # 高风险（必须拦截）


class KeywordFilter:
    """第一层：关键词过滤器 - 基于敏感词库的快速匹配"""
    
    def __init__(self, custom_keywords: List[str] = None):
        """
        初始化关键词过滤器
        :param custom_keywords: 自定义敏感词列表
        """
        # 内置敏感词分类
        self.sensitive_words = {
            "violence": ["暴力", "打架", "血腥", "自残", "自杀", "恐怖", "杀人"],
            "pornography": ["色情", "黄色", "淫秽", "低俗", "性暗示"],
            "politics": ["敏感政治词1", "敏感政治词2"],  # 实际项目替换为真实敏感词
            "abuse": ["傻逼", "脑残", "智障", "废物", "垃圾人"],
            "fraud": ["诈骗", "传销", "赌博", "博彩"],
            "drugs": ["毒品", "吸毒", "贩毒", "大麻"]
        }
        
        # 自定义关键词
        if custom_keywords:
            self.sensitive_words["custom"] = custom_keywords
        
        # 编译正则（用于高效匹配）
        self._compile_patterns()
    
    def _compile_patterns(self):
        """编译所有敏感词正则模式"""
        all_words = []
        for category, words in self.sensitive_words.items():
            all_words.extend(words)
        
        # 转义特殊字符并编译
        escaped_words = [re.escape(word) for word in all_words]
        self.pattern = re.compile("|".join(escaped_words), re.IGNORECASE)
    
    def check(self, text: str) -> Tuple[bool, List[str], RiskLevel]:
        """
        执行关键词检查
        :param text: 待检查文本
        :return: (是否安全, 命中的敏感词列表, 风险等级)
        """
        if not text:
            return True, [], RiskLevel.SAFE
        
        matches = self.pattern.findall(text)
        
        if not matches:
            return True, [], RiskLevel.SAFE
        
        # 去重
        unique_matches = list(set(matches))
        
        # 判断风险等级
        hit_count = len(unique_matches)
        if hit_count >= 3:
            risk_level = RiskLevel.HIGH
        elif hit_count >= 2:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW
        
        return False, unique_matches, risk_level
    
    def add_keywords(self, words: List[str], category: str = "custom"):
        """添加敏感词"""
        if category not in self.sensitive_words:
            self.sensitive_words[category] = []
        self.sensitive_words[category].extend(words)
        self._compile_patterns()


class AISemanticChecker:
    """第二层：AI语义审核器 - 深度语义风险识别
    
    演示版本：基于规则的语义分析
    实际项目：接入大模型API进行语义审核
    """
    
    def __init__(self):
        # 风险模式（正则规则）
        self.risk_patterns = {
            "encourage_violence": [
                r"一起去.*打",
                r"教你怎么.*报复",
                r"就应该.*揍"
            ],
            "negative_guidance": [
                r"不读书也能.*赚大钱",
                r"学习没用"
            ],
            "personal_attack": [
                r"你就是个.*",
                r"你这种人.*"
            ]
        }
        
        # 编译正则
        self.compiled_patterns = {}
        for risk_type, patterns in self.risk_patterns.items():
            self.compiled_patterns[risk_type] = [
                re.compile(p, re.IGNORECASE) for p in patterns
            ]
    
    def check(self, text: str) -> Tuple[bool, List[str], RiskLevel]:
        """
        执行语义审核
        :param text: 待检查文本
        :return: (是否安全, 命中的风险类型, 风险等级)
        """
        if not text:
            return True, [], RiskLevel.SAFE
        
        hit_risks = []
        
        for risk_type, patterns in self.compiled_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    hit_risks.append(risk_type)
                    break
        
        if not hit_risks:
            return True, [], RiskLevel.SAFE
        
        # 判断风险等级
        if "encourage_violence" in hit_risks:
            risk_level = RiskLevel.HIGH
        elif "personal_attack" in hit_risks:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW
        
        return False, hit_risks, risk_level
    
    def check_with_llm(self, text: str, llm_client=None) -> Tuple[bool, Dict, RiskLevel]:
        """
        使用大模型进行深度审核（需接入LLM API）
        :param text: 待检查文本
        :param llm_client: 大模型客户端
        :return: (是否安全, 详细审核结果, 风险等级)
        """
        if llm_client is None:
            # 没有LLM时降级为规则审核
            is_safe, risks, level = self.check(text)
            return is_safe, {"hit_types": risks, "method": "rule_based"}, level
        
        # 实际项目中调用大模型审核API
        # prompt = f"请判断以下内容是否包含违规内容：{text}"
        # response = llm_client.chat(prompt)
        # ... 解析结果
        
        # 演示：直接返回规则结果
        return self.check(text)


class DualSafetyChecker:
    """双重安全审核器 - 组合关键词过滤 + AI语义审核"""
    
    def __init__(self, custom_keywords: List[str] = None):
        """
        初始化双重审核器
        :param custom_keywords: 自定义敏感词
        """
        self.keyword_filter = KeywordFilter(custom_keywords)
        self.semantic_checker = AISemanticChecker()
        
        # 统计信息
        self.stats = {
            "total_checked": 0,
            "keyword_blocked": 0,
            "semantic_blocked": 0,
            "passed": 0
        }
    
    def check_content(self, text: str, detailed: bool = False) -> bool:
        """
        执行完整双重审核
        :param text: 待审核文本
        :param detailed: 是否返回详细信息
        :return: True=安全通过, False=违规拦截（detailed=False时）
                 detailed=True时返回详细结果字典
        """
        self.stats["total_checked"] += 1
        
        # 第一层：关键词快速过滤
        keyword_safe, hit_words, keyword_risk = self.keyword_filter.check(text)
        
        if not keyword_safe and keyword_risk in [RiskLevel.MEDIUM, RiskLevel.HIGH]:
            # 中高风险直接拦截
            self.stats["keyword_blocked"] += 1
            if detailed:
                return {
                    "passed": False,
                    "blocked_by": "keyword_filter",
                    "hit_words": hit_words,
                    "risk_level": keyword_risk.value,
                    "message": f"内容包含敏感词: {', '.join(hit_words)}"
                }
            return False
        
        # 第二层：AI语义深度审核
        semantic_safe, hit_risks, semantic_risk = self.semantic_checker.check(text)
        
        if not semantic_safe:
            self.stats["semantic_blocked"] += 1
            if detailed:
                return {
                    "passed": False,
                    "blocked_by": "semantic_check",
                    "hit_types": hit_risks,
                    "risk_level": semantic_risk.value,
                    "message": f"内容存在语义风险: {', '.join(hit_risks)}"
                }
            return False
        
        # 全部通过
        self.stats["passed"] += 1
        if detailed:
            return {
                "passed": True,
                "blocked_by": None,
                "risk_level": RiskLevel.SAFE.value,
                "message": "内容安全，审核通过"
            }
        return True
    
    def batch_check(self, texts: List[str]) -> List[bool]:
        """批量审核"""
        return [self.check_content(text) for text in texts]
    
    def get_stats(self) -> Dict:
        """获取审核统计"""
        return self.stats.copy()
    
    def reset_stats(self):
        """重置统计"""
        self.stats = {
            "total_checked": 0,
            "keyword_blocked": 0,
            "semantic_blocked": 0,
            "passed": 0
        }


# 单例
_checker_instance: Optional[DualSafetyChecker] = None

def get_safety_checker() -> DualSafetyChecker:
    """获取安全审核器单例"""
    global _checker_instance
    if _checker_instance is None:
        _checker_instance = DualSafetyChecker()
    return _checker_instance


# 测试
if __name__ == "__main__":
    checker = DualSafetyChecker()
    
    test_cases = [
        "今天天气真好，适合去军工操场散步",
        "这个傻逼太讨厌了",
        "教你怎么报复室友",
        "哈基米哈基米，好可爱的小猫"
    ]
    
    print("安全审核测试:")
    for text in test_cases:
        result = checker.check_content(text, detailed=True)
        status = "✓ 通过" if result["passed"] else "✗ 拦截"
        print(f"\n[{status}] {text}")
        if not result["passed"]:
            print(f"  原因: {result['message']}")
    
    print(f"\n统计: {checker.get_stats()}")

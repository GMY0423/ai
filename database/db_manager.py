"""
数据库管理模块
负责双库（校园梗库 + 全网梗库）的加载、检索、增删改查
核心逻辑：校园梗库检索优先级 > 全网梗库
"""

import json
import os
from typing import List, Dict, Optional, Tuple
from datetime import datetime


class MemeDatabase:
    """双库梗数据库管理器"""
    
    def __init__(self, campus_db_path: str = None, internet_db_path: str = None):
        """
        初始化数据库
        :param campus_db_path: 校园梗库路径
        :param internet_db_path: 全网梗库路径
        """
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.campus_db_path = campus_db_path or os.path.join(base_dir, "campus_memes.json")
        self.internet_db_path = internet_db_path or os.path.join(base_dir, "internet_memes.json")
        
        self.campus_memes: List[Dict] = []
        self.internet_memes: List[Dict] = []
        
        self._load_databases()
    
    def _load_databases(self):
        """加载两个数据库"""
        # 加载校园梗库
        if os.path.exists(self.campus_db_path):
            with open(self.campus_db_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.campus_memes = data.get("memes", [])
                self.campus_version = data.get("version", "1.0.0")
                self.campus_last_updated = data.get("last_updated", "")
        else:
            self.campus_memes = []
            self.campus_version = "1.0.0"
            self.campus_last_updated = ""
        
        # 加载全网梗库
        if os.path.exists(self.internet_db_path):
            with open(self.internet_db_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.internet_memes = data.get("memes", [])
                self.internet_version = data.get("version", "1.0.0")
                self.internet_last_updated = data.get("last_updated", "")
        else:
            self.internet_memes = []
            self.internet_version = "1.0.0"
            self.internet_last_updated = ""
    
    def _save_campus_db(self):
        """保存校园梗库到文件"""
        data = {
            "version": self.campus_version,
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "total_count": len(self.campus_memes),
            "memes": self.campus_memes
        }
        with open(self.campus_db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _save_internet_db(self):
        """保存全网梗库到文件"""
        data = {
            "version": self.internet_version,
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "total_count": len(self.internet_memes),
            "memes": self.internet_memes
        }
        with open(self.internet_db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def search(self, keyword: str, top_k: int = 5) -> Tuple[List[Dict], List[Dict]]:
        """
        双库检索（校园优先）
        :param keyword: 搜索关键词
        :param top_k: 每个库返回的结果数量
        :return: (校园梗结果, 全网梗结果)
        """
        keyword_lower = keyword.lower()
        
        # 校园梗库检索
        campus_results = []
        for meme in self.campus_memes:
            score = self._calc_match_score(meme, keyword_lower, is_campus=True)
            if score > 0:
                campus_results.append({"score": score, "meme": meme})
        
        # 全网梗库检索
        internet_results = []
        for meme in self.internet_memes:
            score = self._calc_match_score(meme, keyword_lower, is_campus=False)
            if score > 0:
                internet_results.append({"score": score, "meme": meme})
        
        # 按匹配度排序
        campus_results.sort(key=lambda x: x["score"], reverse=True)
        internet_results.sort(key=lambda x: x["score"], reverse=True)
        
        # 提取meme数据
        campus_top = [item["meme"] for item in campus_results[:top_k]]
        internet_top = [item["meme"] for item in internet_results[:top_k]]
        
        return campus_top, internet_top
    
    def _calc_match_score(self, meme: Dict, keyword: str, is_campus: bool) -> float:
        """
        计算匹配度分数
        :param meme: 梗数据
        :param keyword: 关键词（小写）
        :param is_campus: 是否校园梗（校园梗有基础加权）
        :return: 匹配分数
        """
        score = 0.0
        base_weight = 1.2 if is_campus else 1.0  # 校园梗基础加权
        
        # 关键词完全匹配（最高权重）
        if "keyword" in meme and keyword == meme["keyword"].lower():
            score += 100 * base_weight
        
        # 关键词包含匹配
        if "keyword" in meme and keyword in meme["keyword"].lower():
            score += 50 * base_weight
        
        # 内容匹配
        if "content" in meme and keyword in meme["content"].lower():
            score += 30 * base_weight
        
        # 释义匹配
        if "explanation" in meme and keyword in meme["explanation"].lower():
            score += 15 * base_weight
        
        # 标签匹配
        if "tags" in meme:
            for tag in meme["tags"]:
                if keyword in tag.lower():
                    score += 20 * base_weight
        
        # 分类匹配
        if "category" in meme and keyword in meme["category"].lower():
            score += 10 * base_weight
        
        # 热度加权
        popularity = meme.get("popularity", 50)
        score += (popularity / 100) * 5
        
        return score
    
    def add_campus_meme(self, meme_data: Dict) -> bool:
        """
        添加校园梗
        :param meme_data: 梗数据
        :return: 是否成功
        """
        # 检查是否已存在
        keyword = meme_data.get("keyword", "")
        for existing in self.campus_memes:
            if existing["keyword"] == keyword:
                return False  # 已存在，不重复添加
        
        # 生成ID
        new_id = f"hrbeu_{len(self.campus_memes) + 1:03d}"
        meme_data["id"] = new_id
        
        # 设置默认值
        meme_data.setdefault("popularity", 60)
        meme_data.setdefault("tags", [])
        meme_data.setdefault("scenarios", [])
        
        self.campus_memes.append(meme_data)
        self._save_campus_db()
        return True
    
    def add_internet_meme(self, meme_data: Dict) -> bool:
        """
        添加全网梗
        :param meme_data: 梗数据
        :return: 是否成功
        """
        # 检查是否已存在
        keyword = meme_data.get("keyword", "")
        for existing in self.internet_memes:
            if existing["keyword"] == keyword:
                return False  # 已存在，不重复添加
        
        # 生成ID
        new_id = f"net_{len(self.internet_memes) + 1:03d}"
        meme_data["id"] = new_id
        
        # 设置默认值
        meme_data.setdefault("popularity", 60)
        meme_data.setdefault("tags", [])
        meme_data.setdefault("scenarios", [])
        
        self.internet_memes.append(meme_data)
        self._save_internet_db()
        return True
    
    def get_random_memes(self, count: int = 5, campus_ratio: float = 0.6) -> List[Dict]:
        """
        随机获取推荐梗（用于个性化推送）
        :param count: 数量
        :param campus_ratio: 校园梗占比
        :return: 梗列表
        """
        import random
        
        campus_count = int(count * campus_ratio)
        internet_count = count - campus_count
        
        campus_sample = random.sample(
            self.campus_memes, 
            min(campus_count, len(self.campus_memes))
        )
        internet_sample = random.sample(
            self.internet_memes, 
            min(internet_count, len(self.internet_memes))
        )
        
        result = campus_sample + internet_sample
        random.shuffle(result)
        return result
    
    def get_stats(self) -> Dict:
        """获取数据库统计信息"""
        return {
            "campus_total": len(self.campus_memes),
            "internet_total": len(self.internet_memes),
            "campus_categories": list(set(m.get("category", "其他") for m in self.campus_memes)),
            "campus_last_updated": self.campus_last_updated,
            "internet_last_updated": self.internet_last_updated
        }
    
    def get_by_category(self, category: str, is_campus: bool = True) -> List[Dict]:
        """按分类获取梗"""
        if is_campus:
            return [m for m in self.campus_memes if m.get("category") == category]
        else:
            return [m for m in self.internet_memes if category in m.get("tags", [])]


# 单例模式
_db_instance: Optional[MemeDatabase] = None

def get_database() -> MemeDatabase:
    """获取数据库单例"""
    global _db_instance
    if _db_instance is None:
        _db_instance = MemeDatabase()
    return _db_instance

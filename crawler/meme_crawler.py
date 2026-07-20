"""
爬虫模块 - 全网热梗自动抓取
支持多数据源：微博热搜、抖音热梗、B站热词等
包含：数据抓取、清洗去重、定时调度
"""

import os
import sys
import json
import time
import random
from datetime import datetime
from typing import List, Dict, Optional
from abc import ABC, abstractmethod

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class BaseCrawler(ABC):
    """爬虫基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.last_run_time = None
    
    @abstractmethod
    def fetch(self) -> List[Dict]:
        """抓取数据，返回原始梗数据列表"""
        pass
    
    def run(self) -> List[Dict]:
        """执行一次抓取"""
        print(f"[{self.name}] 开始抓取...")
        self.last_run_time = datetime.now()
        try:
            results = self.fetch()
            print(f"[{self.name}] 抓取完成，共获取 {len(results)} 条数据")
            return results
        except Exception as e:
            print(f"[{self.name}] 抓取失败: {e}")
            return []


class WeiboHotCrawler(BaseCrawler):
    """微博热搜爬虫（模拟实现）"""
    
    def __init__(self):
        super().__init__("微博热搜")
    
    def fetch(self) -> List[Dict]:
        """模拟抓取微博热搜热梗"""
        # 实际项目中这里替换为真实API调用
        mock_data = [
            {
                "keyword": "新梗示例1",
                "origin": "微博热搜",
                "explanation": "这是一个来自微博的新热梗示例",
                "popular_time": datetime.now().strftime("%Y年%m月"),
                "scenarios": ["日常聊天", "朋友圈"],
                "tags": ["热搜", "新梗"],
                "popularity": random.randint(70, 95)
            },
            {
                "keyword": "新梗示例2",
                "origin": "微博热搜榜",
                "explanation": "另一个微博热门梗的示例数据",
                "popular_time": datetime.now().strftime("%Y年%m月"),
                "scenarios": ["吐槽", "搞笑"],
                "tags": ["热门", "搞笑"],
                "popularity": random.randint(65, 90)
            }
        ]
        time.sleep(0.5)  # 模拟网络延迟
        return mock_data


class DouyinHotCrawler(BaseCrawler):
    """抖音热梗爬虫（模拟实现）"""
    
    def __init__(self):
        super().__init__("抖音热梗")
    
    def fetch(self) -> List[Dict]:
        """模拟抓取抖音热门梗"""
        mock_data = [
            {
                "keyword": "抖音新梗1",
                "origin": "抖音挑战榜",
                "explanation": "来自抖音的热门挑战梗示例",
                "popular_time": datetime.now().strftime("%Y年%m月"),
                "scenarios": ["短视频", "模仿"],
                "tags": ["抖音", "挑战"],
                "popularity": random.randint(75, 98)
            }
        ]
        time.sleep(0.3)
        return mock_data


class BilibiliHotCrawler(BaseCrawler):
    """B站热词爬虫（模拟实现）"""
    
    def __init__(self):
        super().__init__("B站热词")
    
    def fetch(self) -> List[Dict]:
        """模拟抓取B站热门梗"""
        mock_data = [
            {
                "keyword": "B站热梗1",
                "origin": "B站弹幕热词",
                "explanation": "B站弹幕文化衍生的热门梗示例",
                "popular_time": datetime.now().strftime("%Y年%m月"),
                "scenarios": ["弹幕", "二次元"],
                "tags": ["B站", "弹幕"],
                "popularity": random.randint(60, 85)
            }
        ]
        time.sleep(0.4)
        return mock_data


class DataCleaner:
    """数据清洗器 - 去重、格式化、标准化"""
    
    def __init__(self):
        self.seen_keywords = set()
    
    def clean(self, raw_data: List[Dict]) -> List[Dict]:
        """
        清洗原始数据
        :param raw_data: 原始抓取数据
        :return: 清洗后的数据
        """
        cleaned = []
        
        for item in raw_data:
            # 1. 关键词去重
            keyword = item.get("keyword", "").strip()
            if not keyword or keyword in self.seen_keywords:
                continue
            
            # 2. 字段标准化
            cleaned_item = {
                "keyword": keyword,
                "origin": item.get("origin", "网络"),
                "explanation": item.get("explanation", "").strip(),
                "popular_time": item.get("popular_time", "未知"),
                "scenarios": item.get("scenarios", ["日常聊天"]),
                "tags": item.get("tags", []),
                "popularity": item.get("popularity", 60)
            }
            
            # 3. 有效性检查
            if len(cleaned_item["explanation"]) < 5:
                continue  # 释义太短，跳过
            
            self.seen_keywords.add(keyword)
            cleaned.append(cleaned_item)
        
        print(f"[数据清洗] 原始 {len(raw_data)} 条，清洗后 {len(cleaned)} 条")
        return cleaned
    
    def reset(self):
        """重置去重集合"""
        self.seen_keywords.clear()


class CrawlerScheduler:
    """爬虫调度器 - 管理多个爬虫、定时执行、自动入库"""
    
    def __init__(self, database=None, safety_checker=None):
        """
        初始化调度器
        :param database: 数据库实例（可选，用于自动入库）
        :param safety_checker: 安全审核实例（可选，入库前审核）
        """
        self.crawlers: List[BaseCrawler] = []
        self.cleaner = DataCleaner()
        self.database = database
        self.safety_checker = safety_checker
        self.is_running = False
    
    def register_crawler(self, crawler: BaseCrawler):
        """注册爬虫"""
        self.crawlers.append(crawler)
        print(f"[调度器] 已注册爬虫: {crawler.name}")
    
    def run_all(self) -> List[Dict]:
        """
        执行所有爬虫，返回合并清洗后的结果
        :return: 清洗后的所有梗数据
        """
        all_raw_data = []
        
        # 1. 执行所有爬虫
        for crawler in self.crawlers:
            raw_data = crawler.run()
            all_raw_data.extend(raw_data)
        
        # 2. 数据清洗去重
        self.cleaner.reset()
        cleaned_data = self.cleaner.clean(all_raw_data)
        
        # 3. 安全审核（如果配置了）
        if self.safety_checker:
            print("[调度器] 执行安全审核...")
            safe_data = []
            for item in cleaned_data:
                if self.safety_checker.check_content(item["keyword"] + " " + item["explanation"]):
                    safe_data.append(item)
                else:
                    print(f"[调度器] 过滤违规内容: {item['keyword']}")
            cleaned_data = safe_data
            print(f"[调度器] 安全审核后剩余 {len(cleaned_data)} 条")
        
        # 4. 自动入库（如果配置了数据库）
        if self.database:
            added_count = 0
            for item in cleaned_data:
                if self.database.add_internet_meme(item):
                    added_count += 1
            print(f"[调度器] 自动入库完成，新增 {added_count} 条")
        
        return cleaned_data
    
    def start_scheduled(self, interval_hours: int = 6):
        """
        启动定时抓取（后台线程）
        :param interval_hours: 间隔小时数
        """
        import threading
        
        def scheduled_worker():
            self.is_running = True
            while self.is_running:
                print(f"\n[定时任务] 开始执行爬虫任务 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                self.run_all()
                print(f"[定时任务] 执行完成，下次执行在 {interval_hours} 小时后")
                time.sleep(interval_hours * 3600)
        
        thread = threading.Thread(target=scheduled_worker, daemon=True)
        thread.start()
        print(f"[调度器] 定时任务已启动，每 {interval_hours} 小时执行一次")
    
    def stop_scheduled(self):
        """停止定时任务"""
        self.is_running = False
        print("[调度器] 定时任务已停止")


def create_default_scheduler(database=None, safety_checker=None) -> CrawlerScheduler:
    """
    创建默认配置的爬虫调度器
    :param database: 数据库实例
    :param safety_checker: 安全审核实例
    :return: 已注册所有默认爬虫的调度器
    """
    scheduler = CrawlerScheduler(database=database, safety_checker=safety_checker)
    
    # 注册默认爬虫
    scheduler.register_crawler(WeiboHotCrawler())
    scheduler.register_crawler(DouyinHotCrawler())
    scheduler.register_crawler(BilibiliHotCrawler())
    
    return scheduler


# 测试
if __name__ == "__main__":
    scheduler = create_default_scheduler()
    results = scheduler.run_all()
    print(f"\n最终获取 {len(results)} 条热梗:")
    for item in results:
        print(f"  - {item['keyword']}: {item['explanation'][:30]}...")

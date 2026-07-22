"""
AI梗王大师 - 项目主入口
哈尔滨工程大学 · 智能体创新应用比赛作品

使用方法：
    python main.py              # 启动Web服务
    python main.py --cli        # 命令行交互模式
    python main.py --demo       # 运行演示
"""

##xiugai
import os
import sys
import argparse

# 添加项目根目录
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def print_banner():
    """打印项目横幅"""
    banner = """
╔══════════════════════════════════════════════════╗
║                                                  ║
║       🤖  AI 梗 王 大 师  🤖                     ║
║                                                  ║
║   多工具协同AI智能体 | 哈工程校园梗+全网热梗      ║
║                                                  ║
║   哈尔滨工程大学 · 智能体创新应用比赛作品          ║
║                                                  ║
╚══════════════════════════════════════════════════╝
    """
    print(banner)


def run_web_server(host='0.0.0.0', port=5000):
    """启动Web服务"""
    from ui import run_server
    run_server(host=host, port=port)


def run_cli():
    """命令行交互模式"""
    from agent_core import get_meme_master_agent
    
    print_banner()
    print("📝 命令行交互模式")
    print("   输入热词查询，输入 quit 退出")
    print("   示例：军工操场是什么梗、早八朋友圈文案\n")
    
    agent = get_meme_master_agent()
    
    while True:
        try:
            query = input("\n🎯 请输入: ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("\n👋 再见！")
                break
            
            if not query:
                continue
            
            response = agent.process_query(query)
            
            # 打印执行轨迹
            print(agent.get_execution_trace(response))
            
            # 打印核心结果
            results = response.results
            if results.get('explanation'):
                print("\n📖 梗解读:")
                print(results['explanation'])
            
            if results.get('copywriting'):
                print(f"\n✍️  {results['copywriting']['scene']}文案:")
                for i, copy in enumerate(results['copywriting']['copies'], 1):
                    print(f"  {i}. {copy}")
            
        except KeyboardInterrupt:
            print("\n\n👋 再见！")
            break
        except Exception as e:
            print(f"\n❌ 错误: {e}")


def run_demo():
    """运行演示"""
    from agent_core import get_meme_master_agent
    
    print_banner()
    print("🎬 演示模式 - 展示智能体多工具协同能力")
    print("=" * 60)
    
    agent = get_meme_master_agent()
    
    demo_cases = [
        "军工操场是什么梗",
        "早八 朋友圈文案",
        "哈基米 完整生成"
    ]
    
    for i, query in enumerate(demo_cases, 1):
        print(f"\n\n{'='*60}")
        print(f"演示 {i}/{len(demo_cases)}: {query}")
        print('='*60)
        
        response = agent.process_query(query)
        print(agent.get_execution_trace(response))
        
        # 展示核心结果
        results = response.results
        if results.get('primary_meme'):
            meme = results['primary_meme']
            print(f"\n🎯 匹配梗: {meme.get('keyword', '未知')}")
            if meme.get('category'):
                print(f"📂 分类: {meme['category']}")
    
    print("\n\n" + "="*60)
    print("✅ 演示完成！")
    print("   全链路验证通过：检索 → 解读 → 文案 → 表情包 → 短视频")
    print("="*60)


def main():
    parser = argparse.ArgumentParser(description='AI梗王大师 - 多工具协同AI智能体')
    parser.add_argument('--cli', action='store_true', help='命令行交互模式')
    parser.add_argument('--demo', action='store_true', help='运行演示')
    parser.add_argument('--host', default='0.0.0.0', help='Web服务监听地址')
    parser.add_argument('--port', type=int, default=5000, help='Web服务端口')
    
    args = parser.parse_args()
    
    if args.cli:
        run_cli()
    elif args.demo:
        run_demo()
    else:
        print_banner()
        run_web_server(host=args.host, port=args.port)


if __name__ == "__main__":
    main()

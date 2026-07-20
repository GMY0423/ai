"""
Web服务 - Flask后端API
提供前端页面和智能体API接口
"""

import os
import sys
import json
from flask import Flask, render_template, request, jsonify, send_from_directory

# 添加项目根目录
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = Flask(__name__, 
            static_folder='static',
            template_folder='.')

# 全局智能体实例
_agent = None


def get_agent():
    """获取智能体实例（懒加载）"""
    global _agent
    if _agent is None:
        from agent_core import get_meme_master_agent
        _agent = get_meme_master_agent()
    return _agent


@app.route('/')
def index():
    """首页"""
    return send_from_directory('.', 'index.html')


@app.route('/api/generate', methods=['POST'])
def api_generate():
    """
    生成接口 - 智能体主入口
    请求体: { query: str, scene: str }
    """
    try:
        data = request.get_json()
        query = data.get('query', '')
        scene = data.get('scene', 'moments')
        
        if not query:
            return jsonify({
                "success": False,
                "message": "查询内容不能为空"
            })
        
        # 如果指定了场景，拼接到查询中
        full_query = query
        if scene and scene != 'moments':
            scene_names = {
                'dorm': '宿舍群',
                'class': '班级群', 
                'promotion': '社团宣传'
            }
            if scene in scene_names:
                full_query = f"{query} {scene_names[scene]}文案"
        
        # 调用智能体
        agent = get_agent()
        response = agent.process_query(full_query)
        
        # 获取执行轨迹
        execution_trace = agent.get_execution_trace(response)
        
        # 构建返回
        result = {
            "success": response.success,
            "query": response.query,
            "plan_summary": response.plan_summary,
            "total_time": response.total_time,
            "results": response.results,
            "execution_trace": execution_trace,
            "message": response.message
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"服务器错误: {str(e)}"
        }), 500


@app.route('/api/stats')
def api_stats():
    """获取数据库统计"""
    try:
        from database import get_database
        db = get_database()
        stats = db.get_stats()
        return jsonify({
            "success": True,
            "data": stats
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route('/api/recommend')
def api_recommend():
    """获取推荐梗"""
    try:
        agent = get_agent()
        count = int(request.args.get('count', 6))
        recommendations = agent.get_recommendations(count=count)
        return jsonify({
            "success": True,
            "data": recommendations
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route('/api/search')
def api_search():
    """搜索梗"""
    try:
        keyword = request.args.get('keyword', '')
        from database import get_database
        db = get_database()
        campus, internet = db.search(keyword, top_k=5)
        return jsonify({
            "success": True,
            "campus_memes": campus,
            "internet_memes": internet
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route('/api/tools')
def api_tools():
    """列出可用工具"""
    try:
        agent = get_agent()
        tools = agent.list_available_tools()
        return jsonify({
            "success": True,
            "tools": tools
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        })


def run_server(host='0.0.0.0', port=5000, debug=False):
    """启动Web服务"""
    print(f"🤖 AI梗王大师 Web服务启动中...")
    print(f"📡 地址: http://{host}:{port}")
    print(f"📖 前端页面: http://{host}:{port}/")
    print()
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    run_server(debug=True)

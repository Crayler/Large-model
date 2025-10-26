#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
直接读取data目录中的PKL文件并可视化
真实数据可视化工具
"""

import sys
import os
import pickle
import json
import logging
from pathlib import Path
from typing import Dict, List, Any
import webbrowser

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.append(str(project_root))

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 定义简单的类来处理PKL反序列化
class SimpleCase:
    """简单案例类 - 用于PKL反序列化"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class SimpleArticle:
    """简单法条类 - 用于PKL反序列化"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class RealDataVisualizer:
    """真实数据可视化器 - 直接读取PKL文件"""
    
    def __init__(self):
        """初始化"""
        self.data_dir = Path("data/processed")
        self.kg_file = self.data_dir / "knowledge_graph" / "knowledge_graph.pkl"
        self.kg_meta_file = self.data_dir / "knowledge_graph" / "knowledge_graph.meta.json"
        self.cases_file = self.data_dir / "criminal" / "criminal_cases.pkl"
        self.articles_file = self.data_dir / "criminal" / "criminal_articles.pkl"
        
        self.kg_data = None
        self.cases_data = None
        self.articles_data = None
        
        logger.info("真实数据可视化器初始化完成")
    
    def load_all_data(self) -> bool:
        """加载所有数据文件"""
        print("📁 正在加载真实数据文件...")
        
        try:
            # 1. 加载知识图谱数据（这个文件通常是纯字典，不需要类定义）
            if self.kg_file.exists():
                with open(self.kg_file, 'rb') as f:
                    self.kg_data = pickle.load(f)
                print(f"✅ 知识图谱数据: {self.kg_file}")
                
                # 显示知识图谱统计
                if isinstance(self.kg_data, dict):
                    print(f"   - 罪名种类: {self.kg_data.get('total_crimes', 0)}")
                    print(f"   - 法条数量: {self.kg_data.get('total_articles', 0)}")
                    print(f"   - 关系总数: {self.kg_data.get('total_relations', 0)}")
            else:
                print(f"⚠️  知识图谱文件不存在: {self.kg_file}")
                return False
            
            # 2. 加载案例数据（可能包含自定义类对象）
            if self.cases_file.exists():
                try:
                    # 尝试导入必要的类
                    try:
                        from src.domains.entities import SimpleCase as DomainCase
                        # 将导入的类注册到全局命名空间
                        globals()['SimpleCase'] = DomainCase
                    except ImportError:
                        # 如果导入失败，使用我们定义的简单类
                        pass
                    
                    with open(self.cases_file, 'rb') as f:
                        self.cases_data = pickle.load(f)
                    print(f"✅ 案例数据: {self.cases_file}")
                    print(f"   - 案例数量: {len(self.cases_data) if isinstance(self.cases_data, list) else '未知'}")
                except Exception as e:
                    print(f"⚠️  案例数据加载失败: {e}")
                    print(f"   提示: 案例数据包含自定义类对象，但不影响知识图谱可视化")
                    self.cases_data = None
            else:
                print(f"⚠️  案例文件不存在: {self.cases_file}")
            
            # 3. 加载法条数据（可能包含自定义类对象）
            if self.articles_file.exists():
                try:
                    # 尝试导入必要的类
                    try:
                        from src.domains.entities import SimpleArticle as DomainArticle
                        globals()['SimpleArticle'] = DomainArticle
                    except ImportError:
                        pass
                    
                    with open(self.articles_file, 'rb') as f:
                        self.articles_data = pickle.load(f)
                    print(f"✅ 法条数据: {self.articles_file}")
                    print(f"   - 法条数量: {len(self.articles_data) if isinstance(self.articles_data, list) else '未知'}")
                except Exception as e:
                    print(f"⚠️  法条数据加载失败: {e}")
                    print(f"   提示: 法条数据包含自定义类对象，但不影响知识图谱可视化")
                    self.articles_data = None
            else:
                print(f"⚠️  法条文件不存在: {self.articles_file}")
            
            # 只要知识图谱数据加载成功就可以继续
            return self.kg_data is not None
            
        except Exception as e:
            logger.error(f"加载数据失败: {e}", exc_info=True)
            return False
    
    def generate_network_from_kg(self, max_nodes: int = 50) -> Dict[str, Any]:
        """从知识图谱生成网络数据"""
        if not self.kg_data:
            return {}
        
        nodes = []
        edges = []
        
        # 获取罪名-法条映射
        crime_article_map = self.kg_data.get('crime_article_mapping', {})
        article_crime_map = self.kg_data.get('article_crime_mapping', {})
        
        # 计算每个罪名的总案例数
        crime_totals = {}
        for crime, articles in crime_article_map.items():
            crime_totals[crime] = sum(articles.values())
        
        # 计算每个法条的总案例数
        article_totals = {}
        for article, crimes in article_crime_map.items():
            article_totals[article] = sum(crimes.values())
        
        # 按案例数排序，取前N个
        top_crimes = sorted(crime_totals.items(), key=lambda x: x[1], reverse=True)[:max_nodes//2]
        top_articles = sorted(article_totals.items(), key=lambda x: x[1], reverse=True)[:max_nodes//2]
        
        # 添加罪名节点
        for crime, total in top_crimes:
            nodes.append({
                'id': f"crime_{crime}",
                'label': f"{crime}罪",
                'type': 'crime',
                'size': min(50, max(10, total / 10)),
                'color': '#FF6B6B',
                'case_count': total
            })
        
        # 添加法条节点
        for article, total in top_articles:
            nodes.append({
                'id': f"article_{article}",
                'label': f"第{article}条",
                'type': 'article',
                'size': min(50, max(10, total / 10)),
                'color': '#4ECDC4',
                'case_count': total
            })
        
        # 添加边（罪名-法条关系）
        for crime, _ in top_crimes[:20]:  # 限制边数量
            if crime in crime_article_map:
                articles = crime_article_map[crime]
                for article, count in sorted(articles.items(), key=lambda x: x[1], reverse=True)[:5]:
                    # 检查法条节点是否存在
                    if any(n['id'] == f"article_{article}" for n in nodes):
                        edges.append({
                            'source': f"crime_{crime}",
                            'target': f"article_{article}",
                            'weight': count,
                            'width': min(8, max(1, count / 50)),
                            'label': f"{count}案例"
                        })
        
        return {
            'nodes': nodes,
            'edges': edges,
            'total_nodes': len(nodes),
            'total_edges': len(edges),
            'data_source': str(self.kg_file)
        }
    
    def generate_crime_centered_network(self, crime: str, max_nodes: int = 30) -> Dict[str, Any]:
        """生成以罪名为中心的网络"""
        if not self.kg_data:
            return {}
        
        crime_article_map = self.kg_data.get('crime_article_mapping', {})
        
        if crime not in crime_article_map:
            print(f"❌ 罪名 '{crime}' 不存在于知识图谱中")
            return {}
        
        nodes = [{
            'id': crime,
            'label': f"{crime}罪",
            'type': 'crime',
            'size': 40,
            'color': '#FF6B6B'
        }]
        
        edges = []
        
        # 获取相关法条
        articles = crime_article_map[crime]
        sorted_articles = sorted(articles.items(), key=lambda x: x[1], reverse=True)[:max_nodes]
        
        for article, count in sorted_articles:
            nodes.append({
                'id': f"article_{article}",
                'label': f"第{article}条",
                'type': 'article',
                'size': min(35, max(10, count / 5)),
                'color': '#4ECDC4',
                'case_count': count
            })
            
            edges.append({
                'source': crime,
                'target': f"article_{article}",
                'weight': count,
                'width': min(8, max(1, count / 20)),
                'label': f"{count}案例"
            })
        
        return {
            'nodes': nodes,
            'edges': edges,
            'center_entity': crime,
            'total_nodes': len(nodes),
            'total_edges': len(edges),
            'data_source': str(self.kg_file)
        }
    
    def generate_article_centered_network(self, article: str, max_nodes: int = 30) -> Dict[str, Any]:
        """生成以法条为中心的网络"""
        if not self.kg_data:
            return {}
        
        article_crime_map = self.kg_data.get('article_crime_mapping', {})
        
        if article not in article_crime_map:
            print(f"❌ 法条 '{article}' 不存在于知识图谱中")
            return {}
        
        nodes = [{
            'id': article,
            'label': f"第{article}条",
            'type': 'article',
            'size': 40,
            'color': '#4ECDC4'
        }]
        
        edges = []
        
        # 获取相关罪名
        crimes = article_crime_map[article]
        sorted_crimes = sorted(crimes.items(), key=lambda x: x[1], reverse=True)[:max_nodes]
        
        for crime, count in sorted_crimes:
            nodes.append({
                'id': f"crime_{crime}",
                'label': f"{crime}罪",
                'type': 'crime',
                'size': min(35, max(10, count / 5)),
                'color': '#FF6B6B',
                'case_count': count
            })
            
            edges.append({
                'source': article,
                'target': f"crime_{crime}",
                'weight': count,
                'width': min(8, max(1, count / 20)),
                'label': f"{count}案例"
            })
        
        return {
            'nodes': nodes,
            'edges': edges,
            'center_entity': article,
            'total_nodes': len(nodes),
            'total_edges': len(edges),
            'data_source': str(self.kg_file)
        }
    
    def generate_html_visualization(self, network_data: Dict[str, Any], output_file: str = "real_data_visualization.html"):
        """生成HTML可视化页面"""
        if not network_data:
            print("❌ 没有网络数据可供可视化")
            return None
        
        nodes_js = json.dumps(network_data.get('nodes', []), ensure_ascii=False)
        edges_js = json.dumps(network_data.get('edges', []), ensure_ascii=False)
        
        html_content = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>法律知识图谱 - 真实数据可视化</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        
        .header p {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        
        .data-source {{
            background: #f8f9fa;
            padding: 15px;
            border-bottom: 2px solid #dee2e6;
            text-align: center;
            color: #495057;
        }}
        
        .data-source strong {{
            color: #007bff;
        }}
        
        .stats {{
            display: flex;
            justify-content: space-around;
            padding: 20px;
            background: #ecf0f1;
            flex-wrap: wrap;
            gap: 20px;
        }}
        
        .stat-item {{
            text-align: center;
            min-width: 120px;
        }}
        
        .stat-number {{
            font-size: 32px;
            font-weight: bold;
            color: #3498db;
        }}
        
        .stat-label {{
            color: #7f8c8d;
            margin-top: 5px;
            font-size: 14px;
        }}
        
        #graph-container {{
            width: 100%;
            height: 700px;
            background: #fafafa;
            position: relative;
        }}
        
        .node {{
            cursor: pointer;
        }}
        
        .node circle {{
            stroke: #fff;
            stroke-width: 3px;
            transition: all 0.3s;
        }}
        
        .node:hover circle {{
            stroke-width: 5px;
            filter: brightness(1.1);
        }}
        
        .node text {{
            font-size: 11px;
            font-weight: bold;
            text-anchor: middle;
            pointer-events: none;
            text-shadow: 1px 1px 2px white;
        }}
        
        .link {{
            stroke: #999;
            stroke-opacity: 0.6;
            transition: all 0.3s;
        }}
        
        .link:hover {{
            stroke: #333;
            stroke-opacity: 1;
        }}
        
        .tooltip {{
            position: absolute;
            padding: 15px;
            background: rgba(0, 0, 0, 0.9);
            color: white;
            border-radius: 8px;
            pointer-events: none;
            font-size: 13px;
            z-index: 1000;
            max-width: 250px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        }}
        
        .legend {{
            padding: 20px;
            text-align: center;
            background: #f8f9fa;
            border-top: 1px solid #dee2e6;
        }}
        
        .legend-item {{
            display: inline-block;
            margin: 0 25px;
            font-size: 15px;
        }}
        
        .legend-color {{
            display: inline-block;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            margin-right: 10px;
            vertical-align: middle;
            border: 2px solid #fff;
            box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        }}
        
        .controls {{
            padding: 20px;
            background: #f8f9fa;
            border-top: 1px solid #dee2e6;
            display: flex;
            justify-content: center;
            gap: 30px;
            flex-wrap: wrap;
        }}
        
        .control-group {{
            text-align: center;
        }}
        
        .control-group label {{
            display: block;
            margin-bottom: 8px;
            font-weight: bold;
            color: #495057;
        }}
        
        .control-group button {{
            padding: 10px 20px;
            background: #007bff;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 14px;
            transition: background 0.3s;
        }}
        
        .control-group button:hover {{
            background: #0056b3;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏛️ 法律知识图谱可视化</h1>
            <p>基于真实数据的罪名-法条关系网络</p>
        </div>
        
        <div class="data-source">
            📁 数据来源: <strong>{network_data.get('data_source', 'Unknown')}</strong>
        </div>
        
        <div class="stats">
            <div class="stat-item">
                <div class="stat-number">{network_data.get('total_nodes', 0)}</div>
                <div class="stat-label">节点数量</div>
            </div>
            <div class="stat-item">
                <div class="stat-number">{network_data.get('total_edges', 0)}</div>
                <div class="stat-label">关系数量</div>
            </div>
            <div class="stat-item">
                <div class="stat-number">{len([n for n in network_data.get('nodes', []) if n.get('type') == 'crime'])}</div>
                <div class="stat-label">罪名节点</div>
            </div>
            <div class="stat-item">
                <div class="stat-number">{len([n for n in network_data.get('nodes', []) if n.get('type') == 'article'])}</div>
                <div class="stat-label">法条节点</div>
            </div>
        </div>
        
        <div id="graph-container"></div>
        
        <div class="legend">
            <div class="legend-item">
                <span class="legend-color" style="background-color: #FF6B6B;"></span>
                <strong>罪名节点</strong> - 刑事罪名
            </div>
            <div class="legend-item">
                <span class="legend-color" style="background-color: #4ECDC4;"></span>
                <strong>法条节点</strong> - 刑法条文
            </div>
        </div>
        
        <div class="controls">
            <div class="control-group">
                <label>图谱控制</label>
                <button onclick="resetSimulation()">🔄 重置布局</button>
            </div>
            <div class="control-group">
                <label>缩放控制</label>
                <button onclick="zoomIn()">🔍 放大</button>
                <button onclick="zoomOut()">🔍 缩小</button>
            </div>
        </div>
    </div>

    <script>
        // 数据
        const nodes = {nodes_js};
        const edges = {edges_js};
        
        console.log('加载节点数:', nodes.length);
        console.log('加载边数:', edges.length);
        
        // 设置SVG
        const container = document.getElementById('graph-container');
        const width = container.offsetWidth;
        const height = 700;
        
        const svg = d3.select('#graph-container')
            .append('svg')
            .attr('width', width)
            .attr('height', height);
        
        // 添加缩放功能
        const g = svg.append('g');
        
        const zoom = d3.zoom()
            .scaleExtent([0.1, 4])
            .on('zoom', (event) => {{
                g.attr('transform', event.transform);
            }});
        
        svg.call(zoom);
        
        // 创建工具提示
        const tooltip = d3.select('body').append('div')
            .attr('class', 'tooltip')
            .style('opacity', 0);
        
        // 力导向图
        const simulation = d3.forceSimulation(nodes)
            .force('link', d3.forceLink(edges).id(d => d.id).distance(150))
            .force('charge', d3.forceManyBody().strength(-400))
            .force('center', d3.forceCenter(width / 2, height / 2))
            .force('collision', d3.forceCollide().radius(d => Math.sqrt(d.size) * 2 + 10));
        
        // 绘制边
        const link = g.append('g')
            .selectAll('line')
            .data(edges)
            .enter().append('line')
            .attr('class', 'link')
            .attr('stroke-width', d => d.width || 2);
        
        // 绘制节点
        const node = g.append('g')
            .selectAll('g')
            .data(nodes)
            .enter().append('g')
            .attr('class', 'node')
            .call(d3.drag()
                .on('start', dragstarted)
                .on('drag', dragged)
                .on('end', dragended));
        
        // 添加圆形
        node.append('circle')
            .attr('r', d => Math.sqrt(d.size) * 2.5)
            .attr('fill', d => d.color)
            .on('mouseover', function(event, d) {{
                tooltip.transition()
                    .duration(200)
                    .style('opacity', .95);
                
                let tooltipHtml = `<strong>${{d.label}}</strong><br/>`;
                tooltipHtml += `类型: ${{d.type === 'crime' ? '罪名' : '法条'}}<br/>`;
                if (d.case_count) {{
                    tooltipHtml += `案例数: ${{d.case_count}}`;
                }}
                
                tooltip.html(tooltipHtml)
                    .style('left', (event.pageX + 15) + 'px')
                    .style('top', (event.pageY - 28) + 'px');
                
                d3.select(this).transition()
                    .duration(200)
                    .attr('r', d => Math.sqrt(d.size) * 3);
            }})
            .on('mouseout', function(d) {{
                tooltip.transition()
                    .duration(500)
                    .style('opacity', 0);
                
                d3.select(this).transition()
                    .duration(200)
                    .attr('r', d => Math.sqrt(d.size) * 2.5);
            }});
        
        // 添加标签
        node.append('text')
            .attr('dy', 0)
            .text(d => d.label)
            .style('font-size', d => Math.max(9, Math.sqrt(d.size) * 1.5) + 'px');
        
        // 更新位置
        simulation.on('tick', () => {{
            link
                .attr('x1', d => d.source.x)
                .attr('y1', d => d.source.y)
                .attr('x2', d => d.target.x)
                .attr('y2', d => d.target.y);
            
            node.attr('transform', d => `translate(${{d.x}},${{d.y}})`);
        }});
        
        // 拖拽函数
        function dragstarted(event, d) {{
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
        }}
        
        function dragged(event, d) {{
            d.fx = event.x;
            d.fy = event.y;
        }}
        
        function dragended(event, d) {{
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
        }}
        
        // 控制函数
        function resetSimulation() {{
            simulation.alpha(1).restart();
        }}
        
        function zoomIn() {{
            svg.transition().call(zoom.scaleBy, 1.3);
        }}
        
        function zoomOut() {{
            svg.transition().call(zoom.scaleBy, 0.7);
        }}
    </script>
</body>
</html>'''
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"✅ HTML可视化页面已生成: {output_file}")
        return output_file
    
    def show_available_entities(self):
        """显示可用的实体"""
        if not self.kg_data:
            print("❌ 知识图谱数据未加载")
            return
        
        crime_article_map = self.kg_data.get('crime_article_mapping', {})
        article_crime_map = self.kg_data.get('article_crime_mapping', {})
        
        # 计算统计
        crime_totals = {crime: sum(articles.values()) for crime, articles in crime_article_map.items()}
        article_totals = {article: sum(crimes.values()) for article, crimes in article_crime_map.items()}
        
        # 显示Top罪名
        print("\n📊 Top 10 高频罪名:")
        for i, (crime, total) in enumerate(sorted(crime_totals.items(), key=lambda x: x[1], reverse=True)[:10], 1):
            print(f"  {i:2d}. {crime}罪 - {total}个案例, {len(crime_article_map[crime])}个法条")
        
        # 显示Top法条
        print("\n📊 Top 10 高频法条:")
        for i, (article, total) in enumerate(sorted(article_totals.items(), key=lambda x: x[1], reverse=True)[:10], 1):
            print(f"  {i:2d}. 第{article}条 - {total}个案例, {len(article_crime_map[article])}个罪名")
    
    def run_interactive_demo(self):
        """运行交互式演示"""
        print("🎨 法律知识图谱真实数据可视化")
        print("=" * 60)
        
        # 加载数据
        if not self.load_all_data():
            print("❌ 数据加载失败")
            return
        
        print("\n" + "=" * 60)
        print("🎯 可视化选项:")
        print("1. 全局网络图 (显示高频罪名和法条)")
        print("2. 完整网络图 (显示所有罪名和法条) ⭐推荐")
        print("3. 以特定罪名为中心")
        print("4. 以特定法条为中心")
        print("5. 查看可用实体列表")
        print("6. 退出")
        print("=" * 60)
        
        choice = input("\n请选择 (1-6): ").strip()
        
        if choice == "1":
            print("\n🌐 生成全局网络图 (Top 50)...")
            network_data = self.generate_network_from_kg(max_nodes=50)
            if network_data:
                html_file = self.generate_html_visualization(network_data, "global_top50_real_data.html")
                if html_file:
                    webbrowser.open(html_file)
        
        elif choice == "2":
            print("\n🌐 生成完整网络图 (所有数据)...")
            print("⚠️  注意: 这将显示所有202种罪名和183个法条，可能需要较长时间加载")
            confirm = input("是否继续? (y/n): ").strip().lower()
            if confirm == 'y':
                # 使用一个很大的数字来包含所有节点
                network_data = self.generate_network_from_kg(max_nodes=500)
                if network_data:
                    html_file = self.generate_html_visualization(network_data, "complete_network_real_data.html")
                    if html_file:
                        print(f"✅ 完整网络图已生成，包含 {network_data['total_nodes']} 个节点和 {network_data['total_edges']} 条边")
                        webbrowser.open(html_file)
            else:
                print("❌ 已取消")
        
        elif choice == "3":
            self.show_available_entities()
            crime = input("\n请输入罪名 (不含'罪'字): ").strip()
            if crime:
                print(f"\n🔍 生成以'{crime}'为中心的网络图...")
                network_data = self.generate_crime_centered_network(crime, max_nodes=30)
                if network_data:
                    html_file = self.generate_html_visualization(network_data, f"crime_{crime}_real_data.html")
                    if html_file:
                        webbrowser.open(html_file)
        
        elif choice == "4":
            self.show_available_entities()
            article = input("\n请输入法条编号: ").strip()
            if article:
                print(f"\n🔍 生成以'第{article}条'为中心的网络图...")
                network_data = self.generate_article_centered_network(article, max_nodes=30)
                if network_data:
                    html_file = self.generate_html_visualization(network_data, f"article_{article}_real_data.html")
                    if html_file:
                        webbrowser.open(html_file)
        
        elif choice == "5":
            self.show_available_entities()
        
        elif choice == "6":
            print("退出程序")
            return
        
        else:
            print("❌ 无效选择")

def main():
    """主函数"""
    visualizer = RealDataVisualizer()
    visualizer.run_interactive_demo()

if __name__ == "__main__":
    main()


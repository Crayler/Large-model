#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
法律知识图谱可视化系统
支持多种可视化方式和交互功能
"""

import sys
import os
import json
import pickle
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import time

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.append(str(project_root))

# 导入项目模块
from src.infrastructure.knowledge.graph_storage import GraphStorage
from src.infrastructure.knowledge.legal_knowledge_graph import LegalKnowledgeGraph

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KnowledgeGraphVisualizer:
    """知识图谱可视化器"""
    
    def __init__(self):
        """初始化可视化器"""
        self.graph_storage = None
        self.knowledge_graph = None
        self.graph_data = None
        
        # 可视化配置
        self.visualization_config = {
            'node_size_range': (10, 50),
            'edge_width_range': (1, 10),
            'color_scheme': {
                'crime': '#FF6B6B',      # 罪名节点颜色
                'article': '#4ECDC4',     # 法条节点颜色
                'edge': '#95A5A6'        # 边颜色
            },
            'layout_algorithm': 'spring',  # 布局算法
            'max_nodes': 100,             # 最大节点数
            'min_confidence': 0.1          # 最小置信度阈值
        }
        
        logger.info("知识图谱可视化器初始化完成")
    
    def load_graph_data(self) -> bool:
        """加载知识图谱数据"""
        try:
            logger.info("加载知识图谱数据...")
            
            # 创建存储管理器
            self.graph_storage = GraphStorage()
            
            # 加载图谱数据
            self.graph_data = self.graph_storage.load_graph_data()
            
            if not self.graph_data:
                logger.error("无法加载知识图谱数据")
                return False
            
            # 创建知识图谱实例
            self.knowledge_graph = LegalKnowledgeGraph(self.graph_data)
            
            logger.info(f"成功加载知识图谱: {self.knowledge_graph.total_crimes}种罪名, {self.knowledge_graph.total_articles}个法条")
            return True
            
        except Exception as e:
            logger.error(f"加载图谱数据失败: {e}")
            return False
    
    def generate_network_data(self, center_entity: str = None, max_nodes: int = 50) -> Dict[str, Any]:
        """生成网络图数据"""
        logger.info(f"生成网络图数据 (中心实体: {center_entity}, 最大节点: {max_nodes})")
        
        try:
            if center_entity:
                # 以特定实体为中心生成网络
                return self._generate_centered_network(center_entity, max_nodes)
            else:
                # 生成全局网络
                return self._generate_global_network(max_nodes)
                
        except Exception as e:
            logger.error(f"生成网络数据失败: {e}")
            return {}
    
    def _generate_centered_network(self, center_entity: str, max_nodes: int) -> Dict[str, Any]:
        """生成以特定实体为中心的网络"""
        # 检测实体类型
        entity_type = self.knowledge_graph._detect_entity_type(center_entity)
        
        if entity_type == 'crime':
            # 罪名为中心的网络
            related_articles = self.knowledge_graph.get_related_articles(center_entity, top_k=20)
            
            nodes = [{
                'id': center_entity,
                'label': f"{center_entity}罪",
                'type': 'crime',
                'size': 30,
                'color': self.visualization_config['color_scheme']['crime']
            }]
            
            edges = []
            
            for article in related_articles:
                article_id = f"article_{article['article_number']}"
                nodes.append({
                    'id': article_id,
                    'label': article['article_display'],
                    'type': 'article',
                    'size': max(10, min(30, article['case_count'] / 10)),
                    'color': self.visualization_config['color_scheme']['article']
                })
                
                edges.append({
                    'source': center_entity,
                    'target': article_id,
                    'weight': article.get('confidence', 0),
                    'width': max(1, min(8, article['case_count'] / 50)),
                    'label': f"{article['case_count']}案例"
                })
        
        elif entity_type == 'article':
            # 法条为中心的网络
            related_crimes = self.knowledge_graph.get_related_crimes(center_entity, top_k=20)
            
            nodes = [{
                'id': center_entity,
                'label': f"第{center_entity}条",
                'type': 'article',
                'size': 30,
                'color': self.visualization_config['color_scheme']['article']
            }]
            
            edges = []
            
            for crime in related_crimes:
                crime_id = f"crime_{crime['crime_name']}"
                nodes.append({
                    'id': crime_id,
                    'label': crime['crime_display'],
                    'type': 'crime',
                    'size': max(10, min(30, crime['case_count'] / 10)),
                    'color': self.visualization_config['color_scheme']['crime']
                })
                
                edges.append({
                    'source': center_entity,
                    'target': crime_id,
                    'weight': crime.get('confidence', 0),
                    'width': max(1, min(8, crime['case_count'] / 50)),
                    'label': f"{crime['case_count']}案例"
                })
        
        else:
            logger.warning(f"未知实体类型: {center_entity}")
            return {}
        
        return {
            'nodes': nodes,
            'edges': edges,
            'center_entity': center_entity,
            'entity_type': entity_type,
            'total_nodes': len(nodes),
            'total_edges': len(edges)
        }
    
    def _generate_global_network(self, max_nodes: int) -> Dict[str, Any]:
        """生成全局网络图"""
        # 获取最频繁的罪名和法条
        stats = self.knowledge_graph.get_graph_statistics()
        
        nodes = []
        edges = []
        node_count = 0
        
        # 添加高频罪名节点
        top_crimes = stats.get('top_crimes', [])[:max_nodes//2]
        for crime_info in top_crimes:
            if node_count >= max_nodes:
                break
                
            nodes.append({
                'id': f"crime_{crime_info['crime']}",
                'label': crime_info['display'],
                'type': 'crime',
                'size': max(10, min(30, crime_info['connected_articles'])),
                'color': self.visualization_config['color_scheme']['crime']
            })
            node_count += 1
        
        # 添加高频法条节点
        top_articles = stats.get('top_articles', [])[:max_nodes//2]
        for article_info in top_articles:
            if node_count >= max_nodes:
                break
                
            nodes.append({
                'id': f"article_{article_info['article']}",
                'label': article_info['display'],
                'type': 'article',
                'size': max(10, min(30, article_info['connected_crimes'])),
                'color': self.visualization_config['color_scheme']['article']
            })
            node_count += 1
        
        # 生成边（只连接高频实体）
        for crime_info in top_crimes[:10]:  # 限制边的数量
            crime = crime_info['crime']
            related_articles = self.knowledge_graph.get_related_articles(crime, top_k=5)
            
            for article in related_articles:
                article_id = f"article_{article['article_number']}"
                if any(node['id'] == article_id for node in nodes):
                    edges.append({
                        'source': f"crime_{crime}",
                        'target': article_id,
                        'weight': article.get('confidence', 0),
                        'width': max(1, min(8, article['case_count'] / 50)),
                        'label': f"{article['case_count']}案例"
                    })
        
        return {
            'nodes': nodes,
            'edges': edges,
            'center_entity': None,
            'entity_type': 'global',
            'total_nodes': len(nodes),
            'total_edges': len(edges)
        }
    
    def generate_force_directed_layout(self, network_data: Dict[str, Any]) -> Dict[str, Any]:
        """生成力导向布局数据"""
        logger.info("生成力导向布局...")
        
        nodes = network_data.get('nodes', [])
        edges = network_data.get('edges', [])
        
        # 简化的力导向布局算法
        positions = {}
        
        # 初始化位置
        import math
        import random
        
        for i, node in enumerate(nodes):
            angle = 2 * math.pi * i / len(nodes)
            radius = 100 + random.uniform(-50, 50)
            positions[node['id']] = {
                'x': radius * math.cos(angle),
                'y': radius * math.sin(angle)
            }
        
        # 力导向迭代
        for iteration in range(50):
            forces = {node['id']: {'x': 0, 'y': 0} for node in nodes}
            
            # 节点间斥力
            for i, node1 in enumerate(nodes):
                for j, node2 in enumerate(nodes):
                    if i != j:
                        dx = positions[node1['id']]['x'] - positions[node2['id']]['x']
                        dy = positions[node1['id']]['y'] - positions[node2['id']]['y']
                        distance = math.sqrt(dx*dx + dy*dy)
                        
                        if distance > 0:
                            force = 1000 / (distance * distance)  # 斥力
                            forces[node1['id']]['x'] += force * dx / distance
                            forces[node1['id']]['y'] += force * dy / distance
            
            # 边间引力
            for edge in edges:
                source_pos = positions[edge['source']]
                target_pos = positions[edge['target']]
                
                dx = target_pos['x'] - source_pos['x']
                dy = target_pos['y'] - source_pos['y']
                distance = math.sqrt(dx*dx + dy*dy)
                
                if distance > 0:
                    force = distance * 0.1  # 引力
                    forces[edge['source']]['x'] += force * dx / distance
                    forces[edge['source']]['y'] += force * dy / distance
                    forces[edge['target']]['x'] -= force * dx / distance
                    forces[edge['target']]['y'] -= force * dy / distance
            
            # 更新位置
            for node in nodes:
                node_id = node['id']
                positions[node_id]['x'] += forces[node_id]['x'] * 0.1
                positions[node_id]['y'] += forces[node_id]['y'] * 0.1
        
        # 添加位置信息到节点
        for node in nodes:
            pos = positions[node['id']]
            node['x'] = pos['x']
            node['y'] = pos['y']
        
        return network_data
    
    def export_network_data(self, network_data: Dict[str, Any], format: str = 'json') -> str:
        """导出网络数据"""
        timestamp = int(time.time())
        
        if format.lower() == 'json':
            filename = f"knowledge_graph_network_{timestamp}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(network_data, f, indent=2, ensure_ascii=False)
        
        elif format.lower() == 'gexf':
            filename = f"knowledge_graph_network_{timestamp}.gexf"
            self._export_gexf(network_data, filename)
        
        elif format.lower() == 'graphml':
            filename = f"knowledge_graph_network_{timestamp}.graphml"
            self._export_graphml(network_data, filename)
        
        else:
            logger.error(f"不支持的导出格式: {format}")
            return ""
        
        logger.info(f"网络数据导出成功: {filename}")
        return filename
    
    def _export_gexf(self, network_data: Dict[str, Any], filename: str):
        """导出GEXF格式"""
        gexf_content = '''<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.2draft" version="1.2">
    <graph mode="static" defaultedgetype="undirected">
        <nodes>'''
        
        for node in network_data.get('nodes', []):
            gexf_content += f'''
            <node id="{node['id']}" label="{node['label']}">
                <attvalues>
                    <attvalue for="type" value="{node['type']}"/>
                    <attvalue for="size" value="{node.get('size', 10)}"/>
                </attvalues>
            </node>'''
        
        gexf_content += '''
        </nodes>
        <edges>'''
        
        for i, edge in enumerate(network_data.get('edges', [])):
            gexf_content += f'''
            <edge id="{i}" source="{edge['source']}" target="{edge['target']}" weight="{edge.get('weight', 1)}"/>'''
        
        gexf_content += '''
        </edges>
    </graph>
</gexf>'''
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(gexf_content)
    
    def _export_graphml(self, network_data: Dict[str, Any], filename: str):
        """导出GraphML格式"""
        graphml_content = '''<?xml version="1.0" encoding="UTF-8"?>
<graphml xmlns="http://graphml.graphdrawing.org/xmlns">
    <key id="type" for="node" attr.name="type" attr.type="string"/>
    <key id="size" for="node" attr.name="size" attr.type="int"/>
    <key id="weight" for="edge" attr.name="weight" attr.type="double"/>
    <graph id="knowledge_graph" edgedefault="undirected">
'''
        
        # 添加节点
        for node in network_data.get('nodes', []):
            graphml_content += f'''        <node id="{node['id']}">
            <data key="type">{node['type']}</data>
            <data key="size">{node.get('size', 10)}</data>
        </node>
'''
        
        # 添加边
        for i, edge in enumerate(network_data.get('edges', [])):
            graphml_content += f'''        <edge id="e{i}" source="{edge['source']}" target="{edge['target']}">
            <data key="weight">{edge.get('weight', 1)}</data>
        </edge>
'''
        
        graphml_content += '''    </graph>
</graphml>'''
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(graphml_content)
    
    def generate_html_visualization(self, network_data: Dict[str, Any], output_file: str = "knowledge_graph.html") -> str:
        """生成HTML可视化页面"""
        logger.info("生成HTML可视化页面...")
        
        # 生成JavaScript数据
        nodes_js = json.dumps(network_data.get('nodes', []), ensure_ascii=False)
        edges_js = json.dumps(network_data.get('edges', []), ensure_ascii=False)
        
        html_content = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>法律知识图谱可视化</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        body {{
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 20px;
        }}
        .header {{
            text-align: center;
            margin-bottom: 30px;
        }}
        .header h1 {{
            color: #2c3e50;
            margin-bottom: 10px;
        }}
        .stats {{
            display: flex;
            justify-content: space-around;
            margin-bottom: 30px;
            padding: 20px;
            background: #ecf0f1;
            border-radius: 8px;
        }}
        .stat-item {{
            text-align: center;
        }}
        .stat-number {{
            font-size: 24px;
            font-weight: bold;
            color: #3498db;
        }}
        .stat-label {{
            color: #7f8c8d;
            margin-top: 5px;
        }}
        #graph-container {{
            width: 100%;
            height: 600px;
            border: 1px solid #ddd;
            border-radius: 8px;
            background: #fafafa;
        }}
        .node {{
            cursor: pointer;
        }}
        .node circle {{
            stroke: #fff;
            stroke-width: 2px;
        }}
        .node text {{
            font-size: 12px;
            font-weight: bold;
            text-anchor: middle;
            dominant-baseline: central;
        }}
        .link {{
            stroke: #999;
            stroke-opacity: 0.6;
        }}
        .tooltip {{
            position: absolute;
            padding: 10px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            border-radius: 5px;
            pointer-events: none;
            font-size: 12px;
            z-index: 1000;
        }}
        .legend {{
            margin-top: 20px;
            text-align: center;
        }}
        .legend-item {{
            display: inline-block;
            margin: 0 20px;
        }}
        .legend-color {{
            display: inline-block;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            margin-right: 8px;
            vertical-align: middle;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>法律知识图谱可视化</h1>
            <p>罪名-法条关系网络图</p>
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
                罪名节点
            </div>
            <div class="legend-item">
                <span class="legend-color" style="background-color: #4ECDC4;"></span>
                法条节点
            </div>
        </div>
    </div>

    <script>
        // 数据
        const nodes = {nodes_js};
        const edges = {edges_js};
        
        // 设置SVG
        const width = document.getElementById('graph-container').offsetWidth;
        const height = 600;
        
        const svg = d3.select('#graph-container')
            .append('svg')
            .attr('width', width)
            .attr('height', height);
        
        // 创建工具提示
        const tooltip = d3.select('body').append('div')
            .attr('class', 'tooltip')
            .style('opacity', 0);
        
        // 力导向图
        const simulation = d3.forceSimulation(nodes)
            .force('link', d3.forceLink(edges).id(d => d.id).distance(100))
            .force('charge', d3.forceManyBody().strength(-300))
            .force('center', d3.forceCenter(width / 2, height / 2));
        
        // 绘制边
        const link = svg.append('g')
            .selectAll('line')
            .data(edges)
            .enter().append('line')
            .attr('class', 'link')
            .attr('stroke-width', d => Math.sqrt(d.weight) * 2);
        
        // 绘制节点
        const node = svg.append('g')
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
            .attr('r', d => Math.sqrt(d.size) * 2)
            .attr('fill', d => d.color)
            .on('mouseover', function(event, d) {{
                tooltip.transition()
                    .duration(200)
                    .style('opacity', .9);
                tooltip.html(`
                    <strong>${{d.label}}</strong><br/>
                    类型: ${{d.type === 'crime' ? '罪名' : '法条'}}<br/>
                    大小: ${{d.size}}
                `)
                    .style('left', (event.pageX + 10) + 'px')
                    .style('top', (event.pageY - 28) + 'px');
            }})
            .on('mouseout', function(d) {{
                tooltip.transition()
                    .duration(500)
                    .style('opacity', 0);
            }});
        
        // 添加标签
        node.append('text')
            .attr('dx', 0)
            .attr('dy', 0)
            .text(d => d.label)
            .style('font-size', '10px')
            .style('text-anchor', 'middle');
        
        // 更新位置
        simulation.on('tick', () => {{
            link
                .attr('x1', d => d.source.x)
                .attr('y1', d => d.source.y)
                .attr('x2', d => d.target.x)
                .attr('y2', d => d.target.y);
            
            node
                .attr('transform', d => `translate(${{d.x}},${{d.y}})`);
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
    </script>
</body>
</html>'''
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"HTML可视化页面生成成功: {output_file}")
        return output_file
    
    def run_visualization_demo(self):
        """运行可视化演示"""
        print("🎨 法律知识图谱可视化演示")
        print("=" * 60)
        
        # 加载图谱数据
        if not self.load_graph_data():
            print("❌ 无法加载知识图谱数据")
            return
        
        print("✅ 知识图谱数据加载成功")
        
        # 显示图谱统计
        stats = self.knowledge_graph.get_graph_statistics()
        print(f"\n📊 图谱统计信息:")
        print(f"  🏷️ 罪名种类: {stats['total_crimes']}")
        print(f"  📋 法条数量: {stats['total_articles']}")
        print(f"  🔗 关系总数: {stats['total_relations']}")
        
        # 生成可视化选项
        print("\n🎯 可视化选项:")
        print("1. 全局网络图")
        print("2. 以特定罪名为中心")
        print("3. 以特定法条为中心")
        print("4. 退出")
        
        choice = input("\n请选择可视化类型 (1-4): ").strip()
        
        if choice == "1":
            self._demo_global_network()
        elif choice == "2":
            self._demo_crime_centered_network()
        elif choice == "3":
            self._demo_article_centered_network()
        elif choice == "4":
            print("退出演示")
            return
        else:
            print("无效选择")
    
    def _demo_global_network(self):
        """演示全局网络图"""
        print("\n🌐 生成全局网络图...")
        
        # 生成网络数据
        network_data = self.generate_network_data(max_nodes=50)
        
        if not network_data:
            print("❌ 网络数据生成失败")
            return
        
        print(f"✅ 网络数据生成成功: {network_data['total_nodes']}个节点, {network_data['total_edges']}条边")
        
        # 生成HTML可视化
        html_file = self.generate_html_visualization(network_data, "global_network.html")
        print(f"✅ HTML可视化页面: {html_file}")
        
        # 导出数据
        json_file = self.export_network_data(network_data, 'json')
        print(f"✅ JSON数据文件: {json_file}")
    
    def _demo_crime_centered_network(self):
        """演示以罪名为中心的网络"""
        print("\n⚖️ 以罪名为中心的网络图")
        
        # 获取可用的罪名
        stats = self.knowledge_graph.get_graph_statistics()
        top_crimes = stats.get('top_crimes', [])[:10]
        
        print("可选的罪名:")
        for i, crime_info in enumerate(top_crimes, 1):
            print(f"  {i}. {crime_info['display']} ({crime_info['connected_articles']}个法条)")
        
        try:
            choice = int(input("\n请选择罪名编号: ")) - 1
            if 0 <= choice < len(top_crimes):
                selected_crime = top_crimes[choice]['crime']
                print(f"\n🔍 生成以 '{selected_crime}' 为中心的网络图...")
                
                # 生成网络数据
                network_data = self.generate_network_data(center_entity=selected_crime, max_nodes=30)
                
                if network_data:
                    print(f"✅ 网络数据生成成功: {network_data['total_nodes']}个节点, {network_data['total_edges']}条边")
                    
                    # 生成HTML可视化
                    html_file = self.generate_html_visualization(network_data, f"crime_{selected_crime}_network.html")
                    print(f"✅ HTML可视化页面: {html_file}")
                else:
                    print("❌ 网络数据生成失败")
            else:
                print("❌ 无效选择")
        except ValueError:
            print("❌ 请输入有效数字")
    
    def _demo_article_centered_network(self):
        """演示以法条为中心的网络"""
        print("\n📋 以法条为中心的网络图")
        
        # 获取可用的法条
        stats = self.knowledge_graph.get_graph_statistics()
        top_articles = stats.get('top_articles', [])[:10]
        
        print("可选的法条:")
        for i, article_info in enumerate(top_articles, 1):
            print(f"  {i}. {article_info['display']} ({article_info['connected_crimes']}个罪名)")
        
        try:
            choice = int(input("\n请选择法条编号: ")) - 1
            if 0 <= choice < len(top_articles):
                selected_article = top_articles[choice]['article']
                print(f"\n🔍 生成以 '第{selected_article}条' 为中心的网络图...")
                
                # 生成网络数据
                network_data = self.generate_network_data(center_entity=selected_article, max_nodes=30)
                
                if network_data:
                    print(f"✅ 网络数据生成成功: {network_data['total_nodes']}个节点, {network_data['total_edges']}条边")
                    
                    # 生成HTML可视化
                    html_file = self.generate_html_visualization(network_data, f"article_{selected_article}_network.html")
                    print(f"✅ HTML可视化页面: {html_file}")
                else:
                    print("❌ 网络数据生成失败")
            else:
                print("❌ 无效选择")
        except ValueError:
            print("❌ 请输入有效数字")

def main():
    """主函数"""
    visualizer = KnowledgeGraphVisualizer()
    visualizer.run_visualization_demo()

if __name__ == "__main__":
    main()

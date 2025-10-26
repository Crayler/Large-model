#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱Web可视化服务器
提供基于Flask的Web界面进行知识图谱可视化
"""

import sys
import os
import json
import logging
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.append(str(project_root))

# 导入项目模块
from knowledge_graph_visualizer import KnowledgeGraphVisualizer

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)
CORS(app)

# 全局可视化器实例
visualizer = None

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/graph/stats')
def get_graph_stats():
    """获取图谱统计信息"""
    try:
        if not visualizer or not visualizer.knowledge_graph:
            return jsonify({'error': '知识图谱未加载'}), 500
        
        stats = visualizer.knowledge_graph.get_graph_statistics()
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        logger.error(f"获取图谱统计失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/graph/network')
def get_network_data():
    """获取网络图数据"""
    try:
        if not visualizer or not visualizer.knowledge_graph:
            return jsonify({'error': '知识图谱未加载'}), 500
        
        # 获取参数
        center_entity = request.args.get('center_entity', type=str)
        max_nodes = request.args.get('max_nodes', 50, type=int)
        layout = request.args.get('layout', 'force', type=str)
        
        # 生成网络数据
        network_data = visualizer.generate_network_data(center_entity, max_nodes)
        
        if not network_data:
            return jsonify({'error': '网络数据生成失败'}), 500
        
        # 如果请求力导向布局，生成布局数据
        if layout == 'force':
            network_data = visualizer.generate_force_directed_layout(network_data)
        
        return jsonify({
            'success': True,
            'data': network_data
        })
    except Exception as e:
        logger.error(f"获取网络数据失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/graph/query')
def query_graph():
    """查询图谱"""
    try:
        if not visualizer or not visualizer.knowledge_graph:
            return jsonify({'error': '知识图谱未加载'}), 500
        
        query_type = request.args.get('type', type=str)
        entity = request.args.get('entity', type=str)
        top_k = request.args.get('top_k', 10, type=int)
        
        if not entity:
            return jsonify({'error': '缺少查询实体'}), 400
        
        if query_type == 'crime_to_articles':
            # 查询罪名相关法条
            results = visualizer.knowledge_graph.get_related_articles(entity, top_k, include_confidence=True)
        elif query_type == 'article_to_crimes':
            # 查询法条相关罪名
            results = visualizer.knowledge_graph.get_related_crimes(entity, top_k, include_confidence=True)
        elif query_type == 'expand_query':
            # 查询扩展
            expansion = visualizer.knowledge_graph.expand_query_with_relations(entity)
            results = expansion
        else:
            return jsonify({'error': '不支持的查询类型'}), 400
        
        return jsonify({
            'success': True,
            'results': results
        })
    except Exception as e:
        logger.error(f"查询图谱失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/graph/export')
def export_graph():
    """导出图谱数据"""
    try:
        if not visualizer or not visualizer.knowledge_graph:
            return jsonify({'error': '知识图谱未加载'}), 500
        
        format_type = request.args.get('format', 'json', type=str)
        center_entity = request.args.get('center_entity', type=str)
        max_nodes = request.args.get('max_nodes', 100, type=int)
        
        # 生成网络数据
        network_data = visualizer.generate_network_data(center_entity, max_nodes)
        
        if not network_data:
            return jsonify({'error': '网络数据生成失败'}), 500
        
        # 导出数据
        filename = visualizer.export_network_data(network_data, format_type)
        
        if filename:
            return jsonify({
                'success': True,
                'filename': filename,
                'message': f'数据已导出到 {filename}'
            })
        else:
            return jsonify({'error': '导出失败'}), 500
    except Exception as e:
        logger.error(f"导出图谱失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/graph/visualize')
def generate_visualization():
    """生成可视化页面"""
    try:
        if not visualizer or not visualizer.knowledge_graph:
            return jsonify({'error': '知识图谱未加载'}), 500
        
        center_entity = request.args.get('center_entity', type=str)
        max_nodes = request.args.get('max_nodes', 50, type=int)
        
        # 生成网络数据
        network_data = visualizer.generate_network_data(center_entity, max_nodes)
        
        if not network_data:
            return jsonify({'error': '网络数据生成失败'}), 500
        
        # 生成HTML可视化
        html_file = visualizer.generate_html_visualization(network_data)
        
        return jsonify({
            'success': True,
            'html_file': html_file,
            'message': f'可视化页面已生成: {html_file}'
        })
    except Exception as e:
        logger.error(f"生成可视化失败: {e}")
        return jsonify({'error': str(e)}), 500

def initialize_visualizer():
    """初始化可视化器"""
    global visualizer
    
    try:
        logger.info("初始化知识图谱可视化器...")
        visualizer = KnowledgeGraphVisualizer()
        
        if visualizer.load_graph_data():
            logger.info("知识图谱可视化器初始化成功")
            return True
        else:
            logger.error("知识图谱数据加载失败")
            return False
    except Exception as e:
        logger.error(f"初始化可视化器失败: {e}")
        return False

def create_templates():
    """创建HTML模板"""
    templates_dir = Path("templates")
    templates_dir.mkdir(exist_ok=True)
    
    # 创建主页模板
    index_html = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>法律知识图谱可视化系统</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .header p {
            font-size: 1.2em;
            opacity: 0.9;
        }
        
        .main-content {
            background: white;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            overflow: hidden;
        }
        
        .toolbar {
            background: #f8f9fa;
            padding: 20px;
            border-bottom: 1px solid #dee2e6;
            display: flex;
            flex-wrap: wrap;
            gap: 15px;
            align-items: center;
        }
        
        .toolbar-group {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .toolbar label {
            font-weight: bold;
            color: #495057;
        }
        
        .toolbar select,
        .toolbar input {
            padding: 8px 12px;
            border: 1px solid #ced4da;
            border-radius: 5px;
            font-size: 14px;
        }
        
        .toolbar button {
            padding: 10px 20px;
            background: #007bff;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 14px;
            transition: background 0.3s;
        }
        
        .toolbar button:hover {
            background: #0056b3;
        }
        
        .toolbar button:disabled {
            background: #6c757d;
            cursor: not-allowed;
        }
        
        .stats-panel {
            background: #e9ecef;
            padding: 15px;
            display: flex;
            justify-content: space-around;
            flex-wrap: wrap;
            gap: 20px;
        }
        
        .stat-item {
            text-align: center;
            min-width: 120px;
        }
        
        .stat-number {
            font-size: 24px;
            font-weight: bold;
            color: #007bff;
        }
        
        .stat-label {
            color: #6c757d;
            font-size: 14px;
            margin-top: 5px;
        }
        
        .graph-container {
            position: relative;
            height: 600px;
            background: #fafafa;
        }
        
        .loading {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            color: #6c757d;
        }
        
        .error {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            color: #dc3545;
        }
        
        .tooltip {
            position: absolute;
            padding: 12px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            border-radius: 6px;
            pointer-events: none;
            font-size: 12px;
            z-index: 1000;
            max-width: 200px;
        }
        
        .legend {
            padding: 20px;
            text-align: center;
            background: #f8f9fa;
            border-top: 1px solid #dee2e6;
        }
        
        .legend-item {
            display: inline-block;
            margin: 0 20px;
            font-size: 14px;
        }
        
        .legend-color {
            display: inline-block;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            margin-right: 8px;
            vertical-align: middle;
        }
        
        .controls {
            padding: 20px;
            background: #f8f9fa;
            border-top: 1px solid #dee2e6;
        }
        
        .control-group {
            margin-bottom: 15px;
        }
        
        .control-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
            color: #495057;
        }
        
        .control-group input[type="range"] {
            width: 100%;
            margin: 5px 0;
        }
        
        .control-group span {
            font-size: 12px;
            color: #6c757d;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏛️ 法律知识图谱可视化系统</h1>
            <p>智能展示罪名-法条关系网络</p>
        </div>
        
        <div class="main-content">
            <div class="toolbar">
                <div class="toolbar-group">
                    <label>可视化类型:</label>
                    <select id="visualization-type">
                        <option value="global">全局网络图</option>
                        <option value="crime">以罪名为中心</option>
                        <option value="article">以法条为中心</option>
                    </select>
                </div>
                
                <div class="toolbar-group" id="entity-selector" style="display: none;">
                    <label>选择实体:</label>
                    <select id="entity-select">
                        <option value="">请选择...</option>
                    </select>
                </div>
                
                <div class="toolbar-group">
                    <label>最大节点数:</label>
                    <input type="number" id="max-nodes" value="50" min="10" max="200">
                </div>
                
                <div class="toolbar-group">
                    <button id="generate-btn">生成图谱</button>
                    <button id="export-btn" disabled>导出数据</button>
                </div>
            </div>
            
            <div class="stats-panel" id="stats-panel">
                <div class="stat-item">
                    <div class="stat-number">-</div>
                    <div class="stat-label">节点数量</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">-</div>
                    <div class="stat-label">关系数量</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">-</div>
                    <div class="stat-label">罪名节点</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">-</div>
                    <div class="stat-label">法条节点</div>
                </div>
            </div>
            
            <div class="graph-container" id="graph-container">
                <div class="loading">
                    <p>🔄 正在加载知识图谱...</p>
                </div>
            </div>
            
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
            
            <div class="controls">
                <div class="control-group">
                    <label>节点大小调整</label>
                    <input type="range" id="node-size" min="1" max="5" value="2" step="0.1">
                    <span id="node-size-value">2.0</span>
                </div>
                <div class="control-group">
                    <label>边宽度调整</label>
                    <input type="range" id="edge-width" min="0.5" max="3" value="1" step="0.1">
                    <span id="edge-width-value">1.0</span>
                </div>
            </div>
        </div>
    </div>

    <script>
        // 全局变量
        let currentData = null;
        let simulation = null;
        
        // 初始化
        document.addEventListener('DOMContentLoaded', function() {
            initializeApp();
            setupEventListeners();
            loadGraphStats();
        });
        
        function initializeApp() {
            // 设置可视化类型变化监听
            document.getElementById('visualization-type').addEventListener('change', function() {
                const type = this.value;
                const entitySelector = document.getElementById('entity-selector');
                
                if (type === 'global') {
                    entitySelector.style.display = 'none';
                } else {
                    entitySelector.style.display = 'flex';
                    loadEntityOptions(type);
                }
            });
            
            // 设置控制滑块
            setupSliders();
        }
        
        function setupEventListeners() {
            document.getElementById('generate-btn').addEventListener('click', generateGraph);
            document.getElementById('export-btn').addEventListener('click', exportGraph);
        }
        
        function setupSliders() {
            const nodeSizeSlider = document.getElementById('node-size');
            const edgeWidthSlider = document.getElementById('edge-width');
            
            nodeSizeSlider.addEventListener('input', function() {
                document.getElementById('node-size-value').textContent = this.value;
                if (currentData) {
                    updateNodeSize(parseFloat(this.value));
                }
            });
            
            edgeWidthSlider.addEventListener('input', function() {
                document.getElementById('edge-width-value').textContent = this.value;
                if (currentData) {
                    updateEdgeWidth(parseFloat(this.value));
                }
            });
        }
        
        async function loadGraphStats() {
            try {
                const response = await fetch('/api/graph/stats');
                const data = await response.json();
                
                if (data.success) {
                    updateStatsPanel(data.stats);
                } else {
                    showError('加载图谱统计失败: ' + data.error);
                }
            } catch (error) {
                showError('加载图谱统计失败: ' + error.message);
            }
        }
        
        async function loadEntityOptions(type) {
            try {
                const response = await fetch('/api/graph/stats');
                const data = await response.json();
                
                if (data.success) {
                    const select = document.getElementById('entity-select');
                    select.innerHTML = '<option value="">请选择...</option>';
                    
                    if (type === 'crime') {
                        data.stats.top_crimes.forEach(crime => {
                            const option = document.createElement('option');
                            option.value = crime.crime;
                            option.textContent = `${crime.display} (${crime.connected_articles}个法条)`;
                            select.appendChild(option);
                        });
                    } else if (type === 'article') {
                        data.stats.top_articles.forEach(article => {
                            const option = document.createElement('option');
                            option.value = article.article;
                            option.textContent = `${article.display} (${article.connected_crimes}个罪名)`;
                            select.appendChild(option);
                        });
                    }
                }
            } catch (error) {
                showError('加载实体选项失败: ' + error.message);
            }
        }
        
        async function generateGraph() {
            const container = document.getElementById('graph-container');
            container.innerHTML = '<div class="loading"><p>🔄 正在生成图谱...</p></div>';
            
            try {
                const type = document.getElementById('visualization-type').value;
                const maxNodes = document.getElementById('max-nodes').value;
                let centerEntity = null;
                
                if (type !== 'global') {
                    centerEntity = document.getElementById('entity-select').value;
                    if (!centerEntity) {
                        showError('请选择实体');
                        return;
                    }
                }
                
                const params = new URLSearchParams({
                    max_nodes: maxNodes
                });
                
                if (centerEntity) {
                    params.append('center_entity', centerEntity);
                }
                
                const response = await fetch(`/api/graph/network?${params}`);
                const data = await response.json();
                
                if (data.success) {
                    currentData = data.data;
                    renderGraph(data.data);
                    updateStatsPanel(data.data);
                    document.getElementById('export-btn').disabled = false;
                } else {
                    showError('生成图谱失败: ' + data.error);
                }
            } catch (error) {
                showError('生成图谱失败: ' + error.message);
            }
        }
        
        function renderGraph(data) {
            const container = document.getElementById('graph-container');
            container.innerHTML = '';
            
            const width = container.offsetWidth;
            const height = 600;
            
            const svg = d3.select(container)
                .append('svg')
                .attr('width', width)
                .attr('height', height);
            
            // 创建工具提示
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // 力导向图
            simulation = d3.forceSimulation(data.nodes)
                .force('link', d3.forceLink(data.edges).id(d => d.id).distance(100))
                .force('charge', d3.forceManyBody().strength(-300))
                .force('center', d3.forceCenter(width / 2, height / 2));
            
            // 绘制边
            const link = svg.append('g')
                .selectAll('line')
                .data(data.edges)
                .enter().append('line')
                .attr('class', 'link')
                .attr('stroke', '#999')
                .attr('stroke-opacity', 0.6)
                .attr('stroke-width', d => Math.sqrt(d.weight || 1) * 2);
            
            // 绘制节点
            const node = svg.append('g')
                .selectAll('g')
                .data(data.nodes)
                .enter().append('g')
                .attr('class', 'node')
                .call(d3.drag()
                    .on('start', dragstarted)
                    .on('drag', dragged)
                    .on('end', dragended));
            
            // 添加圆形
            node.append('circle')
                .attr('r', d => Math.sqrt(d.size || 10) * 2)
                .attr('fill', d => d.color)
                .attr('stroke', '#fff')
                .attr('stroke-width', 2)
                .on('mouseover', function(event, d) {
                    tooltip.transition()
                        .duration(200)
                        .style('opacity', .9);
                    tooltip.html(`
                        <strong>${d.label}</strong><br/>
                        类型: ${d.type === 'crime' ? '罪名' : '法条'}<br/>
                        大小: ${d.size || 10}
                    `)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                })
                .on('mouseout', function(d) {
                    tooltip.transition()
                        .duration(500)
                        .style('opacity', 0);
                });
            
            // 添加标签
            node.append('text')
                .attr('dx', 0)
                .attr('dy', 0)
                .text(d => d.label)
                .style('font-size', '10px')
                .style('text-anchor', 'middle')
                .style('fill', '#333');
            
            // 更新位置
            simulation.on('tick', () => {
                link
                    .attr('x1', d => d.source.x)
                    .attr('y1', d => d.source.y)
                    .attr('x2', d => d.target.x)
                    .attr('y2', d => d.target.y);
                
                node
                    .attr('transform', d => `translate(${d.x},${d.y})`);
            });
        }
        
        function updateStatsPanel(data) {
            const stats = {
                total_nodes: data.total_nodes || 0,
                total_edges: data.total_edges || 0,
                crime_nodes: data.nodes.filter(n => n.type === 'crime').length,
                article_nodes: data.nodes.filter(n => n.type === 'article').length
            };
            
            document.querySelectorAll('.stat-number').forEach((el, index) => {
                const values = [stats.total_nodes, stats.total_edges, stats.crime_nodes, stats.article_nodes];
                el.textContent = values[index] || '-';
            });
        }
        
        function updateNodeSize(scale) {
            if (!currentData) return;
            
            d3.selectAll('.node circle')
                .attr('r', d => Math.sqrt(d.size || 10) * 2 * scale);
        }
        
        function updateEdgeWidth(scale) {
            if (!currentData) return;
            
            d3.selectAll('.link')
                .attr('stroke-width', d => Math.sqrt(d.weight || 1) * 2 * scale);
        }
        
        async function exportGraph() {
            try {
                const type = document.getElementById('visualization-type').value;
                const maxNodes = document.getElementById('max-nodes').value;
                let centerEntity = null;
                
                if (type !== 'global') {
                    centerEntity = document.getElementById('entity-select').value;
                }
                
                const params = new URLSearchParams({
                    format: 'json',
                    max_nodes: maxNodes
                });
                
                if (centerEntity) {
                    params.append('center_entity', centerEntity);
                }
                
                const response = await fetch(`/api/graph/export?${params}`);
                const data = await response.json();
                
                if (data.success) {
                    alert('导出成功: ' + data.filename);
                } else {
                    alert('导出失败: ' + data.error);
                }
            } catch (error) {
                alert('导出失败: ' + error.message);
            }
        }
        
        function showError(message) {
            const container = document.getElementById('graph-container');
            container.innerHTML = `<div class="error"><p>❌ ${message}</p></div>`;
        }
        
        // 拖拽函数
        function dragstarted(event, d) {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
        }
        
        function dragged(event, d) {
            d.fx = event.x;
            d.fy = event.y;
        }
        
        function dragended(event, d) {
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
        }
    </script>
</body>
</html>'''
    
    with open(templates_dir / "index.html", 'w', encoding='utf-8') as f:
        f.write(index_html)
    
    logger.info("HTML模板创建完成")

def main():
    """主函数"""
    print("🌐 启动知识图谱Web可视化服务器")
    print("=" * 60)
    
    # 创建模板
    create_templates()
    
    # 初始化可视化器
    if not initialize_visualizer():
        print("❌ 可视化器初始化失败")
        return
    
    print("✅ 可视化器初始化成功")
    print("🚀 启动Web服务器...")
    print("📱 访问地址: http://localhost:5000")
    print("=" * 60)
    
    # 启动Flask应用
    app.run(host='0.0.0.0', port=5000, debug=True)

if __name__ == "__main__":
    main()

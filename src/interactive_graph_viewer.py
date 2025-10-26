#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交互式知识图谱查看器
支持点击节点和边显示详细信息
"""

import sys
import os
import pickle
import json
import logging
from pathlib import Path
from typing import Dict, List, Any
import webbrowser

# 定义占位符类用于PKL反序列化
class SimpleCase:
    """案例占位符类"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class SimpleArticle:
    """法条占位符类"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.append(str(project_root))

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class InteractiveGraphViewer:
    """交互式图谱查看器"""
    
    def __init__(self):
        """初始化"""
        self.data_dir = Path("data/processed")
        self.kg_file = self.data_dir / "knowledge_graph" / "knowledge_graph.pkl"
        self.cases_file = self.data_dir / "criminal" / "criminal_cases.pkl"
        self.articles_file = self.data_dir / "criminal" / "criminal_articles.pkl"
        
        self.kg_data = None
        self.cases_data = None
        self.articles_data = None
        
        # 法条解释数据库（常用法条）
        self.article_explanations = {
            '196': {
                'title': '信用卡诈骗罪',
                'content': '有下列情形之一，进行信用卡诈骗活动，数额较大的，处五年以下有期徒刑或者拘役，并处二万元以上二十万元以下罚金；数额巨大或者有其他严重情节的，处五年以上十年以下有期徒刑，并处五万元以上五十万元以下罚金；数额特别巨大或者有其他特别严重情节的，处十年以上有期徒刑或者无期徒刑，并处五万元以上五十万元以下罚金或者没收财产。',
                'key_points': [
                    '使用伪造的信用卡，或者使用以虚假的身份证明骗领的信用卡的',
                    '使用作废的信用卡的',
                    '冒用他人信用卡的',
                    '恶意透支的'
                ]
            },
            '264': {
                'title': '盗窃罪',
                'content': '盗窃公私财物，数额较大的，或者多次盗窃、入户盗窃、携带凶器盗窃、扒窃的，处三年以下有期徒刑、拘役或者管制，并处或者单处罚金。',
                'key_points': [
                    '数额较大：一般为1000元至3000元以上',
                    '多次盗窃：二年内盗窃三次以上',
                    '入户盗窃：非法进入他人生活的与外界相对隔离的住所',
                    '携带凶器盗窃：携带枪支、爆炸物、管制刀具等'
                ]
            },
            '266': {
                'title': '诈骗罪',
                'content': '诈骗公私财物，数额较大的，处三年以下有期徒刑、拘役或者管制，并处或者单处罚金；数额巨大或者有其他严重情节的，处三年以上十年以下有期徒刑，并处罚金。',
                'key_points': [
                    '数额较大：一般为3000元至10000元以上',
                    '数额巨大：一般为30000元至100000元以上',
                    '数额特别巨大：一般为500000元以上',
                    '需要虚构事实或隐瞒真相'
                ]
            },
            '234': {
                'title': '故意伤害罪',
                'content': '故意伤害他人身体的，处三年以下有期徒刑、拘役或者管制。致人重伤的，处三年以上十年以下有期徒刑；致人死亡或者以特别残忍手段致人重伤造成严重残疾的，处十年以上有期徒刑、无期徒刑或者死刑。',
                'key_points': [
                    '轻伤：三年以下有期徒刑、拘役或管制',
                    '重伤：三年以上十年以下有期徒刑',
                    '致人死亡：十年以上有期徒刑、无期徒刑或死刑',
                    '需要达到轻伤以上程度'
                ]
            },
            '263': {
                'title': '抢劫罪',
                'content': '以暴力、胁迫或者其他方法抢劫公私财物的，处三年以上十年以下有期徒刑，并处罚金。',
                'key_points': [
                    '使用暴力、胁迫或其他方法',
                    '当场取得财物',
                    '侵犯财产权和人身权双重客体',
                    '不要求数额较大即可构成'
                ]
            }
        }
        
        logger.info("交互式图谱查看器初始化完成")
    
    def load_graph_data(self) -> bool:
        """加载知识图谱数据"""
        print("📁 正在加载知识图谱数据...")
        
        try:
            # 加载知识图谱
            if self.kg_file.exists():
                with open(self.kg_file, 'rb') as f:
                    self.kg_data = pickle.load(f)
                print(f"✅ 知识图谱数据加载成功")
                print(f"   - 罪名种类: {self.kg_data.get('total_crimes', 0)}")
                print(f"   - 法条数量: {self.kg_data.get('total_articles', 0)}")
                print(f"   - 关系总数: {self.kg_data.get('total_relations', 0)}")
            else:
                print(f"❌ 知识图谱文件不存在: {self.kg_file}")
                return False
            
            # 尝试加载案例数据（用于案例参考）
            if self.cases_file.exists():
                try:
                    # 尝试导入原始类，如果失败则使用占位符类
                    try:
                        from src.domains.entities import SimpleCase as OriginalSimpleCase
                        globals()['SimpleCase'] = OriginalSimpleCase
                        print("✅ 使用原始SimpleCase类")
                    except ImportError:
                        print("⚠️  使用占位符SimpleCase类")
                    
                    with open(self.cases_file, 'rb') as f:
                        self.cases_data = pickle.load(f)
                    print(f"✅ 案例数据加载成功: {len(self.cases_data) if isinstance(self.cases_data, list) else '未知'}个案例")
                except Exception as e:
                    print(f"⚠️  案例数据加载失败: {e}")
                    print(f"   将使用知识图谱数据继续")
                    self.cases_data = None
            
            # 尝试加载法条数据（用于显示具体法条内容）
            if self.articles_file.exists():
                try:
                    # 尝试导入原始类，如果失败则使用占位符类
                    try:
                        from src.domains.entities import SimpleArticle as OriginalSimpleArticle
                        globals()['SimpleArticle'] = OriginalSimpleArticle
                        print("✅ 使用原始SimpleArticle类")
                    except ImportError:
                        print("⚠️  使用占位符SimpleArticle类")
                    
                    with open(self.articles_file, 'rb') as f:
                        self.articles_data = pickle.load(f)
                    print(f"✅ 法条数据加载成功: {len(self.articles_data) if isinstance(self.articles_data, list) else '未知'}个法条")
                except Exception as e:
                    print(f"⚠️  法条数据加载失败: {e}")
                    print(f"   将使用内置法条解释")
                    self.articles_data = None
            
            return True
        except Exception as e:
            logger.error(f"加载数据失败: {e}")
            return False
    
    def get_article_content(self, article_number: str) -> Dict[str, Any]:
        """获取法条具体内容"""
        if not self.articles_data or not isinstance(self.articles_data, list):
            return None
        
        try:
            article_num = int(article_number)
            for article in self.articles_data:
                if hasattr(article, 'article_number') and article.article_number == article_num:
                    return {
                        'title': getattr(article, 'title', f'中华人民共和国刑法第{article_number}条'),
                        'content': getattr(article, 'content', ''),
                        'chapter': getattr(article, 'chapter', ''),
                        'section': getattr(article, 'section', '')
                    }
        except Exception:
            pass
        
        return None
    
    def get_case_examples(self, crime: str = None, article: str = None, limit: int = 3) -> List[Dict]:
        """获取案例参考"""
        if not self.cases_data or not isinstance(self.cases_data, list):
            return []
        
        examples = []
        for case in self.cases_data:
            try:
                # 获取案例的罪名和法条
                case_crimes = getattr(case, 'accusations', []) if hasattr(case, 'accusations') else []
                case_articles = getattr(case, 'relevant_articles', []) if hasattr(case, 'relevant_articles') else []
                case_fact = getattr(case, 'fact', '') if hasattr(case, 'fact') else ''
                case_id = getattr(case, 'case_id', '') if hasattr(case, 'case_id') else ''
                
                # 匹配条件
                match = False
                if crime and crime in case_crimes:
                    match = True
                if article and int(article) in case_articles:
                    match = True
                
                if match and case_fact:
                    examples.append({
                        'case_id': case_id,
                        'fact': case_fact,
                        'crimes': case_crimes,
                        'articles': case_articles,
                        'sentence_info': getattr(case, 'sentence_info', {}) if hasattr(case, 'sentence_info') else {}
                    })
                    
                    if len(examples) >= limit:
                        break
            except Exception:
                continue
        
        return examples
    
    def generate_interactive_network(self, max_nodes: int = 100) -> Dict[str, Any]:
        """生成交互式网络数据"""
        if not self.kg_data:
            return {}
        
        nodes = []
        edges = []
        
        # 获取映射数据
        crime_article_map = self.kg_data.get('crime_article_mapping', {})
        article_crime_map = self.kg_data.get('article_crime_mapping', {})
        
        # 计算统计信息
        crime_totals = {crime: sum(articles.values()) for crime, articles in crime_article_map.items()}
        article_totals = {article: sum(crimes.values()) for article, crimes in article_crime_map.items()}
        
        # 获取高频实体
        top_crimes = sorted(crime_totals.items(), key=lambda x: x[1], reverse=True)[:max_nodes//2]
        top_articles = sorted(article_totals.items(), key=lambda x: x[1], reverse=True)[:max_nodes//2]
        
        # 添加罪名节点（包含详细信息）
        for crime, total in top_crimes:
            related_articles = crime_article_map[crime]
            nodes.append({
                'id': f"crime_{crime}",
                'label': f"{crime}罪",
                'type': 'crime',
                'size': min(50, max(10, total / 10)),
                'color': '#FF6B6B',
                'details': {
                    'name': crime,
                    'full_name': f"{crime}罪",
                    'type': '罪名',
                    'total_cases': total,
                    'related_articles_count': len(related_articles),
                    'top_articles': sorted(related_articles.items(), key=lambda x: x[1], reverse=True)[:5]
                }
            })
        
        # 添加法条节点（包含详细信息）
        for article, total in top_articles:
            related_crimes = article_crime_map[article]
            
            # 获取法条解释
            explanation = self.article_explanations.get(article, None)
            
            # 获取法条具体内容
            article_content = self.get_article_content(article)
            
            # 获取案例参考
            case_examples = self.get_case_examples(article=article, limit=3)
            
            nodes.append({
                'id': f"article_{article}",
                'label': f"第{article}条",
                'type': 'article',
                'size': min(50, max(10, total / 10)),
                'color': '#4ECDC4',
                'details': {
                    'article_number': article,
                    'full_name': f"中华人民共和国刑法第{article}条",
                    'type': '法条',
                    'total_cases': total,
                    'related_crimes_count': len(related_crimes),
                    'top_crimes': sorted(related_crimes.items(), key=lambda x: x[1], reverse=True)[:5],
                    'explanation': explanation,
                    'article_content': article_content,
                    'case_examples': case_examples
                }
            })
        
        # 添加边（包含详细信息）
        edge_id = 0
        for crime, _ in top_crimes[:30]:
            if crime in crime_article_map:
                articles = crime_article_map[crime]
                for article, count in sorted(articles.items(), key=lambda x: x[1], reverse=True)[:5]:
                    if any(n['id'] == f"article_{article}" for n in nodes):
                        edges.append({
                            'id': f"edge_{edge_id}",
                            'source': f"crime_{crime}",
                            'target': f"article_{article}",
                            'weight': count,
                            'width': min(8, max(1, count / 50)),
                            'details': {
                                'crime': crime,
                                'article': article,
                                'case_count': count,
                                'relation_type': '罪名-法条关联',
                                'description': f"{crime}罪适用第{article}条，共{count}个案例"
                            }
                        })
                        edge_id += 1
        
        return {
            'nodes': nodes,
            'edges': edges,
            'total_nodes': len(nodes),
            'total_edges': len(edges)
        }
    
    def generate_interactive_html(self, network_data: Dict[str, Any], output_file: str = "interactive_graph.html"):
        """生成交互式HTML页面"""
        if not network_data:
            print("❌ 没有网络数据")
            return None
        
        nodes_js = json.dumps(network_data.get('nodes', []), ensure_ascii=False)
        edges_js = json.dumps(network_data.get('edges', []), ensure_ascii=False)
        
        html_content = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>交互式法律知识图谱</title>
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
            max-width: 1600px;
            margin: 0 auto;
            display: grid;
            grid-template-columns: 1fr 350px;
            gap: 20px;
            height: calc(100vh - 40px);
        }}
        
        .main-panel {{
            background: white;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            overflow: hidden;
            display: flex;
            flex-direction: column;
        }}
        
        .side-panel {{
            background: white;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            overflow: hidden;
            display: flex;
            flex-direction: column;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 1.8em;
            margin-bottom: 5px;
        }}
        
        .header p {{
            font-size: 0.9em;
            opacity: 0.9;
        }}
        
        .stats {{
            display: flex;
            justify-content: space-around;
            padding: 15px;
            background: #ecf0f1;
            border-bottom: 1px solid #dee2e6;
        }}
        
        .stat-item {{
            text-align: center;
        }}
        
        .stat-number {{
            font-size: 20px;
            font-weight: bold;
            color: #3498db;
        }}
        
        .stat-label {{
            color: #7f8c8d;
            margin-top: 3px;
            font-size: 12px;
        }}
        
        #graph-container {{
            flex: 1;
            background: #fafafa;
            position: relative;
        }}
        
        .controls {{
            padding: 15px;
            background: #f8f9fa;
            border-top: 1px solid #dee2e6;
            display: flex;
            justify-content: center;
            gap: 10px;
        }}
        
        .controls button {{
            padding: 8px 16px;
            background: #007bff;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 13px;
            transition: background 0.3s;
        }}
        
        .controls button:hover {{
            background: #0056b3;
        }}
        
        .info-panel {{
            flex: 1;
            overflow-y: auto;
            padding: 20px;
        }}
        
        .info-header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px;
            text-align: center;
        }}
        
        .info-header h2 {{
            font-size: 1.3em;
        }}
        
        .info-content {{
            padding: 20px;
        }}
        
        .info-empty {{
            text-align: center;
            color: #7f8c8d;
            padding: 40px 20px;
        }}
        
        .info-empty-icon {{
            font-size: 48px;
            margin-bottom: 15px;
        }}
        
        .info-section {{
            margin-bottom: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
            border-left: 4px solid #007bff;
        }}
        
        .info-section h3 {{
            color: #2c3e50;
            margin-bottom: 10px;
            font-size: 1.1em;
        }}
        
        .info-item {{
            margin: 8px 0;
            padding: 8px;
            background: white;
            border-radius: 5px;
        }}
        
        .info-label {{
            font-weight: bold;
            color: #495057;
            display: inline-block;
            min-width: 100px;
        }}
        
        .info-value {{
            color: #212529;
        }}
        
        .related-list {{
            list-style: none;
            padding: 0;
        }}
        
        .related-list li {{
            padding: 8px;
            margin: 5px 0;
            background: white;
            border-radius: 5px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .related-list .name {{
            font-weight: 500;
            color: #2c3e50;
        }}
        
        .related-list .count {{
            background: #007bff;
            color: white;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 12px;
        }}
        
        .node {{
            cursor: pointer;
            transition: all 0.3s;
        }}
        
        .node circle {{
            stroke: #fff;
            stroke-width: 3px;
            transition: all 0.3s;
        }}
        
        .node.selected circle {{
            stroke: #ffd700;
            stroke-width: 5px;
            filter: brightness(1.2);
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
            cursor: pointer;
            transition: all 0.3s;
        }}
        
        .link.selected {{
            stroke: #ffd700;
            stroke-opacity: 1;
            stroke-width: 4px !important;
        }}
        
        .link:hover {{
            stroke: #333;
            stroke-opacity: 1;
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
        
        .badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
            margin-right: 8px;
        }}
        
        .badge-crime {{
            background: #FF6B6B;
            color: white;
        }}
        
        .badge-article {{
            background: #4ECDC4;
            color: white;
        }}
        
        .badge-relation {{
            background: #95A5A6;
            color: white;
        }}
    </style>
</head>
<body>
    <div class="container">
        <!-- 主面板 -->
        <div class="main-panel">
            <div class="header">
                <h1>🏛️ 交互式法律知识图谱</h1>
                <p>点击节点或边查看详细信息</p>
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
            
            <div class="controls">
                <button onclick="resetView()">🔄 重置视图</button>
                <button onclick="zoomIn()">🔍 放大</button>
                <button onclick="zoomOut()">🔍 缩小</button>
                <button onclick="clearSelection()">✖️ 清除选择</button>
            </div>
        </div>
        
        <!-- 侧边信息面板 -->
        <div class="side-panel">
            <div class="info-header">
                <h2>📋 详细信息</h2>
            </div>
            
            <div class="info-panel" id="info-panel">
                <div class="info-empty">
                    <div class="info-empty-icon">👆</div>
                    <p>点击节点或边查看详细信息</p>
                </div>
            </div>
        </div>
    </div>

    <script>
        // 数据
        const nodes = {nodes_js};
        const edges = {edges_js};
        
        console.log('节点数:', nodes.length);
        console.log('边数:', edges.length);
        
        // 全局变量
        let selectedNode = null;
        let selectedEdge = null;
        let simulation = null;
        
        // 设置SVG
        const container = document.getElementById('graph-container');
        const width = container.offsetWidth;
        const height = container.offsetHeight;
        
        const svg = d3.select('#graph-container')
            .append('svg')
            .attr('width', width)
            .attr('height', height);
        
        const g = svg.append('g');
        
        // 缩放功能
        const zoom = d3.zoom()
            .scaleExtent([0.1, 4])
            .on('zoom', (event) => {{
                g.attr('transform', event.transform);
            }});
        
        svg.call(zoom);
        
        // 工具提示
        const tooltip = d3.select('body').append('div')
            .attr('class', 'tooltip')
            .style('opacity', 0);
        
        // 力导向图
        simulation = d3.forceSimulation(nodes)
            .force('link', d3.forceLink(edges).id(d => d.id).distance(120))
            .force('charge', d3.forceManyBody().strength(-350))
            .force('center', d3.forceCenter(width / 2, height / 2))
            .force('collision', d3.forceCollide().radius(d => Math.sqrt(d.size) * 2.5 + 10));
        
        // 绘制边
        const link = g.append('g')
            .selectAll('line')
            .data(edges)
            .enter().append('line')
            .attr('class', 'link')
            .attr('stroke-width', d => d.width || 2)
            .on('click', function(event, d) {{
                event.stopPropagation();
                selectEdge(d, this);
            }})
            .on('mouseover', function(event, d) {{
                if (!selectedEdge || selectedEdge.id !== d.id) {{
                    tooltip.transition().duration(200).style('opacity', .9);
                    tooltip.html(`
                        <strong>${{d.details.description}}</strong>
                    `)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                }}
            }})
            .on('mouseout', function() {{
                tooltip.transition().duration(500).style('opacity', 0);
            }});
        
        // 绘制节点
        const node = g.append('g')
            .selectAll('g')
            .data(nodes)
            .enter().append('g')
            .attr('class', 'node')
            .call(d3.drag()
                .on('start', dragstarted)
                .on('drag', dragged)
                .on('end', dragended))
            .on('click', function(event, d) {{
                event.stopPropagation();
                selectNode(d, this);
            }});
        
        // 添加圆形
        node.append('circle')
            .attr('r', d => Math.sqrt(d.size) * 2.5)
            .attr('fill', d => d.color)
            .on('mouseover', function(event, d) {{
                if (!selectedNode || selectedNode.id !== d.id) {{
                    tooltip.transition().duration(200).style('opacity', .9);
                    tooltip.html(`
                        <strong>${{d.label}}</strong><br/>
                        类型: ${{d.type === 'crime' ? '罪名' : '法条'}}<br/>
                        案例数: ${{d.details.total_cases}}
                    `)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                }}
            }})
            .on('mouseout', function() {{
                tooltip.transition().duration(500).style('opacity', 0);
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
        
        // 点击背景清除选择
        svg.on('click', () => {{
            clearSelection();
        }});
        
        // 选择节点
        function selectNode(d, element) {{
            // 清除之前的选择
            d3.selectAll('.node').classed('selected', false);
            d3.selectAll('.link').classed('selected', false);
            
            // 选中当前节点
            d3.select(element).classed('selected', true);
            selectedNode = d;
            selectedEdge = null;
            
            // 显示详细信息
            showNodeDetails(d);
        }}
        
        // 选择边
        function selectEdge(d, element) {{
            // 清除之前的选择
            d3.selectAll('.node').classed('selected', false);
            d3.selectAll('.link').classed('selected', false);
            
            // 选中当前边
            d3.select(element).classed('selected', true);
            selectedEdge = d;
            selectedNode = null;
            
            // 显示详细信息
            showEdgeDetails(d);
        }}
        
        // 显示节点详细信息
        function showNodeDetails(d) {{
            const details = d.details;
            let html = '';
            
            if (d.type === 'crime') {{
                html = `
                    <div class="info-content">
                        <div class="info-section">
                            <h3><span class="badge badge-crime">罪名</span>${{details.full_name}}</h3>
                            <div class="info-item">
                                <span class="info-label">罪名:</span>
                                <span class="info-value">${{details.name}}</span>
                            </div>
                            <div class="info-item">
                                <span class="info-label">总案例数:</span>
                                <span class="info-value">${{details.total_cases}} 个</span>
                            </div>
                            <div class="info-item">
                                <span class="info-label">关联法条数:</span>
                                <span class="info-value">${{details.related_articles_count}} 个</span>
                            </div>
                        </div>
                        
                        <div class="info-section">
                            <h3>📋 主要适用法条 (Top 5)</h3>
                            <ul class="related-list">
                                ${{details.top_articles.map(([article, count]) => `
                                    <li>
                                        <span class="name">第${{article}}条</span>
                                        <span class="count">${{count}}案例</span>
                                    </li>
                                `).join('')}}
                            </ul>
                        </div>
                    </div>
                `;
            }} else {{
                // 法条详情
                let explanationHtml = '';
                if (details.explanation) {{
                    explanationHtml = `
                        <div class="info-section">
                            <h3>📖 法条解释 - ${{details.explanation.title}}</h3>
                            <div style="padding: 12px; background: white; border-radius: 5px; line-height: 1.8; margin-bottom: 10px;">
                                <p style="color: #2c3e50; text-align: justify;">${{details.explanation.content}}</p>
                            </div>
                            <div style="padding: 10px; background: #fff3cd; border-radius: 5px; border-left: 4px solid #ffc107;">
                                <strong style="color: #856404;">构成要件:</strong>
                                <ul style="margin: 8px 0 0 20px; color: #856404;">
                                    ${{details.explanation.key_points.map(point => `<li style="margin: 5px 0;">${{point}}</li>`).join('')}}
                                </ul>
                            </div>
                        </div>
                    `;
                }}
                
                // 法条具体内容
                let articleContentHtml = '';
                if (details.article_content) {{
                    articleContentHtml = `
                        <div class="info-section">
                            <h3>📜 法条原文</h3>
                            <div style="padding: 15px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #4ECDC4;">
                                <div style="font-weight: bold; color: #2c3e50; margin-bottom: 10px;">
                                    ${{details.article_content.title}}
                                </div>
                                <div style="color: #495057; line-height: 1.8; text-align: justify; white-space: pre-wrap;">
                                    ${{details.article_content.content}}
                                </div>
                                ${{details.article_content.chapter ? `
                                    <div style="margin-top: 10px; font-size: 12px; color: #6c757d;">
                                        <strong>章节:</strong> ${{details.article_content.chapter}}
                                        ${{details.article_content.section ? ` | <strong>节:</strong> ${{details.article_content.section}}` : ''}}
                                    </div>
                                ` : ''}}
                            </div>
                        </div>
                    `;
                }}
                
                let caseExamplesHtml = '';
                if (details.case_examples && details.case_examples.length > 0) {{
                    caseExamplesHtml = `
                        <div class="info-section">
                            <h3>📚 相关案例 (${{details.case_examples.length}}个)</h3>
                            ${{details.case_examples.map((example, idx) => `
                                <div style="padding: 15px; background: white; border-radius: 8px; margin-bottom: 15px; border-left: 4px solid #4ECDC4; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                                        <div style="font-weight: bold; color: #2c3e50;">案例 ${{idx + 1}}</div>
                                        ${{example.case_id ? `<div style="font-size: 11px; color: #6c757d;">ID: ${{example.case_id}}</div>` : ''}}
                                    </div>
                                    <div style="color: #495057; line-height: 1.6; margin-bottom: 12px; text-align: justify; max-height: 120px; overflow-y: auto;">
                                        ${{example.fact}}
                                    </div>
                                    <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px;">
                                        <span style="font-size: 11px; background: #FF6B6B; color: white; padding: 4px 10px; border-radius: 12px;">
                                            ${{example.crimes.join('、')}}
                                        </span>
                                        <span style="font-size: 11px; background: #4ECDC4; color: white; padding: 4px 10px; border-radius: 12px;">
                                            第${{example.articles.join('、')}}条
                                        </span>
                                    </div>
                                    ${{example.sentence_info && Object.keys(example.sentence_info).length > 0 ? `
                                        <div style="padding: 8px; background: #f8f9fa; border-radius: 5px; font-size: 12px;">
                                            <strong>判决信息:</strong>
                                            ${{Object.entries(example.sentence_info).map(([key, value]) => `
                                                <span style="margin-right: 10px;"><strong>${{key}}:</strong> ${{value}}</span>
                                            `).join('')}}
                                        </div>
                                    ` : ''}}
                                </div>
                            `).join('')}}
                        </div>
                    `;
                }}
                
                html = `
                    <div class="info-content">
                        <div class="info-section">
                            <h3><span class="badge badge-article">法条</span>${{details.full_name}}</h3>
                            <div class="info-item">
                                <span class="info-label">法条编号:</span>
                                <span class="info-value">第${{details.article_number}}条</span>
                            </div>
                            <div class="info-item">
                                <span class="info-label">总案例数:</span>
                                <span class="info-value">${{details.total_cases}} 个</span>
                            </div>
                            <div class="info-item">
                                <span class="info-label">关联罪名数:</span>
                                <span class="info-value">${{details.related_crimes_count}} 个</span>
                            </div>
                        </div>
                        
                        ${{articleContentHtml}}
                        
                        ${{explanationHtml}}
                        
                        <div class="info-section">
                            <h3>⚖️ 主要适用罪名 (Top 5)</h3>
                            <ul class="related-list">
                                ${{details.top_crimes.map(([crime, count]) => `
                                    <li>
                                        <span class="name">${{crime}}罪</span>
                                        <span class="count">${{count}}案例</span>
                                    </li>
                                `).join('')}}
                            </ul>
                        </div>
                        
                        ${{caseExamplesHtml}}
                    </div>
                `;
            }}
            
            document.getElementById('info-panel').innerHTML = html;
        }}
        
        // 显示边详细信息
        function showEdgeDetails(d) {{
            const details = d.details;
            const html = `
                <div class="info-content">
                    <div class="info-section">
                        <h3><span class="badge badge-relation">关系</span>${{details.relation_type}}</h3>
                        <div class="info-item">
                            <span class="info-label">罪名:</span>
                            <span class="info-value">${{details.crime}}罪</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">法条:</span>
                            <span class="info-value">第${{details.article}}条</span>
                        </div>
                        <div class="info-item">
                            <span class="info-label">案例数量:</span>
                            <span class="info-value">${{details.case_count}} 个</span>
                        </div>
                    </div>
                    
                    <div class="info-section">
                        <h3>📝 关系描述</h3>
                        <p style="padding: 10px; background: white; border-radius: 5px; line-height: 1.6;">
                            ${{details.description}}
                        </p>
                    </div>
                </div>
            `;
            
            document.getElementById('info-panel').innerHTML = html;
        }}
        
        // 清除选择
        function clearSelection() {{
            d3.selectAll('.node').classed('selected', false);
            d3.selectAll('.link').classed('selected', false);
            selectedNode = null;
            selectedEdge = null;
            
            document.getElementById('info-panel').innerHTML = `
                <div class="info-empty">
                    <div class="info-empty-icon">👆</div>
                    <p>点击节点或边查看详细信息</p>
                </div>
            `;
        }}
        
        // 控制函数
        function resetView() {{
            svg.transition().duration(750).call(
                zoom.transform,
                d3.zoomIdentity
            );
            simulation.alpha(1).restart();
        }}
        
        function zoomIn() {{
            svg.transition().call(zoom.scaleBy, 1.3);
        }}
        
        function zoomOut() {{
            svg.transition().call(zoom.scaleBy, 0.7);
        }}
        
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
        
        print(f"✅ 交互式可视化页面已生成: {output_file}")
        return output_file
    
    def run(self):
        """运行交互式查看器"""
        print("🎨 交互式法律知识图谱查看器")
        print("=" * 60)
        
        # 加载数据
        if not self.load_graph_data():
            print("❌ 数据加载失败")
            return
        
        print("\n🎯 生成交互式可视化...")
        print("提示: 生成的页面支持:")
        print("  - 点击节点查看罪名/法条详细信息")
        print("  - 点击边查看关系详细信息")
        print("  - 拖拽节点调整位置")
        print("  - 缩放和平移查看")
        
        # 生成网络数据
        network_data = self.generate_interactive_network(max_nodes=100)
        
        if not network_data:
            print("❌ 网络数据生成失败")
            return
        
        # 生成HTML
        html_file = self.generate_interactive_html(network_data)
        
        if html_file:
            print(f"\n✅ 生成成功!")
            print(f"📊 节点数: {network_data['total_nodes']}")
            print(f"🔗 边数: {network_data['total_edges']}")
            print(f"📁 文件: {html_file}")
            print("\n🌐 正在打开浏览器...")
            webbrowser.open(html_file)

def main():
    """主函数"""
    viewer = InteractiveGraphViewer()
    viewer.run()

if __name__ == "__main__":
    main()


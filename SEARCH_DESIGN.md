# 搜索功能设计文档

基于用户提供的设计思路，我们实现了完整的搜索功能体系。

## 🎯 设计思路

```python
user_query = "什么是盗窃罪？"

# ① 向量库召回相似法律文本
vector_context = vector_search_engine.search(user_query, top_k=3)

# ② 知识图谱中查询相关实体关系
kg_context = kg_client.query_related_entities(user_query)

# ③ 拼接增强后的 prompt
enhanced_prompt = f"""
用户问题：{user_query}

以下是相关的法律知识与图谱信息：
{vector_context}

图谱关系：
{kg_context}

请基于以上知识回答问题。
"""

# ④ 生成回答
response = await llm_client.generate_response(enhanced_prompt, max_tokens=200)
```

## 🔍 搜索功能架构

### 1. 基础搜索流程

```python
# 步骤1: 向量搜索
vector_results = vector_search_engine.search(user_query, top_k=3)

# 步骤2: 知识图谱搜索
kg_results = kg_builder.expand_query_with_relations(user_query)

# 步骤3: 构建增强prompt
enhanced_prompt = build_enhanced_prompt(user_query, vector_results, kg_results)

# 步骤4: LLM生成
response = await llm_client.generate_text(enhanced_prompt, max_tokens=200)
```

### 2. 混合搜索流程

```python
# 步骤1: 向量搜索
vector_results = vector_engine.search(user_query, top_k=3)

# 步骤2: BM25搜索
bm25_results = hybrid_engine.bm25_search(user_query, top_k=3)

# 步骤3: 知识图谱搜索
kg_results = hybrid_engine.kg_search(user_query, top_k=3)

# 步骤4: 融合结果
hybrid_results = hybrid_engine.hybrid_search(user_query, top_k=5)
```

### 3. 集成搜索流程

```python
# 一站式搜索和生成
result = await integrated_engine.search_and_generate(user_query, top_k=3)

# 返回结果包含:
# - user_query: 用户问题
# - response: LLM生成的回答
# - vector_context: 向量搜索上下文
# - kg_context: 知识图谱上下文
# - hybrid_context: 混合搜索上下文
# - response_time: 响应时间
# - success: 是否成功
```

## 📋 搜索功能列表

### 1. 基础搜索功能

- **向量搜索**: 基于语义相似度的法律条文检索
- **知识图谱搜索**: 基于实体关系的法律知识查询
- **LLM生成**: 基于检索结果的法律问题回答

### 2. 混合搜索功能

- **BM25搜索**: 基于关键词匹配的文本检索
- **向量搜索**: 基于语义相似度的文本检索
- **知识图谱搜索**: 基于实体关系的知识检索
- **结果融合**: 多种搜索策略的智能融合

### 3. 集成搜索功能

- **一站式搜索**: 集成所有搜索策略
- **智能生成**: 基于多源信息的智能回答
- **批量处理**: 高效处理多个查询
- **结果统计**: 详细的搜索性能统计

## 🚀 使用方法

### 1. 基础搜索

```python
# 初始化组件
vector_engine = VectorSearchEngine(embedder)
kg_builder = KnowledgeGraphBuilder(neo4j_uri, username, password)
llm_client = LLMClient(config)

# 执行搜索
user_query = "什么是盗窃罪？"
vector_results = vector_engine.search(user_query, top_k=3)
kg_results = kg_builder.expand_query_with_relations(user_query)
enhanced_prompt = build_enhanced_prompt(user_query, vector_results, kg_results)
response = await llm_client.generate_text(enhanced_prompt, max_tokens=200)
```

### 2. 混合搜索

```python
# 初始化混合搜索引擎
hybrid_engine = HybridSearchEngine(vector_engine, kg_builder)

# 执行混合搜索
hybrid_results = hybrid_engine.hybrid_search(user_query, top_k=5)
```

### 3. 集成搜索

```python
# 初始化集成搜索引擎
integrated_engine = IntegratedSearchEngine(
    vector_engine, hybrid_engine, kg_builder, llm_client
)

# 执行集成搜索
result = await integrated_engine.search_and_generate(user_query, top_k=3)
```

## 📊 搜索统计

### 1. 向量搜索统计

```python
stats = vector_engine.get_search_statistics()
# 返回:
# {
#     'loaded': True,
#     'total_documents': 1000,
#     'embedding_dimension': 768
# }
```

### 2. 混合搜索统计

```python
stats = hybrid_engine.get_search_statistics()
# 返回:
# {
#     'vector_engine_loaded': True,
#     'bm25_loaded': True,
#     'kg_available': True,
#     'total_documents': 1000,
#     'embedding_dimension': 768,
#     'bm25_weight': 0.3,
#     'vector_weight': 0.5,
#     'kg_weight': 0.2
# }
```

### 3. 集成搜索统计

```python
stats = integrated_engine.get_search_statistics()
# 返回:
# {
#     'vector_engine_loaded': True,
#     'hybrid_engine_stats': {...},
#     'kg_available': True,
#     'llm_available': True
# }
```

## 🧪 测试示例

### 1. 运行基础搜索示例

```bash
python simple_search_flow.py
```

### 2. 运行完整搜索示例

```bash
python search_examples.py
```

### 3. 运行集成搜索测试

```bash
python test_enhanced_hybrid_search.py
```

## 📈 性能优化

### 1. 向量搜索优化

- 使用预训练的Lawformer模型
- 批量编码提高效率
- 向量索引加速检索

### 2. 知识图谱优化

- 实体关系预计算
- 查询结果缓存
- 异步查询处理

### 3. 混合搜索优化

- 权重自适应调整
- 结果去重处理
- 分数归一化

## 🔧 配置参数

### 1. 搜索权重配置

```python
# 混合搜索权重
bm25_weight = 0.3    # BM25权重
vector_weight = 0.5  # 向量搜索权重
kg_weight = 0.2      # 知识图谱权重
```

### 2. 搜索参数配置

```python
# 搜索结果数量
top_k = 3           # 基础搜索数量
top_k = 5           # 混合搜索数量
top_k = 10          # 集成搜索数量

# LLM生成参数
max_tokens = 200    # 最大生成长度
temperature = 0.2   # 生成温度
```

## 🎉 总结

基于用户提供的设计思路，我们实现了完整的搜索功能体系：

- ✅ **基础搜索**: 向量搜索 + 知识图谱 + LLM生成
- ✅ **混合搜索**: 向量 + BM25 + 知识图谱融合
- ✅ **集成搜索**: 一站式搜索和生成
- ✅ **批量处理**: 高效处理多个查询
- ✅ **性能监控**: 详细的搜索性能统计
- ✅ **配置灵活**: 可调节的搜索参数

这套搜索功能体系能够为法律知识图谱系统提供强大的检索和生成能力！



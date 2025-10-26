# 法律知识图谱系统

基于知识图谱和RAG技术的智能法律问答系统，支持多路召回、知识图谱增强和大模型生成。

## 🏗️ 系统架构

```
数据输入 → NER提取 → 知识图谱 → 向量化 → 多路召回 → 大模型推理
    ↓         ↓         ↓         ↓         ↓         ↓
法律文件   实体识别   Neo4j图    Lawformer  融合排序   LLM生成
案例数据   关系抽取   节点关系   向量编码   加权融合   智能回答
```

## 🚀 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <repository-url>
cd legal-knowledge-graph

# 安装依赖
pip install -r requirements.txt

# 创建必要目录
mkdir -p data/laws data/cases data/processed/vectors logs
```

### 2. 配置环境变量

创建 `.env` 文件：

```bash
# Neo4j配置
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password

# LLM配置（选择一种或多种）
# Cloudflare
CF_ACCOUNT_ID=your_account_id
CF_API_TOKEN=your_api_token

# GLM
GLM_API_KEY=your_glm_api_key

# Gemini
GEMINI_API_KEY=your_gemini_api_key

# SiliconFlow
SILICONFLOW_API_KEY=your_siliconflow_api_key
```

### 3. 准备数据

将法律数据放入 `data/` 目录：

```
data/
├── laws/           # 法律条文（Markdown格式）
│   ├── 刑法.md
│   └── 刑法修正案.md
├── cases/          # 案例数据
│   ├── crime.txt   # 罪名列表
│   └── legal_cases.json  # 案例数据
└── processed/      # 处理后的数据
```

### 4. 运行系统

#### 命令行版本

```bash
python main.py
```

#### Web界面版本

```bash
streamlit run demo_streamlit.py
```

## 📚 核心功能

### 1. 数据预处理
- **NER实体识别**: 提取法条、罪名、案例等法律实体
- **关系抽取**: 构建实体间的法律关系
- **数据清洗**: 去重、标准化处理

### 2. 知识图谱构建
- **Neo4j图数据库**: 存储法律实体和关系
- **实体类型**: 法条、罪名、案例、章节
- **关系类型**: CONTAINS、DEFINES、APPLIES、INVOLVES

### 3. 向量化处理
- **Lawformer模型**: 专门用于法律文本的嵌入模型
- **批量处理**: 支持大规模文档向量化
- **向量存储**: 持久化向量数据

### 4. 多路召回搜索
- **混合搜索**: BM25 + 向量搜索融合
- **Query2doc**: LLM生成假设文档片段
- **HyDE**: LLM生成假设答案
- **RRF融合**: 倒数排名融合算法

### 5. 知识图谱增强
- **查询扩展**: 基于知识图谱扩展相关概念
- **关系推理**: 利用实体关系增强搜索
- **上下文丰富**: 提供更丰富的背景信息

### 6. 大模型集成
- **多服务商支持**: Cloudflare、GLM、Gemini、SiliconFlow
- **自动备选**: 服务失败时自动切换
- **RAG生成**: 基于检索结果生成回答

## 🔧 配置说明

### 搜索权重配置

```python
# 多路召回权重
HYBRID_WEIGHT = 0.4      # 混合搜索权重
QUERY2DOC_WEIGHT = 0.3   # Query2doc权重
HYDE_WEIGHT = 0.3        # HyDE权重

# 知识图谱增强权重
KG_ORIGINAL_WEIGHT = 0.5        # 原始查询权重
KG_RELATED_ARTICLE_WEIGHT = 0.3  # 相关法条权重
KG_RELATED_CRIME_WEIGHT = 0.2    # 相关罪名权重
```

### 模型配置

```python
# 嵌入模型
MODEL_NAME = "thunlp/Lawformer"
EMBEDDING_DIM = 768
MAX_SEQUENCE_LENGTH = 4096

# 搜索配置
SEARCH_TOP_K = 20
BATCH_SIZE = 8
```

## 📊 使用示例

### 基本问答

```python
from main import LegalKnowledgeGraphSystem

# 初始化系统
system = LegalKnowledgeGraphSystem()
await system.initialize()

# 回答问题
result = await system.ask_question("什么是故意伤害罪？")
print(result['answer'])
```

### 批量问答

```python
questions = [
    "什么是故意伤害罪？",
    "盗窃罪的量刑标准是什么？",
    "交通肇事罪的构成要件有哪些？"
]

results = await system.batch_ask_questions(questions)
for result in results:
    print(f"问题: {result['question']}")
    print(f"回答: {result['answer']}")
```

### 系统状态监控

```python
status = system.get_system_status()
print(f"系统状态: {status['status']}")
print(f"统计信息: {status['statistics']}")
```

## 🛠️ 开发指南

### 项目结构

```
├── config/                 # 配置文件
│   └── settings.py
├── src/                    # 源代码
│   ├── data_processing/    # 数据处理
│   ├── embeddings/         # 向量化
│   ├── knowledge_graph/    # 知识图谱
│   ├── search/            # 搜索引擎
│   ├── llm/               # 大模型
│   └── rag/               # RAG系统
├── data/                  # 数据目录
├── logs/                  # 日志目录
├── main.py               # 主程序
├── demo_streamlit.py     # Web演示
└── requirements.txt      # 依赖列表
```

### 添加新的LLM服务商

1. 在 `src/llm/llm_client.py` 中添加新的服务商配置
2. 实现对应的API调用逻辑
3. 在 `_try_with_fallback` 方法中添加备选逻辑

### 添加新的搜索策略

1. 在 `src/search/` 目录下创建新的搜索引擎
2. 在 `MultiRetrievalEngine` 中集成新策略
3. 更新权重配置和融合算法

## 📈 性能优化

### 向量化优化
- 使用批量处理减少模型加载次数
- 实现向量缓存机制
- 支持增量更新

### 搜索优化
- 实现向量索引（如Faiss）
- 优化BM25索引构建
- 使用异步处理提高并发性能

### 大模型优化
- 实现请求缓存
- 使用连接池
- 支持流式响应

## 🐛 故障排除

### 常见问题

1. **Neo4j连接失败**
   - 检查Neo4j服务是否启动
   - 验证连接参数是否正确

2. **模型加载失败**
   - 检查网络连接
   - 验证模型名称是否正确

3. **LLM服务不可用**
   - 检查API密钥配置
   - 验证服务商状态

### 日志查看

```bash
# 查看系统日志
tail -f logs/legal_kg_system.log

# 查看错误日志
grep "ERROR" logs/legal_kg_system.log
```

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📞 联系方式

如有问题，请通过以下方式联系：
- 提交GitHub Issue
- 发送邮件至 [your-email@example.com]




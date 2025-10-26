#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
法律知识图谱系统配置文件
"""

import os
from pathlib import Path
from typing import Optional, List, Dict, Any

class Config:
    """系统配置类"""
    
    # 基础路径配置
    BASE_DIR = Path(__file__).parent.parent
    DATA_DIR = BASE_DIR / "data"
    PROCESSED_DIR = DATA_DIR / "processed"
    VECTORS_DIR = PROCESSED_DIR / "vectors"
    MODELS_DIR = BASE_DIR / "models"
    LOGS_DIR = BASE_DIR / "logs"
    
    # 数据文件路径
    LAWS_DIR = DATA_DIR / "laws"
    CASES_DIR = DATA_DIR / "cases"
    CRIME_FILE = CASES_DIR / "crime.txt"
    LEGAL_CASES_FILE = CASES_DIR / "legal_cases.json"
    
    # 模型配置
    MODEL_NAME = "thunlp/Lawformer"
    EMBEDDING_DIM = 768
    MAX_SEQUENCE_LENGTH = 4096
    BATCH_SIZE = 8
    
    # 向量化配置
    VECTOR_CACHE_FILE = VECTORS_DIR / "criminal_articles_vectors.pkl"
    KNOWLEDGE_GRAPH_FILE = PROCESSED_DIR / "knowledge_graph.pkl"
    
    # Neo4j配置
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")
    NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "12345678")
    
    # 搜索配置
    SEARCH_TOP_K = 20
    HYBRID_WEIGHT = 0.4
    QUERY2DOC_WEIGHT = 0.3
    HYDE_WEIGHT = 0.3
    
    # 知识图谱增强权重
    KG_ORIGINAL_WEIGHT = 0.5
    KG_RELATED_ARTICLE_WEIGHT = 0.3
    KG_RELATED_CRIME_WEIGHT = 0.2
    
    # LLM配置
    LLM_ENABLED = True
    LLM_PROVIDER_CLOUDFLARE = False
    LLM_PROVIDER_GLM = False
    LLM_PROVIDER_GEMINI = False
    LLM_PROVIDER_SILICONFLOW = True
    LLM_PROVIDER_QWEN = True
    
    # Cloudflare配置
    CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID")
    CF_API_TOKEN = os.getenv("CF_API_TOKEN")
    CF_MODEL = "@cf/openai/gpt-oss-20b"
    
    # GLM配置
    GLM_API_KEY = os.getenv("GLM_API_KEY")
    GLM_BASE_URL = "https://open.bigmodel.cn/api/paas/v4/"
    GLM_MODEL = "glm-4"
    
    # Gemini配置
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = "gemini-pro"
    
    # SiliconFlow配置
    SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY")
    SILICONFLOW_BASE_URL = "https://api.siliconflow.cn/v1"
    SILICONFLOW_MODELS = ["Qwen/Qwen2.5-7B-Instruct", "Qwen/Qwen2.5-14B-Instruct"]
    
    # Qwen配置
    QWEN_API_KEY = os.getenv("QWEN_API_KEY", "sk-4fc96a9cbf7249b8b145e2944e84807e")
    QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    QWEN_MODEL = "qwen-plus"
    
    # 日志配置
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s:%(funcName)s:%(lineno)d - %(message)s"
    
    # 性能配置
    ENABLE_QUERY2DOC = True
    ENABLE_HYDE = True
    ENABLE_KNOWLEDGE_GRAPH = True
    ENABLE_BM25 = True
    
    # 缓存配置
    ENABLE_CACHE = True
    CACHE_TTL = 3600  # 1小时
    
    @classmethod
    def create_directories(cls):
        """创建必要的目录"""
        directories = [
            cls.DATA_DIR,
            cls.PROCESSED_DIR,
            cls.VECTORS_DIR,
            cls.MODELS_DIR,
            cls.LOGS_DIR,
            cls.LAWS_DIR,
            cls.CASES_DIR
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            print(f"创建目录: {directory}")

# 创建全局配置实例
config = Config()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
环境设置脚本
帮助用户配置和测试系统环境
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

def check_python_version():
    """检查Python版本"""
    logger.info("检查Python版本...")
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        logger.error(f"❌ Python版本过低: {version.major}.{version.minor}")
        logger.error("需要Python 3.8或更高版本")
        return False
    
    logger.info(f"✅ Python版本: {version.major}.{version.minor}.{version.micro}")
    return True

def install_dependencies():
    """安装依赖"""
    logger.info("安装Python依赖...")
    
    try:
        # 检查requirements.txt是否存在
        if not Path("requirements.txt").exists():
            logger.error("❌ requirements.txt文件不存在")
            return False
        
        # 安装依赖
        result = subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info("✅ 依赖安装成功")
            return True
        else:
            logger.error(f"❌ 依赖安装失败: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"❌ 安装依赖时出错: {e}")
        return False

def create_directories():
    """创建必要目录"""
    logger.info("创建项目目录...")
    
    directories = [
        "data",
        "data/laws",
        "data/cases", 
        "data/processed",
        "data/processed/vectors",
        "logs",
        "models"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        logger.info(f"✅ 创建目录: {directory}")
    
    return True

def create_env_file():
    """创建环境变量文件"""
    logger.info("创建环境变量文件...")
    
    env_content = """# 法律知识图谱系统环境配置

# Neo4j配置
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password

# LLM服务配置（选择一种或多种）

# Cloudflare Workers AI
CF_ACCOUNT_ID=your_account_id
CF_API_TOKEN=your_api_token

# GLM
GLM_API_KEY=your_glm_api_key

# Google Gemini
GEMINI_API_KEY=your_gemini_api_key

# SiliconFlow
SILICONFLOW_API_KEY=your_siliconflow_api_key

# Qwen (阿里云通义千问)
QWEN_API_KEY=sk-5642582dd20a44d2b29bc7e15b39cc49

# 系统配置
LLM_ENABLED=true
LLM_PROVIDER_CLOUDFLARE=false
LLM_PROVIDER_GLM=false
LLM_PROVIDER_GEMINI=false
LLM_PROVIDER_SILICONFLOW=false
LLM_PROVIDER_QWEN=true
"""
    
    env_file = Path(".env")
    if not env_file.exists():
        with open(env_file, "w", encoding="utf-8") as f:
            f.write(env_content)
        logger.info("✅ 创建 .env 文件")
        logger.info("💡 请编辑 .env 文件配置您的API密钥")
    else:
        logger.info("✅ .env 文件已存在")
    
    return True

def test_imports():
    """测试模块导入"""
    logger.info("测试模块导入...")
    
    try:
        # 测试基础模块
        import torch
        import numpy as np
        import pandas as pd
        import sklearn
        logger.info("✅ 基础科学计算库导入成功")
        
        # 测试NLP库
        import transformers
        import sentence_transformers
        logger.info("✅ NLP库导入成功")
        
        # 测试图数据库
        try:
            import neo4j
            logger.info("✅ Neo4j驱动导入成功")
        except ImportError:
            logger.warning("⚠️ Neo4j驱动未安装，图数据库功能将不可用")
        
        # 测试Web框架
        try:
            import streamlit
            logger.info("✅ Streamlit导入成功")
        except ImportError:
            logger.warning("⚠️ Streamlit未安装，Web界面将不可用")
        
        return True
        
    except ImportError as e:
        logger.error(f"❌ 模块导入失败: {e}")
        return False

def run_simple_test():
    """运行简单测试"""
    logger.info("运行系统测试...")
    
    try:
        # 运行简化演示
        result = subprocess.run([
            sys.executable, "simple_demo.py"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info("✅ 系统测试通过")
            return True
        else:
            logger.error(f"❌ 系统测试失败: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"❌ 运行测试时出错: {e}")
        return False

def print_next_steps():
    """打印后续步骤"""
    logger.info("=" * 50)
    logger.info("🎉 环境设置完成！")
    logger.info("=" * 50)
    logger.info("📋 后续步骤：")
    logger.info("1. 编辑 .env 文件配置API密钥")
    logger.info("2. 启动Neo4j数据库（可选）")
    logger.info("3. 运行 python simple_demo.py 测试基本功能")
    logger.info("4. 运行 python main.py 启动完整系统")
    logger.info("5. 运行 streamlit run demo_streamlit.py 启动Web界面")
    logger.info("=" * 50)

def main():
    """主函数"""
    logger.info("🚀 法律知识图谱系统环境设置")
    logger.info("=" * 50)
    
    steps = [
        ("检查Python版本", check_python_version),
        ("创建项目目录", create_directories),
        ("安装依赖", install_dependencies),
        ("创建环境文件", create_env_file),
        ("测试模块导入", test_imports),
        ("运行系统测试", run_simple_test)
    ]
    
    for step_name, step_func in steps:
        logger.info(f"执行步骤: {step_name}")
        if not step_func():
            logger.error(f"❌ 步骤失败: {step_name}")
            return False
        logger.info("-" * 30)
    
    print_next_steps()
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)


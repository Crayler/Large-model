#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
法律语音问答系统启动脚本
避免Streamlit警告和异步问题
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# 设置环境变量，避免Streamlit警告
os.environ['STREAMLIT_SERVER_HEADLESS'] = 'true'
os.environ['STREAMLIT_SERVER_ENABLE_CORS'] = 'false'
os.environ['STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION'] = 'false'

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

def check_dependencies():
    """检查依赖"""
    required_packages = [
        'streamlit',
        'dashscope',
        'openai',
        'pydub',
        'audio-recorder-streamlit',
        'requests',
        'numpy',
        'pandas'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        logger.error(f"缺少依赖包: {', '.join(missing_packages)}")
        logger.info("请运行: pip install " + " ".join(missing_packages))
        return False
    
    return True

def run_legal_voice_system():
    """运行法律语音问答系统"""
    try:
        # 检查依赖
        if not check_dependencies():
            return False
        
        # 设置Streamlit配置
        streamlit_config = {
            'server.headless': 'true',
            'server.enableCORS': 'false',
            'server.enableXsrfProtection': 'false',
            'browser.gatherUsageStats': 'false',
            'theme.base': 'light',
            'theme.primaryColor': '#1f77b4',
            'theme.backgroundColor': '#ffffff',
            'theme.secondaryBackgroundColor': '#f0f2f6',
            'theme.textColor': '#262730'
        }
        
        # 创建配置文件
        config_dir = Path.home() / '.streamlit'
        config_dir.mkdir(exist_ok=True)
        
        config_file = config_dir / 'config.toml'
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write('[server]\n')
            f.write('headless = true\n')
            f.write('enableCORS = false\n')
            f.write('enableXsrfProtection = false\n')
            f.write('\n[browser]\n')
            f.write('gatherUsageStats = false\n')
            f.write('\n[theme]\n')
            f.write('base = "light"\n')
            f.write('primaryColor = "#1f77b4"\n')
            f.write('backgroundColor = "#ffffff"\n')
            f.write('secondaryBackgroundColor = "#f0f2f6"\n')
            f.write('textColor = "#262730"\n')
        
        logger.info("✅ Streamlit配置已设置")
        
        # 运行Streamlit应用
        logger.info("🚀 启动法律语音问答系统...")
        logger.info("📱 系统将在浏览器中打开")
        logger.info("🔧 如果遇到问题，请检查端口是否被占用")
        
        # 使用subprocess运行Streamlit
        cmd = [
            sys.executable, '-m', 'streamlit', 'run', 
            'simple_legal_voice.py',
            '--server.port=8501',
            '--server.address=localhost',
            '--server.headless=true',
            '--browser.gatherUsageStats=false'
        ]
        
        subprocess.run(cmd, check=True)
        
        return True
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Streamlit启动失败: {e}")
        return False
    except Exception as e:
        logger.error(f"系统启动失败: {e}")
        return False

def main():
    """主函数"""
    print("⚖️ 法律语音问答系统启动器")
    print("=" * 50)
    
    # 检查Python版本
    if sys.version_info < (3, 8):
        print("❌ 需要Python 3.8或更高版本")
        return
    
    print(f"✅ Python版本: {sys.version}")
    
    # 检查当前目录
    current_dir = Path.cwd()
    print(f"📁 当前目录: {current_dir}")
    
    # 检查必要文件
    required_files = [
        'simple_legal_voice.py',
        'src/knowledge_graph/knowledge_graph_builder.py',
        'src/embeddings/lawformer_embedder.py',
        'config/settings.py'
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ 缺少必要文件: {', '.join(missing_files)}")
        print("请确保在正确的项目目录中运行此脚本")
        return
    
    print("✅ 所有必要文件存在")
    
    # 启动系统
    print("\n🚀 正在启动法律语音问答系统...")
    success = run_legal_voice_system()
    
    if success:
        print("✅ 系统启动成功！")
    else:
        print("❌ 系统启动失败")
        print("\n🔧 故障排除建议:")
        print("1. 检查端口8501是否被占用")
        print("2. 确保所有依赖已安装")
        print("3. 检查API密钥配置")
        print("4. 查看错误日志获取详细信息")

if __name__ == "__main__":
    main()



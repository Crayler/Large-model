#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
法律知识图谱演示系统启动脚本
支持语音交互的完整功能
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# 设置环境变量，避免警告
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
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        logger.error(f"缺少依赖包: {', '.join(missing_packages)}")
        logger.info("请运行: pip install " + " ".join(missing_packages))
        return False
    
    return True

def setup_streamlit_config():
    """设置Streamlit配置"""
    config_dir = Path.home() / '.streamlit'
    config_dir.mkdir(exist_ok=True)
    
    config_file = config_dir / 'config.toml'
    config_content = """[server]
headless = true
enableCORS = false
enableXsrfProtection = false

[browser]
gatherUsageStats = false

[theme]
base = "light"
primaryColor = "#1f77b4"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
"""
    
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write(config_content)
    
    logger.info(f"✅ Streamlit配置已设置: {config_file}")

def run_demo():
    """运行演示系统"""
    try:
        # 检查依赖
        if not check_dependencies():
            logger.error("依赖检查失败，请安装缺失的包")
            return False
        
        # 设置配置
        setup_streamlit_config()
        
        # 运行Streamlit应用
        logger.info("🚀 启动法律知识图谱演示系统...")
        logger.info("📱 系统将在浏览器中打开")
        logger.info("🎤 支持语音交互功能")
        
        cmd = [
            sys.executable, '-m', 'streamlit', 'run', 
            'demo_streamlit.py',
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
    print("⚖️ 法律知识图谱演示系统启动器")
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
        'demo_streamlit.py',
        'main.py',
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
    print("\n🚀 正在启动演示系统...")
    success = run_demo()
    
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



#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Streamlit启动脚本
确保在正确的项目目录下运行Streamlit
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    """启动Streamlit应用"""
    # 获取脚本所在目录（项目根目录）
    project_root = Path(__file__).parent.absolute()
    
    print(f"项目根目录: {project_root}")
    print(f"当前工作目录: {Path.cwd()}")
    
    # 切换到项目根目录
    os.chdir(project_root)
    print(f"切换到项目根目录: {Path.cwd()}")
    
    # 检查关键文件是否存在
    demo_file = project_root / "demo_streamlit.py"
    if not demo_file.exists():
        print(f"❌ 未找到demo_streamlit.py文件: {demo_file}")
        return
    
    print(f"✅ 找到Streamlit应用文件: {demo_file}")
    
    # 检查数据目录
    data_dir = project_root / "data"
    processed_dir = project_root / "processed"
    separated_data_dir = project_root / "processed" / "separated_vectors_chunks"
    
    print(f"数据目录: {data_dir} {'✅' if data_dir.exists() else '❌'}")
    print(f"处理目录: {processed_dir} {'✅' if processed_dir.exists() else '❌'}")
    print(f"分离数据目录: {separated_data_dir} {'✅' if separated_data_dir.exists() else '❌'}")
    
    # 启动Streamlit
    print("\n🚀 启动Streamlit应用...")
    print("=" * 50)
    
    try:
        # 使用subprocess启动streamlit
        cmd = [
            sys.executable, "-m", "streamlit", "run", 
            str(demo_file),
            "--server.port", "8501",
            "--server.address", "localhost"
        ]
        
        print(f"执行命令: {' '.join(cmd)}")
        subprocess.run(cmd, cwd=project_root)
        
    except KeyboardInterrupt:
        print("\n👋 用户中断，退出应用")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

if __name__ == "__main__":
    main()

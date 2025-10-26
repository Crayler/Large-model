#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Streamlit演示应用
提供Web界面进行法律知识图谱问答，支持语音交互
"""

import streamlit as st
import asyncio
import json
import time
import os
import base64
import tempfile
import requests
import sys
from typing import Dict, Any, List
from io import BytesIO
from pathlib import Path

# 设置项目根目录路径
PROJECT_ROOT = Path(__file__).parent.absolute()
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(PROJECT_ROOT))

# 导入系统组件
from main import LegalKnowledgeGraphSystem
from src.search.enhanced_kg_vectorization_comparator import EnhancedKGVectorizationComparator

# 语音处理依赖
try:
    from audio_recorder_streamlit import audio_recorder
    from dashscope.audio.asr import Recognition
    from dashscope import MultiModalConversation
    from openai import OpenAI
    from pydub import AudioSegment
    from http import HTTPStatus
    VOICE_AVAILABLE = True
except ImportError:
    VOICE_AVAILABLE = False
    st.warning("⚠️ 语音功能需要安装额外依赖: pip install dashscope openai pydub audio-recorder-streamlit")

# 页面配置
st.set_page_config(
    page_title="法律知识图谱系统",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .question-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .answer-box {
        background-color: #e8f4fd;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 4px solid #1f77b4;
    }
    .stats-box {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# 语音配置
VOICE_OPTIONS = {
    "Cherry (女声)": "Cherry",
    "Zhiyu (标准女声)": "Zhiyu", 
    "Yunxi (男声)": "Yunxi",
}

LANGUAGE_OPTIONS = {
    "中文": "zh",
    "English": "en"
}

# 默认API配置
DEFAULT_API_KEY = "sk-4fc96a9cbf7249b8b145e2944e84807e"
DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

class VoiceProcessor:
    """语音处理器"""
    
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url
        self.client = OpenAI(base_url=base_url, api_key=api_key)
    
    def speech_to_text(self, audio_file, language: str = "zh") -> str:
        """语音转文字"""
        try:
            # 读取音频数据
            audio_bytes = audio_file.read()
            audio_file.seek(0)
            
            # 音频预处理
            audio_segment = AudioSegment.from_file(BytesIO(audio_bytes))
            audio_segment = audio_segment.set_frame_rate(16000)
            audio_segment = audio_segment.set_channels(1)
            
            # 导出为wav格式
            resampled_wav = BytesIO()
            audio_segment.export(resampled_wav, format="wav")
            resampled_wav.seek(0)
            
            wav_data = resampled_wav.getvalue()
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                tmp_file.write(wav_data)
                tmp_file_path = tmp_file.name
            
            # 语音识别
            recognizer = Recognition(
                model='paraformer-realtime-v1',
                format='wav',
                sample_rate=16000,
                language=language,
                callback=None
            )
            
            result = recognizer.call(tmp_file_path)
            
            if result.status_code == HTTPStatus.OK:
                sentences = result.get_sentence()
                if sentences:
                    text = " ".join([s['text'] for s in sentences])
                    # 清理临时文件
                    os.unlink(tmp_file_path)
                    return text
                else:
                    return "识别完成，但未提取到文本。"
            else:
                raise Exception(f"识别失败: {result.message}")
                
        except Exception as e:
            raise Exception(f"ASR 调用异常: {str(e)}")
    
    def text_to_speech(self, text: str, voice: str = "Zhiyu") -> bytes:
        """文字转语音"""
        try:
            response = MultiModalConversation.call(
                model="qwen3-tts-flash",
                api_key=self.api_key,
                text=text,
                voice=voice,
                language_type="Chinese",
                stream=False
            )
            
            if hasattr(response, 'output') and response.output:
                if hasattr(response.output, 'audio') and response.output.audio:
                    # 尝试多种方式获取音频数据
                    audio_data = None
                    
                    # 方式1：URL下载
                    if hasattr(response.output.audio, 'url'):
                        audio_url = response.output.audio.url
                        try:
                            audio_response = requests.get(audio_url)
                            audio_response.raise_for_status()
                            audio_data = audio_response.content
                        except Exception:
                            pass
                    
                    # 方式2：Base64解码
                    if not audio_data and hasattr(response.output.audio, 'data'):
                        try:
                            audio_data = base64.b64decode(response.output.audio.data)
                        except Exception:
                            pass
                    
                    if audio_data:
                        return audio_data
                    else:
                        raise Exception("无法获取音频数据")
                else:
                    raise Exception("audio属性为空")
            else:
                raise Exception("output属性为空")
                
        except Exception as e:
            raise Exception(f"TTS 调用失败: {str(e)}")

@st.cache_resource
def create_system():
    """创建系统实例（缓存）"""
    return LegalKnowledgeGraphSystem()

def display_system_status(system):
    """显示系统状态"""
    with st.expander("📊 系统状态", expanded=False):
        status = system.get_system_status()
        
        if status['status'] == 'not_initialized':
            st.error("❌ 系统未初始化")
            return False
        else:
            st.success("✅ 系统已初始化")
            
            # 显示统计信息
            stats = status.get('statistics', {})
            if 'rag_stats' in stats:
                rag_stats = stats['rag_stats']
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("总查询数", rag_stats.get('total_queries', 0))
                with col2:
                    st.metric("成功查询数", rag_stats.get('successful_queries', 0))
                with col3:
                    st.metric("知识图谱增强", rag_stats.get('kg_enhanced_queries', 0))
                with col4:
                    st.metric("平均响应时间", f"{rag_stats.get('avg_response_time', 0):.2f}s")
            
            # 显示LLM服务状态
            if 'llm_services' in stats:
                st.info(f"🤖 可用LLM服务: {', '.join(stats['llm_services'])}")
            
            # 显示嵌入器状态
            if hasattr(system, 'embedder') and system.embedder is not None:
                st.success("✅ 嵌入器已初始化")
                st.write(f"嵌入器类型: {type(system.embedder)}")
            else:
                st.error("❌ 嵌入器未初始化")
                st.write(f"系统属性: {[attr for attr in dir(system) if not attr.startswith('_')]}")
            
            return True

def display_demo_questions():
    """显示演示问题"""
    st.markdown("### 💡 演示问题")
    
    demo_questions = [
        "什么是故意伤害罪？",
        "盗窃罪的量刑标准是什么？",
        "交通肇事罪的构成要件有哪些？",
        "合同诈骗罪与普通诈骗罪的区别是什么？",
        "受贿罪的立案标准是什么？"
    ]
    
    cols = st.columns(2)
    for i, question in enumerate(demo_questions):
        with cols[i % 2]:
            if st.button(f"📝 {question}", key=f"demo_{i}"):
                st.session_state.user_question = question

def main():
    """主函数"""
    # 显示当前工作目录信息
    with st.expander("📁 项目路径信息", expanded=False):
        st.write(f"**项目根目录**: {PROJECT_ROOT}")
        st.write(f"**当前工作目录**: {Path.cwd()}")
        st.write(f"**数据目录**: {PROJECT_ROOT / 'data'}")
        st.write(f"**处理结果目录**: {PROJECT_ROOT / 'processed'}")
        
        # 检查关键目录是否存在
        data_dir = PROJECT_ROOT / "data"
        processed_dir = PROJECT_ROOT / "processed"
        separated_data_dir = PROJECT_ROOT / "processed" / "separated_vectors_chunks"
        
        col1, col2, col3 = st.columns(3)
        with col1:
            if data_dir.exists():
                st.success("✅ 数据目录存在")
            else:
                st.error("❌ 数据目录不存在")
        
        with col2:
            if processed_dir.exists():
                st.success("✅ 处理目录存在")
            else:
                st.warning("⚠️ 处理目录不存在")
        
        with col3:
            if separated_data_dir.exists():
                st.success("✅ 分离数据目录存在")
            else:
                st.warning("⚠️ 分离数据目录不存在")
    
    # 标题
    st.markdown('<h1 class="main-header">⚖️ 法律知识图谱系统</h1>', unsafe_allow_html=True)
    st.markdown("基于知识图谱和RAG技术的智能法律问答系统")
    
    # 侧边栏
    with st.sidebar:
        st.markdown("## 🔧 系统控制")
        
        # API配置
        st.markdown("### 🔑 API配置")
        api_key = st.text_input(
            "API Key", 
            value=DEFAULT_API_KEY,
            type="password",
            help="阿里云DashScope API密钥"
        )
        
        base_url = st.text_input(
            "Base URL",
            value=DEFAULT_BASE_URL,
            help="API基础URL"
        )
        
        # 语音配置
        if VOICE_AVAILABLE:
            st.markdown("### 🎤 语音配置")
            voice_label = st.selectbox("音色", list(VOICE_OPTIONS.keys()))
            voice = VOICE_OPTIONS[voice_label]
            
            language_label = st.selectbox("语言", list(LANGUAGE_OPTIONS.keys()))
            language = LANGUAGE_OPTIONS[language_label]
            
            # 初始化语音处理器
            if api_key and 'voice_processor' not in st.session_state:
                st.session_state.voice_processor = VoiceProcessor(api_key, base_url)
        
        # 初始化按钮
        if st.button("🚀 初始化系统", type="primary"):
            with st.spinner("正在初始化系统..."):
                try:
                    system = create_system()
                    asyncio.run(system.initialize())
                    st.session_state.system = system
                    st.success("系统初始化成功！")
                except Exception as e:
                    st.error(f"初始化失败: {e}")
        
        # 系统状态
        if 'system' in st.session_state:
            display_system_status(st.session_state.system)
        
        # 演示问题
        display_demo_questions()
    
    # 主界面
    if 'system' not in st.session_state:
        st.warning("⚠️ 请先在侧边栏初始化系统")
        return
    
    system = st.session_state.system
    
    # 检查系统状态
    if not display_system_status(system):
        return
    
    # 问答界面
    st.markdown("## 💬 智能问答")
    
    # 输入方式选择
    input_method = st.radio(
        "选择输入方式",
        ["文本输入", "语音输入", "文件上传"],
        horizontal=True
    )
    
    user_question = ""
    
    if input_method == "文本输入":
        # 文本输入
        user_question = st.text_area(
            "请输入您的法律问题：",
            value=st.session_state.get('user_question', ''),
            height=100,
            placeholder="例如：什么是故意伤害罪？"
        )
        
    elif input_method == "语音输入" and VOICE_AVAILABLE:
        # 语音输入
        st.write("点击下方按钮开始录音：")
        audio_bytes = audio_recorder()
        
        if audio_bytes:
            st.audio(audio_bytes, format="audio/wav")
            
            if st.button("🎤 识别语音", type="primary"):
                if 'voice_processor' in st.session_state:
                    with st.spinner("正在识别语音..."):
                        try:
                            audio_file = BytesIO(audio_bytes)
                            audio_file.name = "audio.wav"
                            user_question = st.session_state.voice_processor.speech_to_text(audio_file, language)
                            st.session_state.user_question = user_question
                            st.success(f"识别结果: {user_question}")
                        except Exception as e:
                            st.error(f"语音识别失败: {e}")
                else:
                    st.error("请先配置API Key")
        
        # 显示识别结果
        if st.session_state.get('user_question'):
            user_question = st.session_state.user_question
            st.info(f"识别的问题: {user_question}")
    
    elif input_method == "文件上传":
        # 文件上传
        uploaded_file = st.file_uploader(
            "上传音频文件",
            type=["wav", "mp3", "webm", "mpeg", "mpga"],
            help="支持wav, mp3, webm等格式"
        )
        
        if uploaded_file:
            st.audio(uploaded_file.getvalue(), format="audio/wav")
            
            if st.button("🎤 识别上传文件", type="primary"):
                if 'voice_processor' in st.session_state:
                    with st.spinner("正在识别语音..."):
                        try:
                            user_question = st.session_state.voice_processor.speech_to_text(uploaded_file, language)
                            st.session_state.user_question = user_question
                            st.success(f"识别结果: {user_question}")
                        except Exception as e:
                            st.error(f"语音识别失败: {e}")
                else:
                    st.error("请先配置API Key")
    
    # 高级选项
    with st.expander("⚙️ 高级选项"):
        col1, col2 = st.columns(2)
        with col1:
            enable_kg = st.checkbox("启用知识图谱增强", value=True)
        with col2:
            max_context = st.slider("最大上下文长度", 1000, 8000, 4000)
    
    # 提问按钮
    if st.button("🔍 提问", type="primary"):
        if user_question.strip():
            with st.spinner("正在思考中..."):
                try:
                    start_time = time.time()
                    result = asyncio.run(system.ask_question(user_question, enable_kg))
                    response_time = time.time() - start_time
                    
                    # 显示结果
                    st.markdown("### 📝 问题")
                    st.markdown(f'<div class="question-box">{user_question}</div>', unsafe_allow_html=True)
                    
                    st.markdown("### 💡 回答")
                    if result['success']:
                        st.markdown(f'<div class="answer-box">{result["answer"]}</div>', unsafe_allow_html=True)
                        
                        # 记录对话历史
                        conversation_record = {
                            'question': user_question,
                            'answer': result["answer"],
                            'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
                            'response_time': result.get('response_time', response_time),
                            'context_sources': result.get('context_sources', 0),
                            'kg_relations': result.get('kg_relations', 0)
                        }
                        st.session_state.conversation_history.append(conversation_record)
                        
                        # 语音回复
                        if VOICE_AVAILABLE and 'voice_processor' in st.session_state:
                            if st.button("🔊 生成语音回复"):
                                with st.spinner("生成语音中..."):
                                    try:
                                        audio_data = st.session_state.voice_processor.text_to_speech(result["answer"], voice)
                                        st.audio(audio_data, format="audio/wav")
                                        
                                        # 下载按钮
                                        st.download_button(
                                            label="📥 下载语音回复",
                                            data=audio_data,
                                            file_name=f"legal_answer_{int(time.time())}.wav",
                                            mime="audio/wav"
                                        )
                                    except Exception as e:
                                        st.error(f"语音生成失败: {e}")
                        
                        # 显示详细信息
                        with st.expander("📊 详细信息"):
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("响应时间", f"{result.get('response_time', response_time):.2f}s")
                            with col2:
                                st.metric("上下文来源", result.get('context_sources', 0))
                            with col3:
                                st.metric("知识图谱关系", result.get('kg_relations', 0))
                    else:
                        st.error(f"❌ 回答失败: {result.get('error', '未知错误')}")
                        
                except Exception as e:
                    st.error(f"❌ 处理问题时出错: {e}")
        else:
            st.warning("请输入问题")
    
    # 批量问答
    st.markdown("## 📚 批量问答")
    
    # 批量输入方式
    batch_input_method = st.radio(
        "批量输入方式",
        ["文本输入", "文件上传"],
        horizontal=True,
        key="batch_input_method"
    )
    
    batch_questions = ""
    
    if batch_input_method == "文本输入":
        batch_questions = st.text_area(
            "批量问题（每行一个问题）：",
            height=150,
            placeholder="什么是故意伤害罪？\n盗窃罪的量刑标准是什么？\n交通肇事罪的构成要件有哪些？"
        )
    else:
        # 文件上传
        batch_file = st.file_uploader(
            "上传问题文件",
            type=["txt", "csv"],
            help="支持txt和csv格式，每行一个问题"
        )
        
        if batch_file:
            if batch_file.type == "text/plain":
                batch_questions = batch_file.read().decode('utf-8')
            elif batch_file.type == "text/csv":
                import pandas as pd
                df = pd.read_csv(batch_file)
                if 'question' in df.columns:
                    batch_questions = '\n'.join(df['question'].tolist())
                else:
                    batch_questions = '\n'.join(df.iloc[:, 0].tolist())
            
            st.text_area("文件内容预览:", value=batch_questions, height=100, disabled=True)
    
    # 批量处理选项
    with st.expander("⚙️ 批量处理选项"):
        col1, col2 = st.columns(2)
        with col1:
            batch_enable_kg = st.checkbox("启用知识图谱增强", value=True, key="batch_kg")
        with col2:
            batch_parallel = st.checkbox("并行处理", value=False, help="可能消耗更多资源")
    
    if st.button("📋 批量处理", type="primary"):
        if batch_questions.strip():
            questions = [q.strip() for q in batch_questions.split('\n') if q.strip()]
            
            if questions:
                with st.spinner(f"正在处理 {len(questions)} 个问题..."):
                    try:
                        results = asyncio.run(system.batch_ask_questions(questions))
                        
                        st.markdown("### 📊 批量处理结果")
                        
                        # 统计信息
                        success_count = sum(1 for r in results if r['success'])
                        total_time = sum(r.get('response_time', 0) for r in results)
                        
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("总问题数", len(questions))
                        with col2:
                            st.metric("成功处理", success_count)
                        with col3:
                            st.metric("成功率", f"{success_count/len(questions)*100:.1f}%")
                        with col4:
                            st.metric("总耗时", f"{total_time:.2f}s")
                        
                        # 详细结果
                        for i, (question, result) in enumerate(zip(questions, results)):
                            with st.expander(f"问题 {i+1}: {question[:50]}...", expanded=False):
                                if result['success']:
                                    st.markdown(f"**回答:** {result['answer']}")
                                    st.markdown(f"**响应时间:** {result.get('response_time', 0):.2f}s")
                                    
                                    # 语音回复（如果启用）
                                    if VOICE_AVAILABLE and 'voice_processor' in st.session_state:
                                        if st.button(f"🔊 生成语音回复 {i+1}", key=f"voice_{i}"):
                                            with st.spinner("生成语音中..."):
                                                try:
                                                    audio_data = st.session_state.voice_processor.text_to_speech(result["answer"], voice)
                                                    st.audio(audio_data, format="audio/wav")
                                                except Exception as e:
                                                    st.error(f"语音生成失败: {e}")
                                else:
                                    st.error(f"处理失败: {result.get('error', '未知错误')}")
                        
                        # 导出结果
                        if st.button("📥 导出结果"):
                            import pandas as pd
                            export_data = []
                            for i, (question, result) in enumerate(zip(questions, results)):
                                export_data.append({
                                    '问题': question,
                                    '回答': result.get('answer', ''),
                                    '成功': result.get('success', False),
                                    '响应时间': result.get('response_time', 0),
                                    '错误信息': result.get('error', '')
                                })
                            
                            df = pd.DataFrame(export_data)
                            csv = df.to_csv(index=False, encoding='utf-8-sig')
                            
                            st.download_button(
                                label="📥 下载CSV文件",
                                data=csv,
                                file_name=f"legal_qa_results_{int(time.time())}.csv",
                                mime="text/csv"
                            )
                            
                    except Exception as e:
                        st.error(f"批量处理失败: {e}")
            else:
                st.warning("请输入至少一个问题")
        else:
            st.warning("请输入批量问题")

    # 纯向量化 vs 纯知识图谱 对比
    st.markdown("## ⚖️ 纯向量化 vs 纯知识图谱 对比")
    st.caption("对比实时向量化搜索与纯知识图谱搜索的效果差异")

    compare_query = st.text_input(
        "输入对比用问题：",
        value=st.session_state.get('user_question', ''),
        placeholder="例如：什么是盗窃罪？"
    )

    top_k_compare = st.slider("对比Top-K", 3, 20, 5)

    if st.button("🧪 执行对比"):
        if not compare_query.strip():
            st.warning("请输入问题再进行对比")
        else:
            with st.spinner("正在执行对比..."):
                try:
                    # 准备对比器
                    sys_obj = st.session_state.system
                    
                    # 检查系统是否已初始化
                    if not hasattr(sys_obj, 'rag_system') or sys_obj.rag_system is None:
                        st.error("RAG系统未初始化，请先完成系统初始化再试。")
                        return
                    
                    # 从RAG系统获取组件
                    rag_system = sys_obj.rag_system
                    if not hasattr(rag_system, 'knowledge_graph_builder') or rag_system.knowledge_graph_builder is None:
                        st.error("知识图谱构建器未初始化，请检查系统初始化。")
                        return
                    
                    # 获取嵌入器
                    if not hasattr(sys_obj, 'embedder') or sys_obj.embedder is None:
                        st.error("嵌入器未初始化，请检查系统初始化。")
                        st.info("💡 提示：请确保在侧边栏点击'🚀 初始化系统'按钮完成系统初始化")
                        
                        # 调试信息
                        with st.expander("🔍 调试信息"):
                            st.write(f"系统对象类型: {type(sys_obj)}")
                            st.write(f"系统属性: {dir(sys_obj)}")
                            st.write(f"是否有embedder属性: {hasattr(sys_obj, 'embedder')}")
                            if hasattr(sys_obj, 'embedder'):
                                st.write(f"embedder值: {sys_obj.embedder}")
                        return

                    # 检查分离的向量和chunks数据
                    separated_data_dir = PROJECT_ROOT / "processed" / "separated_vectors_chunks"
                    if separated_data_dir.exists():
                        st.success(f"找到分离的向量数据目录: {separated_data_dir}")
                        st.info("将使用预生成的分离向量和chunks数据进行对比")
                        
                        # 加载分离数据的统计信息
                        try:
                            import json
                            
                            # 加载全局统计
                            stats_file = separated_data_dir / "global_stats.json"
                            if stats_file.exists():
                                with open(stats_file, 'r', encoding='utf-8') as f:
                                    global_stats = json.load(f)
                                
                                st.success(f"加载了分离数据统计: {global_stats['total_files']} 个文件, {global_stats['total_chunks']} 个chunks")
                                
                                # 显示文件类型分布
                                st.info(f"文件类型分布: {global_stats['file_types']}")
                                st.info(f"Chunk类型分布: {global_stats['chunk_types']}")
                            else:
                                st.warning("未找到分离数据的统计文件")
                        except Exception as e:
                            st.error(f"加载分离数据统计失败: {e}")
                    else:
                        st.warning("未找到分离的向量数据目录，将使用示例数据")

                    comparator = EnhancedKGVectorizationComparator(
                        embedder=sys_obj.embedder,
                        kg_builder=rag_system.knowledge_graph_builder,
                        data_files=[],  # 不需要原始文件，使用预生成的chunks
                        use_generated_data=True  # 优先使用预生成的分离向量数据
                    )

                    result = comparator.compare(compare_query, top_k=top_k_compare)

                    # 显示调试信息
                    with st.expander("🔍 搜索调试信息", expanded=False):
                        st.write(f"查询: {compare_query}")
                        st.write(f"当前工作目录: {Path.cwd()}")
                        st.write(f"数据目录: {separated_data_dir if separated_data_dir.exists() else '未找到'}")
                        
                        # 显示分离数据统计
                        if separated_data_dir.exists():
                            try:
                                stats_file = separated_data_dir / "global_stats.json"
                                if stats_file.exists():
                                    with open(stats_file, 'r', encoding='utf-8') as f:
                                        stats = json.load(f)
                                    st.write(f"总文件数: {stats.get('total_files', 0)}")
                                    st.write(f"总chunks数: {stats.get('total_chunks', 0)}")
                                    st.write(f"文件类型分布: {stats.get('file_types', {})}")
                                    st.write(f"Chunk类型分布: {stats.get('chunk_types', {})}")
                            except Exception as e:
                                st.write(f"加载统计信息失败: {e}")
                        
                        st.write(f"向量化结果数: {result['summary']['vector_only']['num_results']}")
                        st.write(f"知识图谱结果数: {result['summary']['kg_only']['num_results']}")

                    st.markdown("### 📊 对比结果概览")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("实时向量化结果数", result['summary']['vector_only']['num_results'])
                        st.metric("实时向量化耗时(s)", result['summary']['vector_only']['time_sec'])
                        st.metric("处理文件数", result['summary']['vector_only']['files_processed'])
                    with col2:
                        st.metric("纯知识图谱结果数", result['summary']['kg_only']['num_results'])
                        st.metric("纯知识图谱耗时(s)", result['summary']['kg_only']['time_sec'])
                    with col3:
                        st.metric("总耗时(s)", result['summary']['total_time_sec'])
                        st.metric("对比类型", "实时向量化 vs 纯知识图谱")

                    # 样例展示
                    st.markdown("### 🔎 实时向量化搜索样例")
                    vector_samples = result['samples']['vector_only']
                    if vector_samples:
                        for i, s in enumerate(vector_samples, 1):
                            with st.expander(f"实时向量化样例 {i}"):
                                st.write(f"**内容**: {s.get('text', '') or '（无内容）'}")
                                if s.get('score') is not None:
                                    st.write(f"**相似度分数**: {s.get('score'):.4f}")
                                st.write(f"**来源文件**: {s.get('file', 'unknown')}")
                                st.write(f"**搜索方式**: 实时向量化")
                    else:
                        st.info("实时向量化搜索未召回样例")

                    st.markdown("### 🔎 纯知识图谱搜索样例")
                    kg_samples = result['samples']['kg_only']
                    if kg_samples:
                        for i, s in enumerate(kg_samples, 1):
                            with st.expander(f"知识图谱样例 {i}"):
                                st.write(f"**内容**: {s.get('text', '') or '（无内容）'}")
                                if s.get('score') is not None:
                                    st.write(f"**关系分数**: {s.get('score'):.4f}")
                                st.write(f"**实体类型**: {s.get('entity_type', 'unknown')}")
                                st.write(f"**关系类型**: {s.get('relation_type', 'unknown')}")
                                st.write(f"**搜索方式**: 纯知识图谱")
                    else:
                        st.info("纯知识图谱搜索未召回样例")

                except Exception as e:
                    st.error(f"对比失败：{e}")
    
    # 对话历史
    st.markdown("## 💬 对话历史")
    
    # 初始化对话历史
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []
    
    # 显示对话历史
    if st.session_state.conversation_history:
        for i, conv in enumerate(st.session_state.conversation_history):
            with st.expander(f"对话 {i+1}: {conv['question'][:50]}...", expanded=False):
                st.markdown(f"**问题:** {conv['question']}")
                st.markdown(f"**回答:** {conv['answer']}")
                st.markdown(f"**时间:** {conv['timestamp']}")
                st.markdown(f"**响应时间:** {conv.get('response_time', 0):.2f}s")
                
                # 语音回复
                if VOICE_AVAILABLE and 'voice_processor' in st.session_state:
                    if st.button(f"🔊 播放语音 {i+1}", key=f"play_voice_{i}"):
                        with st.spinner("生成语音中..."):
                            try:
                                audio_data = st.session_state.voice_processor.text_to_speech(conv['answer'], voice)
                                st.audio(audio_data, format="audio/wav")
                            except Exception as e:
                                st.error(f"语音生成失败: {e}")
    else:
        st.info("暂无对话历史")
    
    # 对话管理
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🗑️ 清空历史"):
            st.session_state.conversation_history = []
            st.rerun()
    
    with col2:
        if st.button("📥 导出历史"):
            if st.session_state.conversation_history:
                import pandas as pd
                df = pd.DataFrame(st.session_state.conversation_history)
                csv = df.to_csv(index=False, encoding='utf-8')
                
                st.download_button(
                    label="📥 下载对话历史",
                    data=csv,
                    file_name=f"conversation_history_{int(time.time())}.csv",
                    mime="text/csv"
                )
            else:
                st.warning("暂无对话历史")
    
    with col3:
        if st.button("📊 历史统计"):
            if st.session_state.conversation_history:
                total_questions = len(st.session_state.conversation_history)
                avg_response_time = sum(conv.get('response_time', 0) for conv in st.session_state.conversation_history) / total_questions
                
                st.metric("总对话数", total_questions)
                st.metric("平均响应时间", f"{avg_response_time:.2f}s")
            else:
                st.info("暂无统计数据")
    
    # 系统信息
    st.markdown("## ℹ️ 系统信息")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🏗️ 系统架构")
        st.markdown("""
        - **数据层**: 法律条文、案例数据
        - **处理层**: NER实体识别、向量化
        - **图谱层**: Neo4j知识图谱
        - **搜索层**: 多路召回融合
        - **生成层**: 大模型RAG
        - **语音层**: ASR + TTS语音处理
        """)
    
    with col2:
        st.markdown("### 🔧 技术栈")
        st.markdown("""
        - **嵌入模型**: Lawformer
        - **图数据库**: Neo4j
        - **搜索引擎**: BM25 + 向量搜索
        - **大模型**: 多服务商支持
        - **语音处理**: DashScope ASR/TTS
        - **框架**: Streamlit + FastAPI
        """)
    
    # 功能特性
    st.markdown("### ✨ 功能特性")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **🎤 语音交互**
        - 实时语音识别
        - 高质量语音合成
        - 多音色选择
        - 文件上传支持
        """)
    
    with col2:
        st.markdown("""
        **⚖️ 法律问答**
        - 智能法律搜索
        - 知识图谱增强
        - 多路召回融合
        - 专业法律回答
        """)
    
    with col3:
        st.markdown("""
        **📊 批量处理**
        - 批量问题处理
        - 结果统计分析
        - 数据导出功能
        - 对话历史管理
        """)

if __name__ == "__main__":
    main()


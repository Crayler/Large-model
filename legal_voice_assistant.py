#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
法律语音问答系统
基于知识图谱的智能法律助手
"""

import streamlit as st
import dashscope
import os
import requests
import io
import base64
import json
import tempfile
import logging
import sys
from pathlib import Path
from io import BytesIO
from audio_recorder_streamlit import audio_recorder
from openai import OpenAI
from dashscope.audio.asr import Recognition
from http import HTTPStatus
from pydub import AudioSegment
from typing import Generator, Optional, Dict, Any, List
import time
import asyncio

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入法律系统组件
from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
from src.embeddings.lawformer_embedder import LawformerEmbedder
from src.search.vector_search_engine import VectorSearchEngine
from src.search.hybrid_search_engine import HybridSearchEngine
from src.llm.llm_client import LLMClient
from config.settings import config

# 设置页面配置
st.set_page_config(
    page_title="法律语音问答系统",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 常量定义
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25MB
DEFAULT_API_KEY = "sk-4fc96a9cbf7249b8b145e2944e84807e"
DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

# 音色配置
VOICE_OPTIONS = {
    "Cherry (女声)": "Cherry",
    "Zhiyu (标准女声)": "Zhiyu", 
    "Yunxi (男声)": "Yunxi",
}

# 语言配置
LANGUAGE_OPTIONS = {
    "中文": "zh",
    "English": "en"
}

# 模型配置
MODEL_OPTIONS = {
    "Qwen-Plus": "qwen-plus",
    "Qwen-Max": "qwen-max", 
    "Qwen-Turbo": "qwen-turbo",
}

# 法律领域配置
LEGAL_DOMAINS = {
    "刑法": "criminal",
    "民法": "civil", 
    "商法": "commercial",
    "行政法": "administrative",
    "劳动法": "labor",
    "知识产权": "intellectual_property"
}

class LegalVoiceAgent:
    """法律语音问答助手"""
    
    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL):
        self.api_key = api_key
        self.base_url = base_url
        self.client = self._get_openai_client()
        self.conversation_history = []
        
        # 初始化法律系统组件
        self.kg_builder = None
        self.vector_engine = None
        self.hybrid_engine = None
        self.llm_client = None
        self.initialized = False
        
    def _get_openai_client(self):
        """获取OpenAI客户端"""
        return OpenAI(base_url=self.base_url, api_key=self.api_key)
    
    async def initialize_legal_system(self):
        """初始化法律系统"""
        try:
            # 初始化知识图谱构建器
            self.kg_builder = KnowledgeGraphBuilder(
                config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
                config=config
            )
            
            # 初始化向量搜索引擎
            embedder = LawformerEmbedder(config.MODEL_NAME)
            self.vector_engine = VectorSearchEngine(embedder)
            
            # 加载向量数据
            vector_file = "processed/vectors/criminal_articles_vectors.pkl"
            if Path(vector_file).exists():
                self.vector_engine.load_vectors(vector_file)
            
            # 初始化混合搜索引擎
            self.hybrid_engine = HybridSearchEngine(self.vector_engine, self.kg_builder)
            if self.vector_engine.loaded:
                self.hybrid_engine.build_bm25_index(self.vector_engine.vectors_data['texts'])
            
            # 初始化LLM客户端
            self.llm_client = LLMClient(config)
            
            self.initialized = True
            return True
            
        except Exception as e:
            st.error(f"法律系统初始化失败: {e}")
            return False
    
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
    
    def text_to_speech(self, text: str, voice: str = "Zhiyu", speed: float = 1.0) -> bytes:
        """文字转语音"""
        try:
            response = dashscope.MultiModalConversation.call(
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
    
    async def legal_search(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """法律知识搜索"""
        if not self.initialized:
            return {"error": "法律系统未初始化"}
        
        try:
            # 1. 向量搜索
            vector_results = self.vector_engine.search(query, top_k, include_content=True)
            
            # 2. 知识图谱搜索
            kg_expansion = self.kg_builder.expand_query_with_relations(query)
            
            # 3. 混合搜索
            hybrid_results = self.hybrid_engine.hybrid_search(query, top_k, include_content=True)
            
            return {
                "vector_results": vector_results,
                "kg_expansion": kg_expansion,
                "hybrid_results": hybrid_results,
                "success": True
            }
            
        except Exception as e:
            return {"error": f"法律搜索失败: {e}", "success": False}
    
    async def generate_legal_response(self, user_input: str, model: str = "qwen-plus") -> str:
        """生成法律回答"""
        if not self.initialized:
            return "法律系统未初始化，无法提供专业回答。"
        
        try:
            # 搜索相关法律知识
            search_results = await self.legal_search(user_input)
            
            if not search_results.get("success", False):
                return f"搜索法律知识时出错: {search_results.get('error', '未知错误')}"
            
            # 构建上下文
            context_parts = []
            
            # 添加向量搜索结果
            vector_results = search_results.get("vector_results", [])
            if vector_results:
                context_parts.append("相关法律条文:")
                for i, result in enumerate(vector_results[:3], 1):
                    context_parts.append(f"{i}. {result.get('content', result.get('text', ''))}")
            
            # 添加知识图谱结果
            kg_expansion = search_results.get("kg_expansion", {})
            if kg_expansion.get("expansion_successful", False):
                detected_entities = kg_expansion.get("detected_entities", {})
                if any(detected_entities.values()):
                    context_parts.append("\n相关知识图谱信息:")
                    for entity_type, entities in detected_entities.items():
                        if entities:
                            context_parts.append(f"- {entity_type}: {', '.join(entities)}")
            
            # 构建增强提示
            context = "\n".join(context_parts) if context_parts else "未找到相关法律信息"
            
            system_prompt = f"""你是一位专业的法律顾问，请基于以下法律知识回答用户的问题：

{context}

请提供准确、专业的法律建议，并说明相关法律依据。如果涉及具体案件，请提醒用户咨询专业律师。"""

            # 调用大模型
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input}
                ],
                max_tokens=1024,
                temperature=0.3
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"生成法律回答时出错: {e}"
    
    def process_legal_voice_input(self, audio_file, language: str, model: str, 
                                voice: str, legal_domain: str) -> Dict[str, Any]:
        """处理法律语音输入"""
        result = {
            "success": False,
            "user_text": "",
            "assistant_text": "",
            "audio_data": None,
            "search_results": None,
            "error": None
        }
        
        try:
            # 1. 语音转文字
            user_text = self.speech_to_text(audio_file, language)
            result["user_text"] = user_text
            
            # 2. 法律知识搜索
            if self.initialized:
                search_results = asyncio.run(self.legal_search(user_text))
                result["search_results"] = search_results
            
            # 3. 生成法律回答
            assistant_text = asyncio.run(self.generate_legal_response(user_text, model))
            result["assistant_text"] = assistant_text
            
            # 4. 文字转语音
            audio_data = self.text_to_speech(assistant_text, voice)
            result["audio_data"] = audio_data
            
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result

def main():
    """主函数"""
    st.title("⚖️ 法律语音问答系统")
    st.caption("基于知识图谱的智能法律助手 - 支持语音交互")
    
    # 侧边栏配置
    with st.sidebar:
        st.header("⚙️ 系统配置")
        
        # API配置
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
        
        # 法律系统初始化
        st.subheader("🏛️ 法律系统")
        if st.button("🚀 初始化法律系统"):
            with st.spinner("正在初始化法律系统..."):
                if 'agent' in st.session_state:
                    success = asyncio.run(st.session_state.agent.initialize_legal_system())
                    if success:
                        st.success("✅ 法律系统初始化成功！")
                    else:
                        st.error("❌ 法律系统初始化失败")
                else:
                    st.error("请先配置API Key")
        
        # 显示系统状态
        if 'agent' in st.session_state and st.session_state.agent.initialized:
            st.success("✅ 法律系统已就绪")
        else:
            st.warning("⚠️ 法律系统未初始化")
        
        # 模型配置
        st.subheader("🤖 模型配置")
        model = st.selectbox("大模型", list(MODEL_OPTIONS.keys()), index=0)
        model_value = MODEL_OPTIONS[model]
        
        # 语音配置
        st.subheader("🎵 语音配置")
        voice_label = st.selectbox("音色", list(VOICE_OPTIONS.keys()))
        voice = VOICE_OPTIONS[voice_label]
        
        language_label = st.selectbox("语言", list(LANGUAGE_OPTIONS.keys()))
        language = LANGUAGE_OPTIONS[language_label]
        
        # 法律领域
        st.subheader("⚖️ 法律领域")
        legal_domain = st.selectbox("选择法律领域", list(LEGAL_DOMAINS.keys()))
        
        # 对话历史管理
        st.subheader("📝 对话管理")
        if st.button("清空对话历史"):
            if 'agent' in st.session_state:
                st.session_state.agent.conversation_history = []
            st.rerun()
    
    # 初始化Agent
    if api_key:
        if 'agent' not in st.session_state or st.session_state.get('api_key') != api_key:
            st.session_state.agent = LegalVoiceAgent(api_key, base_url)
            st.session_state.api_key = api_key
        agent = st.session_state.agent
    else:
        st.error("请输入API Key")
        st.stop()
    
    # 主界面
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("🎤 语音法律咨询")
        
        # 输入方式选择
        input_method = st.radio(
            "选择输入方式",
            ["录音", "上传文件"],
            horizontal=True
        )
        
        audio_file = None
        
        if input_method == "录音":
            st.write("点击下方按钮开始录音：")
            audio_bytes = audio_recorder()
            if audio_bytes:
                st.audio(audio_bytes, format="audio/wav")
                audio_file = BytesIO(audio_bytes)
                audio_file.name = "audio.wav"
        else:
            st.write("上传音频文件：")
            uploaded_file = st.file_uploader(
                "选择音频文件",
                type=["wav", "mp3", "webm", "mpeg", "mpga"],
                help="最大25MB"
            )
            if uploaded_file:
                if uploaded_file.size > MAX_FILE_SIZE:
                    st.error("文件过大，请上传小于25MB的文件")
                else:
                    st.audio(uploaded_file.getvalue(), format="audio/wav")
                    audio_file = uploaded_file
        
        # 处理按钮
        if st.button("⚖️ 开始法律咨询", type="primary") and audio_file:
            if not agent.initialized:
                st.error("请先初始化法律系统")
            else:
                with st.spinner("正在处理法律咨询..."):
                    result = agent.process_legal_voice_input(
                        audio_file, language, model_value, voice, legal_domain
                    )
                    
                    if result["success"]:
                        st.success("✅ 法律咨询完成！")
                        
                        # 显示用户输入
                        st.subheader("👤 用户咨询：")
                        st.write(result["user_text"])
                        
                        # 显示法律回答
                        st.subheader("⚖️ 法律顾问回复：")
                        st.write(result["assistant_text"])
                        
                        # 显示搜索结果
                        if result["search_results"]:
                            st.subheader("🔍 相关法律知识：")
                            search_results = result["search_results"]
                            
                            if search_results.get("vector_results"):
                                st.write("**相关法律条文：**")
                                for i, res in enumerate(search_results["vector_results"][:3], 1):
                                    st.write(f"{i}. {res.get('content', res.get('text', ''))[:200]}...")
                            
                            if search_results.get("kg_expansion", {}).get("expansion_successful"):
                                st.write("**相关知识图谱：**")
                                kg_expansion = search_results["kg_expansion"]
                                detected_entities = kg_expansion.get("detected_entities", {})
                                for entity_type, entities in detected_entities.items():
                                    if entities:
                                        st.write(f"- {entity_type}: {', '.join(entities)}")
                        
                        # 播放语音回复
                        st.subheader("🔊 语音回复：")
                        st.audio(result["audio_data"], format="audio/wav")
                        
                        # 下载按钮
                        st.download_button(
                            label="📥 下载语音回复",
                            data=result["audio_data"],
                            file_name=f"legal_consultation_{int(time.time())}.wav",
                            mime="audio/wav"
                        )
                    else:
                        st.error(f"❌ 法律咨询失败：{result['error']}")
    
    with col2:
        st.subheader("💬 对话历史")
        
        if agent.conversation_history:
            for i, msg in enumerate(agent.conversation_history):
                if msg["role"] == "user":
                    with st.chat_message("user"):
                        st.write(msg["content"])
                else:
                    with st.chat_message("assistant"):
                        st.write(msg["content"])
        else:
            st.info("暂无对话历史")
    
    # 文本输入模式
    st.subheader("✍️ 文本法律咨询")
    text_input = st.text_area("直接输入法律问题：", height=100)
    
    if st.button("⚖️ 发送法律问题") and text_input:
        if not agent.initialized:
            st.error("请先初始化法律系统")
        else:
            with st.spinner("正在处理法律问题..."):
                try:
                    # 法律知识搜索
                    search_results = asyncio.run(agent.legal_search(text_input))
                    
                    # 生成法律回答
                    assistant_text = asyncio.run(agent.generate_legal_response(text_input, model_value))
                    
                    # 显示对话
                    with st.chat_message("user"):
                        st.write(text_input)
                    with st.chat_message("assistant"):
                        st.write(assistant_text)
                    
                    # 显示搜索结果
                    if search_results.get("success"):
                        st.subheader("🔍 相关法律知识：")
                        if search_results.get("vector_results"):
                            st.write("**相关法律条文：**")
                            for i, res in enumerate(search_results["vector_results"][:3], 1):
                                st.write(f"{i}. {res.get('content', res.get('text', ''))[:200]}...")
                    
                    # 生成语音
                    if st.button("🔊 生成语音回复"):
                        with st.spinner("生成语音中..."):
                            try:
                                audio_data = agent.text_to_speech(assistant_text, voice)
                                st.audio(audio_data, format="audio/wav")
                                
                                st.download_button(
                                    label="📥 下载语音",
                                    data=audio_data,
                                    file_name=f"legal_consultation_{int(time.time())}.wav",
                                    mime="audio/wav"
                                )
                            except Exception as e:
                                st.error(f"语音生成失败：{e}")
                                
                except Exception as e:
                    st.error(f"法律咨询失败：{e}")
    
    # 系统信息
    st.subheader("ℹ️ 系统信息")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("法律系统状态", "已就绪" if agent.initialized else "未初始化")
    
    with col2:
        st.metric("知识图谱", "已连接" if agent.kg_builder else "未连接")
    
    with col3:
        st.metric("向量搜索", "已加载" if agent.vector_engine and agent.vector_engine.loaded else "未加载")

if __name__ == "__main__":
    main()



#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试NER提取问题
"""

import logging
from pathlib import Path

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def debug_data_structure():
    """调试数据结构"""
    logger.info("=" * 60)
    logger.info("调试数据结构")
    logger.info("=" * 60)
    
    # 检查data目录
    data_path = Path("data")
    if not data_path.exists():
        logger.error("data目录不存在")
        return False
    
    logger.info(f"data目录存在: {data_path.absolute()}")
    
    # 检查laws目录
    laws_dir = data_path / "laws"
    if laws_dir.exists():
        logger.info(f"laws目录存在: {laws_dir}")
        
        # 查找所有md文件
        md_files = list(laws_dir.rglob("*.md"))
        logger.info(f"找到 {len(md_files)} 个md文件")
        
        for md_file in md_files:
            logger.info(f"  - {md_file}")
            try:
                size = md_file.stat().st_size
                logger.info(f"    大小: {size} 字节")
            except Exception as e:
                logger.error(f"    读取失败: {e}")
    else:
        logger.error("laws目录不存在")
        return False
    
    # 检查cases目录
    cases_dir = data_path / "cases"
    if cases_dir.exists():
        logger.info(f"cases目录存在: {cases_dir}")
        
        # 检查crime.txt
        crime_file = cases_dir / "crime.txt"
        if crime_file.exists():
            logger.info(f"crime.txt存在: {crime_file}")
            try:
                with open(crime_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    logger.info(f"crime.txt行数: {len(lines)}")
                    if lines:
                        logger.info(f"前3行: {[line.strip() for line in lines[:3]]}")
            except Exception as e:
                logger.error(f"读取crime.txt失败: {e}")
        
        # 检查legal_cases.json
        cases_file = cases_dir / "legal_cases.json"
        if cases_file.exists():
            logger.info(f"legal_cases.json存在: {cases_file}")
            try:
                with open(cases_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    logger.info(f"legal_cases.json行数: {len(lines)}")
                    if lines:
                        logger.info(f"第一行: {lines[0][:200]}...")
            except Exception as e:
                logger.error(f"读取legal_cases.json失败: {e}")
    else:
        logger.error("cases目录不存在")
        return False
    
    return True

def test_ner_extraction():
    """测试NER提取"""
    logger.info("=" * 60)
    logger.info("测试NER提取")
    logger.info("=" * 60)
    
    try:
        from ner_legal_kg_builder import LegalNER
        
        ner = LegalNER()
        
        # 测试单个文件
        xingfa_file = Path("data/laws/categories/刑法/刑法.md")
        if xingfa_file.exists():
            logger.info(f"测试文件: {xingfa_file}")
            
            with open(xingfa_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            logger.info(f"文件内容长度: {len(content)} 字符")
            logger.info(f"前200字符: {repr(content[:200])}")
            
            # 测试章节提取
            chapters = ner._extract_chapters(content, str(xingfa_file))
            logger.info(f"提取到 {len(chapters)} 个章节")
            if chapters:
                for i, ch in enumerate(chapters[:3]):
                    logger.info(f"  章节{i+1}: {ch.text} - {ch.chapter_title}")
            
            # 测试法条提取
            articles = ner._extract_articles(content, chapters, str(xingfa_file))
            logger.info(f"提取到 {len(articles)} 个法条")
            if articles:
                for i, art in enumerate(articles[:3]):
                    logger.info(f"  法条{i+1}: {art.title} - {art.article_number}")
                    logger.info(f"    内容: {art.content[:100]}...")
            
            # 测试罪名提取
            crimes = ner._extract_crimes(content, str(xingfa_file))
            logger.info(f"提取到 {len(crimes)} 个罪名")
            if crimes:
                for i, crime in enumerate(crimes[:5]):
                    logger.info(f"  罪名{i+1}: {crime.crime_name}")
        
        # 测试cases处理
        crime_file = Path("data/cases/crime.txt")
        if crime_file.exists():
            logger.info(f"测试crime.txt: {crime_file}")
            crimes = ner._process_crime_txt(crime_file)
            logger.info(f"从crime.txt提取到 {len(crimes)} 个罪名")
            if crimes:
                for i, crime in enumerate(crimes[:5]):
                    logger.info(f"  罪名{i+1}: {crime.crime_name}")
        
        # 测试案例处理
        cases_file = Path("data/cases/legal_cases.json")
        if cases_file.exists():
            logger.info(f"测试legal_cases.json: {cases_file}")
            cases = ner._process_legal_cases_json(cases_file)
            logger.info(f"从legal_cases.json提取到 {len(cases)} 个案例")
            if cases:
                for i, case in enumerate(cases[:3]):
                    logger.info(f"  案例{i+1}: {case.case_id} - {case.accusations}")
        
        logger.info("✅ NER提取测试完成")
        return True
        
    except Exception as e:
        logger.error(f"❌ NER提取测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_full_extraction():
    """测试完整提取"""
    logger.info("=" * 60)
    logger.info("测试完整提取")
    logger.info("=" * 60)
    
    try:
        from ner_legal_kg_builder import LegalNER
        
        ner = LegalNER()
        
        # 完整提取
        parsed_data = ner.extract_entities_from_data("data")
        
        # 显示结果
        stats = parsed_data['statistics']
        logger.info("提取统计:")
        logger.info(f"  处理文件数: {stats['total_files_processed']}")
        logger.info(f"  章节数量: {stats['total_chapters']}")
        logger.info(f"  法条数量: {stats['total_articles']}")
        logger.info(f"  罪名数量: {stats['total_crimes']}")
        logger.info(f"  案例数量: {stats['total_cases']}")
        logger.info(f"  关系数量: {stats['total_relations']}")
        logger.info(f"  处理错误: {len(stats['processing_errors'])}")
        
        if stats['processing_errors']:
            logger.warning("处理错误:")
            for error in stats['processing_errors'][:5]:
                logger.warning(f"  - {error}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 完整提取测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    logger.info("开始调试NER提取问题...")
    
    # 1. 调试数据结构
    if not debug_data_structure():
        logger.error("数据结构检查失败")
        return
    
    # 2. 测试NER提取
    if not test_ner_extraction():
        logger.error("NER提取测试失败")
        return
    
    # 3. 测试完整提取
    if not test_full_extraction():
        logger.error("完整提取测试失败")
        return
    
    logger.info("🎉 所有测试通过！")

if __name__ == "__main__":
    main()

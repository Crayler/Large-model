#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基于NER的法律知识图谱构建器
从data目录的原始文件中通过NER提取实体，构建图数据库并导入Neo4j
"""

import re
import json
import logging
import pickle
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict
try:
    import jieba
    import jieba.posseg as pseg
    JIEBA_AVAILABLE = True
except ImportError:
    JIEBA_AVAILABLE = False
    print("WARNING: jieba未安装，将使用简化分词，请运行: pip install jieba")
from datetime import datetime

# Neo4j相关导入
try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    print("WARNING: Neo4j驱动未安装，请运行: pip install neo4j")

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class LegalEntity:
    """法律实体基类"""
    text: str
    start_pos: int
    end_pos: int
    entity_type: str
    confidence: float = 1.0
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class Article:
    """法条实体"""
    text: str
    start_pos: int
    end_pos: int
    entity_type: str = "ARTICLE"
    confidence: float = 1.0
    metadata: Optional[Dict[str, Any]] = None
    article_number: str = ""
    title: str = ""
    content: str = ""
    chapter: str = ""
    section: str = ""
    source_file: str = ""

@dataclass
class Crime:
    """罪名实体"""
    text: str
    start_pos: int
    end_pos: int
    entity_type: str = "CRIME"
    confidence: float = 1.0
    metadata: Optional[Dict[str, Any]] = None
    crime_name: str = ""
    crime_type: str = ""
    severity: str = ""
    source_file: str = ""

@dataclass
class Chapter:
    """章节实体"""
    text: str
    start_pos: int
    end_pos: int
    entity_type: str = "CHAPTER"
    confidence: float = 1.0
    metadata: Optional[Dict[str, Any]] = None
    chapter_number: str = ""
    chapter_title: str = ""
    level: int = 1  # 1=编, 2=章, 3=节, 4=目
    source_file: str = ""

@dataclass
class LegalCase:
    """案例实体"""
    text: str
    start_pos: int
    end_pos: int
    entity_type: str = "CASE"
    confidence: float = 1.0
    metadata: Optional[Dict[str, Any]] = None
    case_id: str = ""
    fact: str = ""
    accusations: List[str] = None
    relevant_articles: List[int] = None
    criminals: List[str] = None
    sentence_info: Dict[str, Any] = None
    source_file: str = ""

    def __post_init__(self):
        if self.accusations is None:
            self.accusations = []
        if self.relevant_articles is None:
            self.relevant_articles = []
        if self.criminals is None:
            self.criminals = []
        if self.sentence_info is None:
            self.sentence_info = {}

@dataclass
class LegalRelation:
    """法律实体关系"""
    source: str
    target: str
    relation_type: str
    confidence: float
    context: str = ""
    source_file: str = ""

class LegalNER:
    """法律实体识别器"""

    def __init__(self):
        # 法条识别模式
        self.article_patterns = [
            r'第[一二三四五六七八九十百千万\d]+条',  # 第X条
            r'第\d+条',  # 第123条
            r'第[一二三四五六七八九十百千万]+条',  # 第X条（中文数字）
        ]

        # 章节识别模式
        self.chapter_patterns = [
            r'第[一二三四五六七八九十百千万\d]+[编章节目]',  # 第X编/章/节/目
            r'第\d+[编章节目]',  # 第123章
            r'第[一二三四五六七八九十百千万]+[编章节目]',  # 第X章（中文数字）
        ]

        # 罪名识别模式
        self.crime_patterns = [
            r'[\u4e00-\u9fff]{2,8}罪',  # XX罪
            r'[\u4e00-\u9fff]{2,8}犯罪',  # XX犯罪
            r'[\u4e00-\u9fff]{2,8}行为',  # XX行为
        ]

        # 常见罪名词典
        self.crime_dict = {
            '盗窃', '抢劫', '诈骗', '故意伤害', '故意杀人', '交通肇事', '危险驾驶',
            '寻衅滋事', '聚众斗殴', '受贿', '贪污', '行贿', '非法经营', '合同诈骗',
            '滥用职权', '玩忽职守', '徇私舞弊', '挪用公款', '职务侵占', '敲诈勒索',
            '绑架', '强奸', '猥亵', '拐卖', '非法拘禁', '妨害公务', '扰乱公共秩序',
            '毒品犯罪', '走私', '洗钱', '逃税', '虚开增值税发票', '信用卡诈骗',
            '保险诈骗', '贷款诈骗', '票据诈骗', '金融凭证诈骗', '信用证诈骗',
            '妨害公务', '寻衅滋事', '盗窃、侮辱尸体', '危险物品肇事', '非法采矿',
            '组织、强迫、引诱、容留、介绍卖淫', '开设赌场', '聚众斗殴', '绑架',
            '非法持有毒品', '销售假冒注册商标的商品', '容留他人吸毒', '假冒注册商标',
            '交通肇事', '破坏电力设备', '组织卖淫', '合同诈骗', '走私武器、弹药',
            '抢劫', '非法处置查封、扣押、冻结的财产'
        }

        # 初始化jieba分词
        if JIEBA_AVAILABLE:
            try:
                jieba.initialize()
            except:
                logger.warning("jieba初始化失败，将使用简化分词")
        else:
            logger.warning("jieba不可用，将使用简化分词")

        # 统计信息
        self.stats = {
            'total_files_processed': 0,
            'total_chapters': 0,
            'total_articles': 0,
            'total_crimes': 0,
            'total_cases': 0,
            'total_relations': 0,
            'processing_errors': []
        }

    def extract_entities_from_data(self, data_dir: str = "data") -> Dict[str, Any]:
        """从data目录提取所有实体"""
        logger.info("开始从data目录提取法律实体...")

        data_path = Path(data_dir)
        if not data_path.exists():
            logger.error(f"data目录不存在: {data_path}")
            return self._empty_result()

        logger.info(f"data目录存在: {data_path.absolute()}")

        all_entities = {
            'chapters': [],
            'articles': [],
            'crimes': [],
            'cases': [],
            'relations': [],
            'statistics': self.stats
        }

        # 处理laws目录
        laws_dir = data_path / "laws"
        if laws_dir.exists():
            logger.info(f"处理laws目录: {laws_dir}")
            laws_data = self._process_laws_directory(laws_dir)
            all_entities['chapters'].extend(laws_data['chapters'])
            all_entities['articles'].extend(laws_data['articles'])
            all_entities['crimes'].extend(laws_data['crimes'])
            all_entities['relations'].extend(laws_data['relations'])
        else:
            logger.warning(f"laws目录不存在: {laws_dir}")

        # 处理cases目录
        cases_dir = data_path / "cases"
        if cases_dir.exists():
            logger.info(f"处理cases目录: {cases_dir}")
            cases_data = self._process_cases_directory(cases_dir)
            all_entities['crimes'].extend(cases_data['crimes'])
            all_entities['cases'].extend(cases_data['cases'])
            all_entities['relations'].extend(cases_data['relations'])
        else:
            logger.warning(f"cases目录不存在: {cases_dir}")

        # 去重和合并
        all_entities = self._deduplicate_and_merge(all_entities)

        # 更新统计信息
        self._update_statistics(all_entities)

        logger.info(f"实体提取完成: {self.stats}")
        return all_entities

    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            'chapters': [],
            'articles': [],
            'crimes': [],
            'cases': [],
            'relations': [],
            'statistics': self.stats
        }

    def _process_laws_directory(self, laws_dir: Path) -> Dict[str, Any]:
        """处理laws目录下的所有文件"""
        laws_data = {
            'chapters': [],
            'articles': [],
            'crimes': [],
            'relations': []
        }

        # 遍历所有md文件
        md_files = list(laws_dir.rglob("*.md"))
        logger.info(f"找到 {len(md_files)} 个md文件")

        for md_file in md_files:
            try:
                logger.info(f"处理文件: {md_file}")
                file_data = self._process_markdown_file(md_file)

                laws_data['chapters'].extend(file_data['chapters'])
                laws_data['articles'].extend(file_data['articles'])
                laws_data['crimes'].extend(file_data['crimes'])
                laws_data['relations'].extend(file_data['relations'])

                self.stats['total_files_processed'] += 1

            except Exception as e:
                error_msg = f"处理文件 {md_file} 失败: {e}"
                logger.error(error_msg)
                self.stats['processing_errors'].append(error_msg)

        return laws_data

    def _process_cases_directory(self, cases_dir: Path) -> Dict[str, Any]:
        """处理cases目录下的所有文件"""
        cases_data = {
            'crimes': [],
            'cases': [],
            'relations': []
        }

        # 处理crime.txt
        crime_file = cases_dir / "crime.txt"
        if crime_file.exists():
            logger.info(f"处理罪名文件: {crime_file}")
            crimes = self._process_crime_txt(crime_file)
            cases_data['crimes'].extend(crimes)
        else:
            logger.warning(f"crime.txt不存在: {crime_file}")

        # 处理legal_cases.json
        cases_file = cases_dir / "legal_cases.json"
        if cases_file.exists():
            logger.info(f"处理案例文件: {cases_file}")
            cases = self._process_legal_cases_json(cases_file)
            cases_data['cases'].extend(cases)

            # 从案例中提取罪名和关系
            case_crimes, case_relations = self._extract_crimes_and_relations_from_cases(cases)
            cases_data['crimes'].extend(case_crimes)
            cases_data['relations'].extend(case_relations)
        else:
            logger.warning(f"legal_cases.json不存在: {cases_file}")

        return cases_data

    def _process_markdown_file(self, file_path: Path) -> Dict[str, Any]:
        """处理Markdown文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            logger.error(f"读取文件失败 {file_path}: {e}")
            return self._empty_file_result()

        source_file = str(file_path)
        logger.info(f"文件内容长度: {len(content)} 字符")

        # 提取章节
        chapters = self._extract_chapters(content, source_file)
        logger.info(f"提取到 {len(chapters)} 个章节")

        # 提取法条
        articles = self._extract_articles(content, chapters, source_file)
        logger.info(f"提取到 {len(articles)} 个法条")

        # 提取罪名
        crimes = self._extract_crimes(content, source_file)
        logger.info(f"提取到 {len(crimes)} 个罪名")

        # 构建关系
        relations = self._build_relations(articles, crimes, chapters, source_file)
        logger.info(f"构建了 {len(relations)} 个关系")

        return {
            'chapters': chapters,
            'articles': articles,
            'crimes': crimes,
            'relations': relations
        }

    def _empty_file_result(self) -> Dict[str, Any]:
        """返回空文件结果"""
        return {
            'chapters': [],
            'articles': [],
            'crimes': [],
            'relations': []
        }

    def _process_crime_txt(self, file_path: Path) -> List[Crime]:
        """处理crime.txt文件"""
        crimes = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line:
                        crime = Crime(
                            text=line,
                            start_pos=0,
                            end_pos=len(line),
                            entity_type="CRIME",
                            crime_name=line,
                            crime_type=self._classify_crime_type(line),
                            severity=self._classify_crime_severity(line),
                            source_file=str(file_path),
                            metadata={'line_number': line_num}
                        )
                        crimes.append(crime)
        except Exception as e:
            logger.error(f"处理crime.txt失败: {e}")

        return crimes

    def _process_legal_cases_json(self, file_path: Path) -> List[LegalCase]:
        """处理legal_cases.json文件"""
        cases = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line:
                        try:
                            case_data = json.loads(line)

                            case = LegalCase(
                                text=case_data.get('fact', ''),
                                start_pos=0,
                                end_pos=len(case_data.get('fact', '')),
                                entity_type="CASE",
                                case_id=f"case_{line_num:06d}",
                                fact=case_data.get('fact', ''),
                                accusations=case_data.get('meta', {}).get('accusation', []),
                                relevant_articles=case_data.get('meta', {}).get('relevant_articles', []),
                                criminals=case_data.get('meta', {}).get('criminals', []),
                                sentence_info=case_data.get('meta', {}).get('term_of_imprisonment', {}),
                                source_file=str(file_path),
                                metadata={'line_number': line_num, 'raw_data': case_data}
                            )
                            cases.append(case)

                        except json.JSONDecodeError as e:
                            error_msg = f"JSON解析错误 {file_path}:{line_num}: {e}"
                            logger.warning(error_msg)
                            self.stats['processing_errors'].append(error_msg)
        except Exception as e:
            logger.error(f"处理legal_cases.json失败: {e}")

        return cases

    def _extract_crimes_and_relations_from_cases(self, cases: List[LegalCase]) -> Tuple[List[Crime], List[LegalRelation]]:
        """从案例中提取罪名和关系"""
        crimes = []
        relations = []

        for case in cases:
            # 提取案例中的罪名
            for accusation in case.accusations:
                crime = Crime(
                    text=accusation,
                    start_pos=0,
                    end_pos=len(accusation),
                    entity_type="CRIME",
                    crime_name=accusation,
                    crime_type=self._classify_crime_type(accusation),
                    severity=self._classify_crime_severity(accusation),
                    source_file=case.source_file,
                    metadata={'extracted_from_case': case.case_id}
                )
                crimes.append(crime)

                # 创建案例-罪名关系
                relation = LegalRelation(
                    source=f"CASE_{case.case_id}",
                    target=f"CRIME_{accusation}",
                    relation_type="INVOLVES",
                    confidence=1.0,
                    context=f"案例{case.case_id}涉及{accusation}罪",
                    source_file=case.source_file
                )
                relations.append(relation)

            # 创建案例-法条关系
            for article_num in case.relevant_articles:
                relation = LegalRelation(
                    source=f"CASE_{case.case_id}",
                    target=f"ARTICLE_{article_num}",
                    relation_type="APPLIES",
                    confidence=1.0,
                    context=f"案例{case.case_id}适用第{article_num}条",
                    source_file=case.source_file
                )
                relations.append(relation)

        return crimes, relations

    def _extract_chapters(self, content: str, source_file: str) -> List[Chapter]:
        """提取章节信息"""
        chapters = []
        lines = content.split('\n')

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            # 匹配章节模式
            for pattern in self.chapter_patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    chapter_text = match.group()
                    start_pos = match.start()
                    end_pos = match.end()

                    # 确定章节级别
                    level = 1
                    if '编' in chapter_text:
                        level = 1
                    elif '章' in chapter_text:
                        level = 2
                    elif '节' in chapter_text:
                        level = 3
                    elif '目' in chapter_text:
                        level = 4

                    # 提取章节编号和标题
                    chapter_number = self._extract_chapter_number(chapter_text)
                    chapter_title = line.replace(chapter_text, '').strip()

                    chapter = Chapter(
                        text=chapter_text,
                        start_pos=start_pos,
                        end_pos=end_pos,
                        entity_type="CHAPTER",
                        chapter_number=chapter_number,
                        chapter_title=chapter_title,
                        level=level,
                        source_file=source_file,
                        metadata={'line_number': i + 1}
                    )
                    chapters.append(chapter)

        return chapters

    def _extract_articles(self, content: str, chapters: List[Chapter], source_file: str) -> List[Article]:
        """提取法条信息"""
        articles = []
        lines = content.split('\n')

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            # 匹配法条模式
            for pattern in self.article_patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    article_text = match.group().strip()
                    start_pos = match.start()
                    end_pos = match.end()

                    # 提取法条编号
                    article_number = self._extract_article_number(article_text)

                    # 提取法条内容
                    content_start = end_pos
                    content_lines = []

                    # 获取当前行剩余内容
                    remaining_line = line[content_start:].strip()
                    if remaining_line:
                        content_lines.append(remaining_line)

                    # 获取后续行的内容（直到下一个法条或章节）
                    for j in range(i + 1, len(lines)):
                        next_line = lines[j].strip()
                        if not next_line:
                            content_lines.append("")
                            continue

                        # 检查是否是新的法条或章节
                        if (any(re.search(p, next_line) for p in self.article_patterns) or
                            any(re.search(p, next_line) for p in self.chapter_patterns)):
                            break

                        content_lines.append(next_line)

                    article_content = '\n'.join(content_lines).strip()

                    # 确定所属章节
                    chapter = self._find_chapter_for_article(i, chapters)
                    chapter_name = chapter.chapter_title if chapter else ""

                    article = Article(
                        text=article_text,
                        start_pos=start_pos,
                        end_pos=end_pos,
                        entity_type="ARTICLE",
                        article_number=article_number,
                        title=f"第{article_number}条",
                        content=article_content,
                        chapter=chapter_name,
                        source_file=source_file,
                        metadata={'line_number': i + 1}
                    )
                    articles.append(article)

        return articles

    def _extract_crimes(self, content: str, source_file: str) -> List[Crime]:
        """提取罪名信息"""
        crimes = []

        # 使用jieba分词进行词性标注
        if JIEBA_AVAILABLE:
            try:
                words = pseg.cut(content)
            except:
                # 如果jieba不可用，使用简化方法
                words = [(word, 'n') for word in content.split()]
        else:
            # 如果jieba不可用，使用简化方法
            words = [(word, 'n') for word in content.split()]

        for word, flag in words:
            # 检查是否是罪名
            if self._is_crime_word(word, flag):
                # 在原文中查找位置
                start_pos = content.find(word)
                if start_pos != -1:
                    end_pos = start_pos + len(word)

                    # 确定罪名类型和严重程度
                    crime_type = self._classify_crime_type(word)
                    severity = self._classify_crime_severity(word)

                    crime = Crime(
                        text=word,
                        start_pos=start_pos,
                        end_pos=end_pos,
                        entity_type="CRIME",
                        crime_name=word,
                        crime_type=crime_type,
                        severity=severity,
                        source_file=source_file,
                        metadata={'pos_tag': flag}
                    )
                    crimes.append(crime)

        # 去重
        unique_crimes = {}
        for crime in crimes:
            if crime.crime_name not in unique_crimes:
                unique_crimes[crime.crime_name] = crime

        return list(unique_crimes.values())

    def _build_relations(self, articles: List[Article], crimes: List[Crime], chapters: List[Chapter], source_file: str) -> List[LegalRelation]:
        """构建实体关系"""
        relations = []

        # 章节-法条关系
        for article in articles:
            for chapter in chapters:
                if chapter.chapter_title and chapter.chapter_title in article.chapter:
                    relation = LegalRelation(
                        source=f"CHAPTER_{chapter.chapter_number}",
                        target=f"ARTICLE_{article.article_number}",
                        relation_type="CONTAINS",
                        confidence=1.0,
                        context=f"第{chapter.chapter_number}章包含第{article.article_number}条",
                        source_file=source_file
                    )
                    relations.append(relation)

        # 法条-罪名关系（基于内容匹配）
        for article in articles:
            for crime in crimes:
                if crime.crime_name in article.content:
                    relation = LegalRelation(
                        source=f"ARTICLE_{article.article_number}",
                        target=f"CRIME_{crime.crime_name}",
                        relation_type="DEFINES",
                        confidence=0.8,
                        context=f"第{article.article_number}条定义了{crime.crime_name}",
                        source_file=source_file
                    )
                    relations.append(relation)

        return relations

    def _deduplicate_and_merge(self, all_entities: Dict[str, Any]) -> Dict[str, Any]:
        """去重和合并实体"""
        # 去重罪名
        unique_crimes = {}
        for crime in all_entities['crimes']:
            if crime.crime_name not in unique_crimes:
                unique_crimes[crime.crime_name] = crime
            else:
                # 合并元数据
                existing = unique_crimes[crime.crime_name]
                if existing.metadata is None:
                    existing.metadata = {}
                if crime.metadata:
                    existing.metadata.update(crime.metadata)

        all_entities['crimes'] = list(unique_crimes.values())

        return all_entities

    def _update_statistics(self, all_entities: Dict[str, Any]):
        """更新统计信息"""
        self.stats['total_chapters'] = len(all_entities['chapters'])
        self.stats['total_articles'] = len(all_entities['articles'])
        self.stats['total_crimes'] = len(all_entities['crimes'])
        self.stats['total_cases'] = len(all_entities['cases'])
        self.stats['total_relations'] = len(all_entities['relations'])

    # 辅助方法
    def _is_crime_word(self, word: str, flag: str) -> bool:
        """判断是否是罪名"""
        if word in self.crime_dict:
            return True
        if word.endswith('罪') and len(word) >= 3:
            return True
        if word.endswith('犯罪') and len(word) >= 4:
            return True
        return False

    def _classify_crime_type(self, crime_name: str) -> str:
        """分类罪名类型"""
        if any(keyword in crime_name for keyword in ['盗窃', '抢劫', '诈骗', '敲诈']):
            return "财产犯罪"
        elif any(keyword in crime_name for keyword in ['故意伤害', '故意杀人', '强奸', '绑架']):
            return "人身犯罪"
        elif any(keyword in crime_name for keyword in ['受贿', '贪污', '行贿', '滥用职权']):
            return "职务犯罪"
        elif any(keyword in crime_name for keyword in ['毒品', '走私', '洗钱']):
            return "经济犯罪"
        elif any(keyword in crime_name for keyword in ['交通肇事', '危险驾驶']):
            return "交通犯罪"
        else:
            return "其他犯罪"

    def _classify_crime_severity(self, crime_name: str) -> str:
        """分类罪名严重程度"""
        severe_crimes = ['故意杀人', '强奸', '绑架', '抢劫', '放火', '爆炸']
        moderate_crimes = ['故意伤害', '盗窃', '诈骗', '交通肇事']

        if any(severe in crime_name for severe in severe_crimes):
            return "严重"
        elif any(moderate in crime_name for moderate in moderate_crimes):
            return "中等"
        else:
            return "轻微"

    def _extract_chapter_number(self, chapter_text: str) -> str:
        """提取章节编号"""
        numbers = re.findall(r'\d+', chapter_text)
        if numbers:
            return numbers[0]

        chinese_numbers = {
            '一': '1', '二': '2', '三': '3', '四': '4', '五': '5',
            '六': '6', '七': '7', '八': '8', '九': '9', '十': '10'
        }

        for chinese, arabic in chinese_numbers.items():
            if chinese in chapter_text:
                return arabic

        return "0"

    def _extract_article_number(self, article_text: str) -> str:
        """提取法条编号"""
        numbers = re.findall(r'\d+', article_text)
        if numbers:
            return numbers[0]

        chinese_numbers = {
            '一': '1', '二': '2', '三': '3', '四': '4', '五': '5',
            '六': '6', '七': '7', '八': '8', '九': '9', '十': '10',
            '百': '100', '千': '1000', '万': '10000'
        }

        result = ""
        for char in article_text:
            if char in chinese_numbers:
                result += chinese_numbers[char]
            elif char.isdigit():
                result += char

        return result if result else "0"

    def _find_chapter_for_article(self, line_number: int, chapters: List[Chapter]) -> Optional[Chapter]:
        """为法条找到所属章节"""
        current_chapter = None
        for chapter in chapters:
            if chapter.metadata and chapter.metadata.get('line_number', 0) <= line_number:
                current_chapter = chapter
            else:
                break
        return current_chapter

class Neo4jImporter:
    """Neo4j数据导入器"""

    def __init__(self, uri: str = "bolt://localhost:7687", username: str = "neo4j", password: str = "password"):
        if not NEO4J_AVAILABLE:
            raise ImportError("Neo4j驱动未安装，请运行: pip install neo4j")

        self.uri = uri
        self.username = username
        self.password = password
        self.driver = None

    def connect(self):
        """连接到Neo4j数据库"""
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.username, self.password))
            logger.info("成功连接到Neo4j数据库")
        except Exception as e:
            logger.error(f"连接Neo4j数据库失败: {e}")
            raise

    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
            logger.info("已关闭Neo4j数据库连接")

    def clear_database(self):
        """清空数据库"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            logger.info("已清空Neo4j数据库")

    def _create_constraints(self, session):
        """创建唯一性约束 - 防止重复节点"""
        constraints = [
            "CREATE CONSTRAINT chapter_id_unique IF NOT EXISTS FOR (c:Chapter) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT article_id_unique IF NOT EXISTS FOR (a:Article) REQUIRE a.id IS UNIQUE",
            "CREATE CONSTRAINT crime_id_unique IF NOT EXISTS FOR (cr:Crime) REQUIRE cr.id IS UNIQUE",
            "CREATE CONSTRAINT case_id_unique IF NOT EXISTS FOR (c:Case) REQUIRE c.id IS UNIQUE"
        ]

        for constraint in constraints:
            try:
                session.run(constraint)
                logger.info(f"创建约束: {constraint}")
            except Exception as e:
                logger.warning(f"创建约束失败: {e}")

    def import_entities(self, parsed_data: Dict[str, Any]):
        """导入实体到Neo4j"""
        logger.info("开始导入实体到Neo4j...")

        with self.driver.session() as session:
            # 创建唯一性约束
            self._create_constraints(session)

            # 创建章节节点
            for chapter_data in parsed_data['chapters']:
                session.run("""
                    MERGE (ch:Chapter {id: $id})
                    SET 
                        ch.chapter_number = $chapter_number,
                        ch.chapter_title = $chapter_title,
                        ch.level = $level,
                        ch.text = $text,
                        ch.source_file = $source_file
                """, {
                    'id': f"CHAPTER_{chapter_data.chapter_number}",
                    'chapter_number': chapter_data.chapter_number,
                    'chapter_title': chapter_data.chapter_title,
                    'level': chapter_data.level,
                    'text': chapter_data.text,
                    'source_file': chapter_data.source_file
                })

            # 创建法条节点
            for article_data in parsed_data['articles']:
                session.run("""
                    MERGE (a:Article {id: $id})
                    SET 
                        a.article_number = $article_number,
                        a.title = $title,
                        a.content = $content,
                        a.chapter = $chapter,
                        a.source_file = $source_file
                """, {
                    'id': f"ARTICLE_{article_data.article_number}",
                    'article_number': article_data.article_number,
                    'title': article_data.title,
                    'content': article_data.content,
                    'chapter': article_data.chapter,
                    'source_file': article_data.source_file
                })

            # 创建罪名节点
            for crime_data in parsed_data['crimes']:
                session.run("""
                     MERGE (cr:Crime {id: $id})
                    SET 
                        cr.crime_name = $crime_name,
                        cr.crime_type = $crime_type,
                        cr.severity = $severity,
                        cr.text = $text,
                        cr.source_file = $source_file
                """, {
                    'id': f"CRIME_{crime_data.crime_name}",
                    'crime_name': crime_data.crime_name,
                    'crime_type': crime_data.crime_type,
                    'severity': crime_data.severity,
                    'text': crime_data.text,
                    'source_file': crime_data.source_file
                })

            # 创建案例节点
            for case_data in parsed_data['cases']:
                session.run("""
                   MERGE (c:Case {case_id: $case_id})
                    SET 
                        c.id = $id,
                        c.fact = $fact,
                        c.accusations = $accusations,
                        c.relevant_articles = $relevant_articles,
                        c.criminals = $criminals,
                        c.death_penalty = $death_penalty,
                        c.life_imprisonment = $life_imprisonment,
                        c.imprisonment = $imprisonment,
                        c.source_file = $source_file
                """, {
                    'id': f"CASE_{case_data.case_id}",
                    'case_id': case_data.case_id,
                    'fact': case_data.fact,
                    'accusations': case_data.accusations,
                    'relevant_articles': case_data.relevant_articles,
                    'criminals': case_data.criminals,
                    'death_penalty': case_data.sentence_info.get('death_penalty', False),
                    'life_imprisonment': case_data.sentence_info.get('life_imprisonment', False),
                    'imprisonment': case_data.sentence_info.get('imprisonment', 0),
                    'source_file': case_data.source_file
                })

            logger.info(f"已导入 {len(parsed_data['chapters'])} 个章节节点")
            logger.info(f"已导入 {len(parsed_data['articles'])} 个法条节点")
            logger.info(f"已导入 {len(parsed_data['crimes'])} 个罪名节点")
            logger.info(f"已导入 {len(parsed_data['cases'])} 个案例节点")

    def import_relations(self, parsed_data: Dict[str, Any]):
        """导入关系到Neo4j"""
        logger.info("开始导入关系到Neo4j...")

        with self.driver.session() as session:
            for relation_data in parsed_data['relations']:
                session.run("""
                    MATCH (source {id: $source_id})
                    MATCH (target {id: $target_id})
                    CREATE (source)-[r:RELATION {
                        type: $relation_type,
                        confidence: $confidence,
                        context: $context,
                        source_file: $source_file
                    }]->(target)
                """, {
                    'source_id': relation_data.source,
                    'target_id': relation_data.target,
                    'relation_type': relation_data.relation_type,
                    'confidence': relation_data.confidence,
                    'context': relation_data.context,
                    'source_file': relation_data.source_file
                })

            logger.info(f"已导入 {len(parsed_data['relations'])} 个关系")

    def get_statistics(self):
        """获取图谱统计信息"""
        with self.driver.session() as session:
            # 节点统计
            node_stats = session.run("""
                MATCH (n)
                RETURN labels(n)[0] as label, count(n) as count
                ORDER BY count DESC
            """)

            # 关系统计
            relation_stats = session.run("""
                MATCH ()-[r:RELATION]->()
                RETURN r.type as type, count(r) as count
                ORDER BY count DESC
            """)

            return {
                'nodes': [{'label': record['label'], 'count': record['count']} for record in node_stats],
                'relations': [{'type': record['type'], 'count': record['count']} for record in relation_stats]
            }

def main():
    """主函数"""
    logger.info("开始基于NER构建法律知识图谱...")

    try:
        # 1. 创建NER提取器
        ner = LegalNER()

        # 2. 从data目录提取实体
        parsed_data = ner.extract_entities_from_data("../data")

        # 3. 保存提取结果
        output_file = "ner_extracted_data.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(parsed_data, f, ensure_ascii=False, indent=2, default=str)
        logger.info(f"提取结果已保存到: {output_file}")

        # 4. 导入到Neo4j
        if NEO4J_AVAILABLE:
            importer = Neo4jImporter()
            importer.connect()
            importer.clear_database()
            importer.import_entities(parsed_data)
            importer.import_relations(parsed_data)

            # 获取统计信息
            stats = importer.get_statistics()
            logger.info("Neo4j知识图谱统计:")
            for node_stat in stats['nodes']:
                logger.info(f"  {node_stat['label']}: {node_stat['count']}个")
            for rel_stat in stats['relations']:
                logger.info(f"  {rel_stat['type']}: {rel_stat['count']}个")

            importer.close()
        else:
            logger.warning("Neo4j不可用，跳过数据导入")

        logger.info("NER知识图谱构建完成！")

    except Exception as e:
        logger.error(f"构建失败: {e}")
        raise

if __name__ == "__main__":
    main()

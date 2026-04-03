"""
Pinecone向量数据库工具模块

该模块提供Pinecone向量数据库的连接和操作功能，
用于存储和查询菜品信息的向量化数据，支持语义搜索

用于连接向量库，以及查询
"""
import logging
import os
from http import HTTPStatus
from typing import List

import dashscope
from dotenv import load_dotenv
from langchain_text_splitters import CharacterTextSplitter
from pinecone import Pinecone, ServerlessSpec

logging.basicConfig(level=logging.INFO,format='%(asctime)s - %(levelname)s - %(message)s'
                    ,force=True)
logger = logging.getLogger(name=__name__)
load_dotenv()


class PineConeVectorDB:

    def __init__(self):
        self.pinecone_key = os.getenv('PINECONE_API_KEY')
        self.region = os.getenv('PINECONE_ENV')
        self.dashscope_key = os.getenv('DASHSCOPE_API_KEY')

        self.dim = 1536
        self.index_name = 'menu-item'
        self.model_name = 'text-embedding-v4'

        self.index = None
        self.pc = None

    def initialize(self):
        # initial vector
        try:
            self.pc = Pinecone(api_key=self.pinecone_key)

            if not self.pc.has_index(self.index_name):
                self.pc.create_index(
                    name=self.index_name,
                    vector_type="dense",
                    dimension=self.dim,
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="aws",
                        region=self.region
                    )
                )

            self.index = self.pc.Index(self.index_name)
            print('初始化向量库成功')
            return True
        except Exception as e:
            logger.error(f'初始化向量库错误{e}')
            return False

    def get_embedding_text(self, text: str) -> List[float]:
        # text -》 emb
        # 配置api-key
        dashscope.api_key = self.dashscope_key
        try:
            resp = dashscope.TextEmbedding.call(
                model=self.model_name,
                input=text,
                dimension=self.dim,
            )

            if resp.status_code == HTTPStatus.OK:
                print('获取embedding成功')
                return resp['output']['embeddings'][0]['embedding']
            else:
                print('获取embedding失败')
                return []
        except Exception as e:
            print(f'嵌入异常{e}')
            return []

    def upsert_menu_data(self, menu_data: str, batch_size, clean_exist=True):
        # 数据插入vector

        # 对象判断
        if not self.index and not self.initialize():
            return False

        # 是否清空数据
        if clean_exist:
            self.clean_menu_data()

        # 数据获取
        if not menu_data:
            menu_data = self._get_menu_from_db()
            if not self._is_valid_menu_data(menu_data):
                return False

        # 切割文本
        lines = self._split_menu_data(menu_data)
        print(f'当前列表长度{len(lines)}')
        if not lines:
            return False

        # 批处理
        batch = []
        for i, line in enumerate(lines):
            # 向量化
            vector = self.get_embedding_text(line)

            if vector:
                metadata = {
                    'content': line,
                    'line_num': i + 1,
                    'type': 'menu_item'
                }
                record_id = f'item_{i + 1}'

                batch.append((record_id, vector, metadata))

                if len(batch) >= batch_size:
                    print(f'插入数据{len(batch)}条')
                    self.index.upsert(batch)
                    batch = []

        if batch:
            print(f'插入剩余数据{len(batch)}条')
            self.index.upsert(batch)
        print('插入数据成功')
        return True

    def _split_menu_data(self, menu_data) -> List[str]:
        # 文本切分
        try:
            splitter = CharacterTextSplitter(
                separator='\n',
                chunk_size=150,
                chunk_overlap=0,
                length_function=len
            )

            docs = splitter.create_documents([menu_data])
            final_docs = []

            for doc in docs:
                line = doc.page_content.strip()
                final_docs.append(line)
            return final_docs

        except Exception as e:
            logger.error(f'切割失败{e}')
            return []

    def _is_valid_menu_data(self, menu_data: str):
        if not menu_data:
            return False
        return not menu_data.startswith('error')

    def _get_menu_from_db(self):
        try:
            from db_tool import MySqlTool
            with MySqlTool() as mtool:
                return mtool.get_menu_str()
        except Exception as e:
            logger.error(f'获取菜单信息失败{e}')
            return ''

    def clean_menu_data(self):
        # index对象初始化

        if not self.index and not self.initialize():
            return False

        # 判断是否有数据
        stat = self.index.describe_index_stats()
        count = stat.total_vector_count

        if count == 0:
            logger.info('向量数据库中暂无数据')
            return True

        # 有数据 删除
        self.index.delete(delete_all=True)
        return True

    def similar_search_items(self, query: str, top_k: int):
        try:
            if not self.index and not self.initialize():
                return []

            query_vector = self.get_embedding_text(query)
            if not query_vector:
                logger.error(f'查询时向量嵌入失败')

            result = self.index.query(
                vector=query_vector,
                top_k=top_k,
                include_metadata=True)

            res = []
            for item in result['matches']:
                match_item = {
                    'id': item['id'],
                    'content': item['metadata']['content'],
                    'score': item['score'],
                    'line_num': item['metadata']['line_num']
                }
                res.append(match_item)
            return res
        except Exception as e:
            logger.error(f'相似性检索失败{e}')
            return []


def search_menu_items_with_id(query: str, top_k: int):
    import re
    pdb = PineConeVectorDB()
    sim_res = pdb.similar_search_items(query, top_k)

    if not sim_res:
        return []

    item_ids = []
    for item in sim_res:
        content = item['content']
        match = re.search(r'菜品(\d+)', content)
        if match:
            id = match.group(1)
        else:
            id = item['id']
        item_ids.append(id)

    return {
        'contents': [item['content'] for item in sim_res],
        'ids': item_ids,
        'scores': [item['score'] for item in sim_res]
    }


if __name__ == '__main__':
    pdb = PineConeVectorDB()
    # print(pdb.dashscope_key)
    print(pdb.get_embedding_text('饿了么'))

    # data = pdb._get_menu_from_db()
    # print(data)
    # pdb.upsert_menu_data('',10,True)
    # print(pdb.similar_search_items(query='我要吃川菜', top_k=3))
    # pdb.clean_menu_data()

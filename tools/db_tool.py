"""
数据库查询工具模块

该模块提供MySQL数据库连接和查询功能，
专门用于查询menu数据库中的menu_items表的全部信息
"""
import logging
import os

import mysql.connector
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO,format='%(asctime)s - %(levelname)s - %(message)s'
                    ,force=True)
logger = logging.getLogger(__name__)

class MySqlTool:

    # 数据库初始化函数，初始化连接信息
    def __init__(self):
        self.host = os.getenv('MYSQL_HOST')
        self.port = os.getenv('MYSQL_PORT')
        self.user = os.getenv('MYSQL_USER_NAME')
        self.pwd = os.getenv('MYSQL_USER_PASSWORD')
        self.db = os.getenv('MYSQL_DB_NAME')
        # 声明连接 游标
        self.connection  = None
        self.cursor = None

    # 定义上下文管理器方法
    def __enter__(self):
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user = self.user,
                password = self.pwd,
                database = self.db
            )
            if self.connection:
                # 创建游标
                self.cursor = self.connection.cursor(dictionary=True) # 该参数会将返回值映射为字典形式
                return self
            else:
                raise Exception('无法建立数据库连接')
        except mysql.connector.Error as e:
            logger.error(f"数据库连接错误,异常原因 {e}")
            return None



    # 定义上下文管理器关闭方法  with退出时自动调用
    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if self.cursor :
                self.cursor.close()
                self.cursor = None

            if self.connection:
                self.connection.close()
                self.connection = None
        except Exception as e :
            logger.error('关闭连接失败')

    # 返回菜品列表，并将结果连接为一个str后续插入数据库中
    def get_menu_str(self):
        # 定义查询语句
        try:
            sql =  '''
            select
                id, dish_name, price, description, category, spice_level, flavor, main_ingredients, cooking_method, is_vegetarian, allergens
            from menu_items
            where is_available=1
            '''
            # 执行查询
            self.cursor.execute(sql)
            # 获取结果
            result_list = self.cursor.fetchall()
            # 对字典中的内容映射,清洗操作
            menu_list = []
            for item in result_list:
                # 字符串类型字段去除空格
                desc = item.get('description','').strip() if item.get('description','').strip() else '未知描述'
                ingredients = item.get('main_ingredients','').strip() if item.get('main_ingredients','').strip() else '未知食材'
                allergens = item.get('allergens','').strip() if item.get('allergens','').strip() else '无过敏源'

                # 数值型映射
                spice_map = {0:'不辣',1:'微辣',2:'香辣',3:'麻辣'}
                spice_level = spice_map.get(item.get('spice_level'),'未知辣度')

                is_vege = '是' if item.get('is_vegetarian') else '否'

                item_str = f'菜品ID:{item['id']}|菜品名称:{item['dish_name']}|价格:¥{item['price']:.2f}|菜品描述:{desc}|分类:{item['category']}|辣度:{spice_level}|口味:{item['flavor']}|主要食材:{ingredients}|烹饪方法:{item['cooking_method']}|素食:{is_vege}|过敏原:{allergens}'
                menu_list.append(item_str)
        except Exception as e :
            logger.error(f'查询菜单列表失败: {e}')
            return 'error'

        menus_str = '\n'.join(menu_list)
        logger.info(f'查询菜品成功，数量为：{len(menu_list)}')
        return menus_str

    # 获取菜品信息列表形式返回，用于前端展示
    def get_menu_list(self):
        # 定义查询语句
        try:
            sql =  '''
            select
                id, dish_name, price, description, category, spice_level, flavor, main_ingredients, cooking_method, is_vegetarian, allergens
            from menu_items
            where is_available=1
            '''
            # 执行查询
            self.cursor.execute(sql)
            # 获取结果
            result_list = self.cursor.fetchall()
            # 对字典中的内容映射,清洗操作
            menu_list = []
            for item in result_list:
                # 字符串类型字段去除空格
                desc = item.get('description','').strip() if item.get('description','').strip() else '未知描述'
                ingredients = item.get('main_ingredients','').strip() if item.get('main_ingredients','').strip() else '未知食材'
                allergens = item.get('allergens','').strip() if item.get('allergens','').strip() else '无过敏源'

                # 数值型映射
                spice_map = {0:'不辣',1:'微辣',2:'香辣',3:'麻辣'}
                spice_level = spice_map.get(item.get('spice_level'),'未知辣度')

                menu_dict = {
                    "id": item['id'],
                    "dish_name": item['dish_name'],
                    "price": float(item['price']),
                    "formatted_price": f"¥{item['price']:.2f}",
                    "description": desc,
                    "category": item['category'],
                    "spice_level": item['spice_level'],
                    "spice_text": spice_level,
                    "flavor": item['flavor'] or "暂无口味",
                    "main_ingredients": ingredients,
                    "cooking_method": item['cooking_method'] or "暂无烹饪方法",
                    "is_vegetarian": bool(item['is_vegetarian']),
                    "vegetarian_text": "是" if item['is_vegetarian'] else "否",
                    "allergens": allergens ,
                    # "is_available": bool(item['is_available'])
                }

                menu_list.append(menu_dict)
        except Exception as e :
            logger.error(f'查询菜单列表失败: {e}')
            return []

        logger.info(f'查询菜品成功，数量为：{len(menu_list)}')
        return menu_list


if __name__ == '__main__':
    with MySqlTool() as tool:
        print(tool.connection)
        print(tool.cursor)

        # str1 = tool.get_menu_str()
        # print(str1)

        list_menu = tool.get_menu_list()
        if list_menu:
            print(list_menu)
        else:
            print(len(list_menu))
            print(list_menu)

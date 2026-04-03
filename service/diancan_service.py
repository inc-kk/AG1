"""
智能点餐助手 服务类封装

封装三个核心功能：
- smart_chat: 调用 assistant.py 中的 chat_with_assistant 函数
- delivery_check: 调用 check_delivery_range 函数 获取配送范围展示
- get_menu: 调用 get_menu_items_list 函数 获取菜品区域数据的展示
"""
from tools.db_tool import MySqlTool


def get_menu():
    with MySqlTool() as tool:
        return tool.get_menu_list()


def delivery_check(address, path_module):
    from tools.amap_tool import check_delivery_range
    return check_delivery_range(address, path_module)


def smart_chat(query):
    from agent.assistant import chat_with_robot
    return chat_with_robot(query)

if __name__ == '__main__':
    # print(delivery_check('成都软件园D5', 2))
    print(smart_chat('你好'))
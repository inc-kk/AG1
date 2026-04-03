"""
实现LangChain中各个工具的定义（定义三个工具、
工具一：实现常规问题的对话回答
工具二：实现菜品查询问题对话
工具三：实现距离范围配送问题对话）
"""
import os.path

from langchain_core.tools import ToolException, tool

from tools.llm_tool import call_llm
from tools.pinecone_tool import search_menu_items_with_id
from tools.amap_tool import check_delivery_range


def load_prompt(file_name):
    project_dir = os.path.dirname(os.path.dirname(__file__))
    file_path = os.path.join(project_dir, 'prompt', f'{file_name}.txt')
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read().strip()


# 常规问题回答  可以传入上下文信息
@tool
def general_inquiry(query: str, context: str):
    '''
    常规信息查询工具
    :param query: 用户问题
    :param context:  上下文信息
    :return: 针对用户问题的回答
    '''
    try:
        # 1.加载提示词
        prompt = load_prompt('general_inquiry')
        # 2.结合上下文信息
        full_query = f'当前提供的上下文信息{context}\n 用户问题:{query}' if context else f'用户问题{query}'
        # 2.调用模型回答用户问题
        response = call_llm(instruction=prompt, query=query)

        return response
    except Exception as e:
        raise ToolException(f'常规问题工具调用出错{e}')


# 菜品相关信息回答
@tool
def menu_inquiry(query: str):
    '''
    智能菜品信息咨询工具
    :param query:用户问题
    :return: 关于菜品的解答
    '''
    try:
        # 1. 加载提示词
        prompt = load_prompt('menu_inquiry')

        # 2.向量化搜索相关内容
        menu_result = search_menu_items_with_id(query, top_k=2)
        related_info = '\n'.join([f'- {item}' for item in menu_result['contents']])

        # 3.将检索到的信息拼接到提示词中
        if related_info:
            full_query = f'用户问题:{query}\n\n当前提供的菜品信息:{related_info}\n\n 结合菜品信息回答用户的问题'
        else:
            full_query = f'用户问题:{query}\n\n并没有找到相关菜品信息，基于一般菜谱回答用户的问题'

        # 4.调用模型
        response = call_llm(instruction=prompt, query=full_query)

        return {
            'recommendation': response,
            'menu_ids': menu_result['ids']
        }
    except Exception as e:
        raise ToolException(f'菜品咨询失败{e}')

@tool
def delivery_check_tool(address, path_module):
    '''
    配送范围查询工具
    :param address: 目的地
    :param path_module:  配送方式 (1=步行距离, 2=骑行距离, 3=驾车距离)
    :return: 配送检查结果的格式化信息
    '''
    try:
        result = check_delivery_range(address, path_module)
        MODE_MAPPING = {
            "1": "步行距离",
            "2": "骑行距离",
            "3": "驾车距离",

        }

        if result["status"] == "success":
            status_text = "✅ 可以配送" if result["in_range"] else "❌ 超出配送范围"

            response = f"""
                配送信息查询结果：
    
                配送地址：{result['formatted_address']}
                配送距离：{result['distance']}公里 ({MODE_MAPPING[path_module]})
                配送状态：{status_text}
                            """.strip()

        else:
            response = f"❌ 配送查询失败：{result['message']}"

        return response

    except  Exception as e:
        raise ToolException(f"配送检查失败: {str(e)}")


if __name__ == '__main__':
    print(load_prompt('menu_inquiry'))
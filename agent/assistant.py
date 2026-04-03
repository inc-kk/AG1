"""
智能点餐助手主程序

该程序构建了一个包含工具选择功能的LLM系统(相当于LangChain中的Agent角色)，能够：
1. 自动选择合适的工具（常规咨询、菜品推荐、配送范围检查）
2. 调用相应工具并返回结果
3. 提供自然、友好的对话体验
"""
import json
import logging
import time
from json import JSONDecodeError

from tools.llm_tool import call_llm
from agent.mcp import general_inquiry, menu_inquiry, delivery_check_tool

logging.basicConfig(level=logging.INFO
                    ,format='%(asctime)s - %(levelname)s - %(message)s'
                    ,force=True)
logger = logging.getLogger(__name__)


class ChatRobot:
    def __init__(self):
        self.tools = {
            'general_inquiry': general_inquiry,
            'menu_inquiry': menu_inquiry,
            'delivery_check_tool': delivery_check_tool
        }

        self.intent_prompt = """
        你是一个智能餐厅助手的意图分析器。
        请分析用户问题意图，并且选择最合适的工具来处理：

        工具说明：
        1. general_inquiry: 处理餐厅常规咨询（营业时间、地址、电话、优惠活动、预约等）
        2. menu_inquiry: 处理智能菜品推荐和咨询（推荐菜品、介绍菜品、询问菜品信息、点餐等）
        3. delivery_check_tool: 处理配送范围检查（查询某个地址是否在配送范围内、能否送达等）

        你必须严格按照以下JSON格式返回，不要包含任何其他文字：
        {
            "tool_name": "工具名称",
             "format_query": "处理后的用户问题"
        }

        正确示例：
        用户："你们几点营业？" -> {"tool_name": "general_inquiry", "format_query": "营业时间"}
        用户："推荐川菜系列的菜品" -> {"tool_name": "menu_inquiry", "format_query": "推荐川菜"}
        用户："推荐1个素菜" -> {"tool_name": "menu_inquiry", "format_query": "推荐1个素菜"}
        用户："能送到武汉大学吗？" -> {"tool_name": "delivery_check_tool", "format_query": "武汉大学"}

        重要规则：
        - 只返回纯JSON，不要有任何额外字符和解释
        - 确保JSON格式完全正确
        - tool_name必须是以下之一：general_inquiry, menu_inquiry, delivery_check_tool
        - format_query要简洁明了地概括用户问题

        记住：如果你错误的选择工具，系统将会出现崩溃。
        """
        self.max_retries = 3
        self.backoff = 2

    def _clean_llm_response(self, response: str):
        # 处理md格式
        if response.startswith('```json'):
            response = response[7:]
        if response.endswith('```'):
            response = response[:-3]

        return response

    def _analyse_intent(self, query: str, last_error=None):
        try:
            full_instruction = self.intent_prompt
            if last_error:
                full_instruction += f'\n上次生成报错，错误信息{last_error}\n参考上次错误信息，确保本次生成正确'

            tool_res = call_llm(instruction=self.intent_prompt, query=query)

            # 模型生成包含md格式内容需要清洗
            tool_res = self._clean_llm_response(tool_res)

            structured_tool = json.loads(tool_res)
            # 模型生成内容可能出错，通过json格式符合，但是key,v不确定
            if not all(key in ['tool_name', 'format_query'] for key in structured_tool):
                raise ValueError('模型生成json-key不在给定范围')
            if structured_tool['tool_name'] not in self.tools.keys():
                raise ValueError('模型生成json-value不在给定范围')

            return structured_tool
        except Exception as e:
            raise e

    def _analyse_intention_fallback(self, query):
        # 根据关键词判断问题类别，返回对应工具字典
        logger.info('使用关键词判断用户意图')
        delivery_keywords = ["配送", "送达", "送到", "送货", "外卖", "地址", "区域", "范围"]

        menu_keywords = ["菜单", "菜品", "推荐", "点餐", "招牌", "特色", "什么好吃", "有什么菜"]

        if any(de_key in query for de_key in delivery_keywords):
            return {"tool_name": "delivery_check_tool", "format_query": query}
        elif any(me_key in query for me_key in menu_keywords):
            return {"tool_name": "menu_inquiry", "format_query": query}
        else:
            return {"tool_name": "general_inquiry", "format_query": query}

    def analyse_intent_with_retry(self, query):
        logger.info('带有重试机制的意图识别')
        for i in range(self.max_retries):
            err_info = None
            try:
                llm_dict = self._analyse_intent(query, err_info)
                return llm_dict
            except (ValueError, JSONDecodeError) as e:
                err_info = str(e)
                logger.info('开始重试json输出')
                if i < self.max_retries - 1:
                    time.sleep(self.backoff)
        logger.warning('已经到达最大重试次数，降级处理')
        return self._analyse_intention_fallback(query)

    def _execute_tool(self, tool_name, query):
        try:
            if tool_name == 'general_inquiry':
                general_inquiry_tool = self.tools[tool_name]
                return general_inquiry_tool.invoke(input={'query': query, 'context': ''})
            elif tool_name == 'menu_inquiry':
                menu_tool = self.tools[tool_name]
                return menu_tool.invoke(input={'query': query})
            else:
                delivery_tool = self.tools[tool_name]
                return delivery_tool.invoke(input={'address': query, 'path_module': '2'})
        except Exception as e:
            return f'工具执行出错{e}'

    def chat(self, query: str):
        try:
            # 1.意图分析，选择工具
            tool_info = self.analyse_intent_with_retry(query)
            tool_name = tool_info['tool_name']
            format_query = tool_info['format_query']
            logger.info(f'选择工具:{tool_name}\n格式化后的问题:{format_query}')

            # 2.执行工具
            tool_response = self._execute_tool(tool_name, format_query)
            logger.info('工具执行结束')
            return tool_response
        except Exception as e:
            return f"执行业务出错{str(e)}"


def chat_with_robot(query: str):
    try:
        robot = ChatRobot()
        # print(robot.intent_prompt)
        assistant_resp = robot.chat(query)
        return assistant_resp
    except Exception as e:
        return f'robot执行失败:{e}'


if __name__ == '__main__':
    print(chat_with_robot('我想问下成都美年广场能送到吗'))
    # print(chat_with_robot('推荐一个川菜'))

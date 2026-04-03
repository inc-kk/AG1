"""
llm_tool模块

该模块提供了通用的llm调用
将llm调用进行封装,在后续调用时只需调用call_llm即可

"""
import os
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

load_dotenv()

# 将 提示词+模型 链条封装，并调用
def call_llm(instruction, query):
    try:
        api_key = os.getenv('DASHSCOPE_API_KEY')
        base_url = os.getenv('DASHSCOPE_API_BASE')
        model_name = os.getenv('LLM_MODE')

        # 模型
        llm = ChatOpenAI(
            openai_api_key=api_key,
            base_url=base_url,
            model_name=model_name
        )

        # 提示词模板
        prompt_template = ChatPromptTemplate.from_messages([
            ('system', "{instruction}"),
            ('human', "{query}")
        ])

        chain = prompt_template | llm

        response = chain.invoke(input={'instruction': instruction, 'query': query})
        return response.content
    except Exception as e :
        return f'模型调用异常{e}'

if __name__ == '__main__':
    print(call_llm('你是一个专家', '讲两句'))
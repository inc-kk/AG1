"""
智能点餐助手主程序 FastAPI 接口,通过fastapi定义接口
1.定义FastAPI应用实例
2.提供三个主要接口：
2.1 POST /chat - 智能对话接口
2.2 POST /delivery - 配送查询接口
2.3 GET /menu/list - 菜品列表接口
"""
import logging
from typing import List, Optional
from service.diancan_service import get_menu, delivery_check, smart_chat

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level='INFO',format='%(asctime)s - %(levelname)s - %(message)s'
                    ,force=True)
logger = logging.getLogger(__name__)
app = FastAPI(title='点餐系统v1.0接口', description='接口1.0描述信息')


# 定义菜品列表响应对象
class MenuListResponse(BaseModel):
    menu_items: List[dict]
    count: int
    success: bool
    messages: str


class DeliveryResponse(BaseModel):
    """配送查询响应"""
    success: bool
    in_range: bool
    distance: float
    formatted_address: str
    duration: float  # 配送时间（秒）
    message: str
    travel_mode: int
    input_address: str


class DeliveryRequest(BaseModel):
    """配送查询请求"""
    address: str
    travel_mode: Optional[str] = '2'


class ChatRequest(BaseModel):
    """智能对话请求"""
    query: str


# 响应模型
class ChatResponse(BaseModel):
    """智能对话响应"""
    success: bool  # 成功失败表示
    query: str  # 原始查询内容
    response: Optional[str] = None  # 响应内容
    recommendation: Optional[str] = None  # 推荐内容
    menu_ids: Optional[List[str]] = None  # 推荐的菜品id


@app.get('/')
def menu_root():
    return {'message': '成功', 'status': 200}


@app.get('/health')
def health():
    return {'status': 200, 'health': 'ok'}


# todo 不加async会怎样？
@app.post('/delivery', response_model=DeliveryResponse)
async def delivery_range(request: DeliveryRequest):
    try:
        # todo 时间
        result = delivery_check(request.address, request.travel_mode)
        if result["status"] == "success":
            return DeliveryResponse(
                success=True,
                in_range=result["in_range"],
                distance=result["distance"],
                duration=result['duration'],
                formatted_address=result["formatted_address"],
                message=result["message"],
                travel_mode=request.travel_mode,
                input_address=request.address
            )
        else:
            return DeliveryResponse(
                success=False,
                in_range=False,
                distance=0.0,
                duration=0,
                formatted_address=request.address,
                message=result["message"],
                travel_mode=request.travel_mode,
                input_address=request.address
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'配送服务调用失败{e}')


@app.get('/menu/list', response_model=MenuListResponse)
async def list_menu():
    try:
        menu_list = get_menu()
        if not menu_list:
            logger.info('未获取到菜品信息')
            return MenuListResponse(
                menu_items=[],
                count=0,
                success=False,
                messages='未查询到数据'
            )

        menu_len = len(menu_list)

        return MenuListResponse(
            menu_items=menu_list,
            count=menu_len,
            success=True,
            messages=f'查询成功，总计{menu_len}条数据'
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'菜品获取服务失败: {e}')


@app.post('/chat', response_model=ChatResponse)
async def chat_with_robot(request: ChatRequest):
    try:
        logger.info('调用chat接口')
        result = smart_chat(request.query)
        if isinstance(result, dict) and 'recommendation' in result and 'menu_ids' in result:
            return ChatResponse(
                success=True,
                query=request.query,
                recommendation=result["recommendation"],
                menu_ids=result["menu_ids"]
            )
        else:
            return ChatResponse(
                success=True,
                query=request.query,
                response=str(result)
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'对话服务失败{e}')

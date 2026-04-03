"""
高德地图工具模块

该模块提供高德地图的API调用功能，
用于获取地图上的地点信息、路线规划等
"""
import logging
import os
from dataclasses import dataclass

import requests
from dotenv import load_dotenv
from requests import RequestException
from requests.adapters import HTTPAdapter
from urllib3 import Retry

logging.basicConfig(level=logging.INFO,format='%(asctime)s - %(levelname)s - %(message)s'
                    ,force=True)
logger = logging.getLogger(__name__)

load_dotenv()


@dataclass
class Config:
    API_KEY = os.getenv('AMAP_API_KEY')
    MERCHANT_LONGITUDE = os.getenv('MERCHANT_LONGITUDE')
    MERCHANT_LATITUDE = os.getenv('MERCHANT_LATITUDE')
    DELIVERY_RADIUS = int(os.getenv('DELIVERY_RADIUS'))
    DEFAULT_PATH_MODE = os.getenv('DEFAULT_PATH_MODE')

    def __post_init__(self):
        # 通过dataclass修饰的类在init调用完成后自动调用
        if not self.API_KEY:
            logger.error('api_key获取失败')
            raise ValueError('amap api_key get error')


MODE_MAPPING = {
    "1": "walking",
    "2": "bicycling",
    "3": "driving",
}
config = Config()


def create_session_with_retries():
    session = requests.Session()
    retry_policy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504]
    )

    adapter = HTTPAdapter(max_retries=retry_policy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    return session


def safe_request(url: str, param):
    session = create_session_with_retries()

    try:
        response = session.get(url=url, params=param, timeout=10)
        # 检查code 是否合理
        response.raise_for_status()
        return response.json()
    except requests.exceptions.SSLError:
        # https方式用错
        try:
            http_url = url.replace('https://', 'http://')
            response = session.get(http_url, params=param)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise RequestException(f'HTTP请求失败{e}')
    except Exception as e:
        logger.error(f'请求错误{e}')
        raise RuntimeError('请求url失败')


def geocode_address(address: str):
    # 将地址转为经纬度信息
    base_url = 'https://restapi.amap.com/v3/geocode/geo'

    param = {
        'key': config.API_KEY,
        'address': address,
    }

    response = safe_request(base_url, param)
    if response['status'] == '1' and int(response['count']) > 0:
        location = response['geocodes'][0]['location']
        formatted_address = response['geocodes'][0]['formatted_address']
        return {
            'formatted_address': formatted_address,
            'location': location,
            'status': True
        }

    return {
        'status': False,
        'message': '解析地理位置失败'
    }


def calculate_cost(start_code, end_code, path_module='2'):
    try:
        path_mode = MODE_MAPPING[path_module]

        mode_url = {
            "walking": 'https://restapi.amap.com/v5/direction/walking',
            "bicycling": 'https://restapi.amap.com/v5/direction/electrobike',
            "driving": 'https://restapi.amap.com/v5/direction/driving',
        }

        param = {
            'key': config.API_KEY,
            'origin': start_code,
            'destination': end_code
        }
        if path_mode == 'driving':
            param["show_fields"] = "cost"

        response = safe_request(url=mode_url[path_mode], param=param)
        # 七星
        if response['status'] == '1':
            distance = response['route']['paths'][0]['distance']
            if path_mode == 'bicycling':
                cost = response['route']['paths'][0]['duration']
            else:
                cost = response['route']['paths'][0]['cost']['duration']

            return {
                'status': True,
                'distance': distance,
                'duration': cost
            }

        return {
            'status': False,
            'messages': f'获取{path_mode}花费失败...'
        }
    except Exception as e:
        raise RuntimeError(f'获取路径花费异常{e}')


def check_delivery_range(address: str, path_module='2'):
    end_info = geocode_address(address)
    if not end_info['status']:
        return end_info

    end_point = end_info['location']
    start_point = f'{config.MERCHANT_LONGITUDE},{config.MERCHANT_LATITUDE}'

    # 计算花费信息
    cost = calculate_cost(start_point, end_point, path_module)
    if not cost['status']:
        return cost

    distance = int(cost['distance'])
    in_range = distance <= config.DELIVERY_RADIUS
    distance_km = round(distance / 1000, 2)
    return {
        "status": "success",
        "in_range": in_range,
        "distance": distance_km,
        "duration": cost['duration'],
        "formatted_address": end_info['formatted_address'],
        "message": (
            f"配送地址：{end_info['formatted_address']}\n"
            f"配送距离：{distance_km:.2f}公里\n"
            f"配送状态：{'在配送范围内' if in_range else '超出配送范围'}"
        )
    }


if __name__ == '__main__':
    # print(geocode_address('成都银泰城'))

    # print(calculate_cost('成都市双流区长冶南阳御龙府2期', '成都银泰城',path_module='3'))
    print(check_delivery_range('成都市武侯区美年广场'))

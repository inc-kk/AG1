"""
智能点餐助手 启动脚本

启动uvicorn web服务器
"""
import uvicorn

def main():
    try:
        uvicorn.run(
            app='api.main:app',
            host='127.0.0.1',
            port=8000,
            reload=True
        )
    except Exception as e :
        print(f'启动失败:{e}')


if __name__ == '__main__':
    main()
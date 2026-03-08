# -*- coding: utf-8 -*-
"""
贵金属价格抓取核心（最终版：休市保留最后一次有效价格）
- 精准解析Au9999/AuT+D/PT9995等品种价格
- 休市时读取本地缓存的最后一次有效价格
- 兼容接口成功/失败返回格式
"""
import requests
import os
import logging
import datetime
import json
from dotenv import load_dotenv

# 配置日志
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - 抓取模块 - %(message)s")
logger = logging.getLogger("gold_crawler")

# 加载环境变量
load_dotenv()
TANSHOU_API_CODE = os.getenv("TANSHOU_API_CODE", "")
API_HOST = "https://tsgold2.market.alicloudapi.com"
API_PATH = "/shgold"
DEFAULT_API_URL = f"{API_HOST}{API_PATH}"

# 价格缓存文件路径
CACHE_FILE = "gold_price_cache.json"
CONFIG_FILE = "config.json"

def get_api_url():
    """获取API地址（优先读取配置文件）"""
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                return config.get("apiUrl", DEFAULT_API_URL)
    except Exception as e:
        logger.warning(f"读取配置文件失败，使用默认API地址: {str(e)}")
    return DEFAULT_API_URL

def is_trading_day():
    """判断是否为交易日（周六/周日休市）"""
    weekday = datetime.datetime.now().weekday()
    return weekday not in [5, 6]

def save_price_cache(price_data):
    """保存价格到本地缓存"""
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            cache_data = {
                "update_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "price_data": price_data
            }
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
        logger.info(f"价格已保存到本地缓存：{CACHE_FILE}")
    except Exception as e:
        logger.error(f"保存价格缓存失败：{str(e)}")

def load_price_cache():
    """从本地缓存读取最后一次有效价格"""
    if not os.path.exists(CACHE_FILE):
        logger.warning("本地价格缓存文件不存在，返回默认值")
        return {
            "core_gold_price": "暂无数据",
            "gold_sale": "暂无数据",
            "gold_buy": "暂无数据",
            "core_platinum_price": "暂无数据",
            "core_silver_price": "暂无数据"
        }
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache_data = json.load(f)
        logger.info(f"从本地缓存读取价格（缓存时间：{cache_data['update_time']}）")
        return cache_data["price_data"]
    except Exception as e:
        logger.error(f"读取价格缓存失败：{str(e)}")
        return {
            "core_gold_price": "暂无数据",
            "gold_sale": "暂无数据",
            "gold_buy": "暂无数据",
            "core_platinum_price": "暂无数据",
            "core_silver_price": "暂无数据"
        }

def check_threshold(price_data):
    """
    检查价格是否触发阈值
    返回: (bool, str) -> (是否触发, 告警内容)
    """
    try:
        gold_price_str = price_data.get("core_gold_price", "0")
        if gold_price_str == "暂无数据" or gold_price_str == "未知":
            return False, ""
        
        gold_price = float(gold_price_str)
        
        # 重新加载配置（支持热更新）
        load_dotenv(override=True)
        upper = float(os.getenv("GOLD_BUYBACK_UPPER", 1150.0))
        lower = float(os.getenv("GOLD_BUYBACK_LOWER", 1130.0))
        
        if gold_price >= upper:
            return True, f"📈 黄金价格上涨触发告警！\n当前价格：{gold_price}元/克\n高于阈值：{upper}元/克"
        elif gold_price <= lower:
            return True, f"📉 黄金价格下跌触发告警！\n当前价格：{gold_price}元/克\n低于阈值：{lower}元/克"
            
        return False, ""
    except Exception as e:
        logger.error(f"阈值检查失败: {str(e)}")
        return False, ""

def get_gold_silver_price():
    """核心抓取函数（休市保留最后一次有效价格）"""
    if not is_trading_day():
        cache_price = load_price_cache()
        return {
            "code": 200,
            "msg": "当前为休市时间，展示最后一次有效价格",
            "data": cache_price
        }

    if not TANSHOU_API_CODE:
        logger.error("未配置阿里云探数API的APPCODE（TANSHOU_API_CODE）")
        return {"code":500, "msg":"未配置API密钥", "data":{}}

    headers = {"Authorization": f"APPCODE {TANSHOU_API_CODE}"}
    api_url = get_api_url()
    try:
        logger.info(f"开始抓取贵金属价格（接口：{api_url}）...")
        # verify=True is the default, ensuring SSL verification
        resp = requests.get(api_url, headers=headers, timeout=15)
        resp.raise_for_status()
        raw_data = resp.json()
        logger.info(f"阿里云接口原始返回数据：{raw_data}")

        if raw_data.get("code") != 1:
            err_msg = raw_data.get("msg", "接口查询失败")
            logger.error(f"接口返回失败：{err_msg}")
            cache_price = load_price_cache()
            return {
                "code": 500,
                "msg": f"接口查询失败，展示缓存价格：{err_msg}",
                "data": cache_price
            }

        result_data = {}
        data_list = raw_data.get("data", {}).get("list", {})
        
        # 解析黄金9999
        au9999 = data_list.get("Au9999", {})
        result_data["core_gold_price"] = au9999.get("price", "未知")
        result_data["gold_sale"] = au9999.get("sellprice", "未知")
        result_data["gold_buy"] = au9999.get("buyprice", "未知")
        
        # 解析黄金延期AuT+D（备用）
        autd = data_list.get("AuT+D", {})
        if result_data["core_gold_price"] == "未知":
            result_data["core_gold_price"] = autd.get("price", "未知")
        
        # 解析铂金9995
        pt9995 = data_list.get("PT9995", {})
        result_data["core_platinum_price"] = pt9995.get("price", "未知")
        
        # 白银/钯金（接口暂未返回）
        result_data["core_silver_price"] = "接口暂未提供白银数据"
        result_data["silver_sale"] = "接口暂未提供白银数据"
        result_data["core_palladium_price"] = "接口暂未提供钯金数据"

        save_price_cache(result_data)
        logger.info("阿里云接口价格抓取成功")
        return {
            "code": 200,
            "msg": "抓取成功（阿里云shgold接口）",
            "data": result_data
        }

    except requests.exceptions.Timeout:
        logger.error("阿里云接口请求超时（网络/服务器问题）")
        cache_price = load_price_cache()
        return {"code":500, "msg":"接口请求超时，展示缓存价格", "data":cache_price}
    except requests.exceptions.HTTPError as e:
        err_code = e.response.status_code
        err_msg = {
            401: "AppCode无效/过期",
            403: "接口无调用权限（未订阅/欠费）",
            404: "接口地址错误",
            500: "服务器内部错误"
        }.get(err_code, f"HTTP错误{err_code}")
        logger.error(f"阿里云接口错误：{err_msg}")
        cache_price = load_price_cache()
        return {"code":500, "msg":f"接口请求失败，展示缓存价格：{err_msg}", "data":cache_price}
    except ValueError:
        logger.error("阿里云接口返回非JSON数据")
        cache_price = load_price_cache()
        return {"code":500, "msg":"接口返回数据格式异常，展示缓存价格", "data":cache_price}
    except Exception as e:
        logger.error(f"抓取失败：{str(e)[:50]}", exc_info=True)
        cache_price = load_price_cache()
        return {"code":500, "msg":f"抓取失败，展示缓存价格：{str(e)[:50]}", "data":cache_price}

if __name__ == "__main__":
    test_result = get_gold_silver_price()
    print("===== 阿里云接口测试结果 =====")
    print("状态码：", test_result["code"])
    print("提示信息：", test_result["msg"])
    print("抓取到的价格数据：", test_result["data"])
    
    # 测试阈值检查
    is_alert, msg = check_threshold(test_result["data"])
    print(f"阈值检查结果：{is_alert}")
    if is_alert:
        print(f"告警内容：\n{msg}")

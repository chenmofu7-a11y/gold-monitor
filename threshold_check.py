# -*- coding: utf-8 -*-
"""
价格阈值判断脚本（适配动态配置）
"""
import os
import json
import logging
from dotenv import load_dotenv
from wechat_push import send_wechat_alert

# 配置日志
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - 阈值判断 - %(message)s")
logger = logging.getLogger("threshold_check")

# 加载环境变量（基础阈值）
load_dotenv()
# 黄金阈值
GOLD_BUYBACK_UPPER = float(os.getenv("GOLD_BUYBACK_UPPER", 1150.0))
GOLD_BUYBACK_LOWER = float(os.getenv("GOLD_BUYBACK_LOWER", 1130.0))
GOLD_SALE_UPPER = float(os.getenv("GOLD_SALE_UPPER", 1160.0))
GOLD_SALE_LOWER = float(os.getenv("GOLD_SALE_LOWER", 1140.0))
# 白银阈值
SILVER_BUYBACK_UPPER = float(os.getenv("SILVER_BUYBACK_UPPER", 22.0))
SILVER_BUYBACK_LOWER = float(os.getenv("SILVER_BUYBACK_LOWER", 20.0))
SILVER_SALE_UPPER = float(os.getenv("SILVER_SALE_UPPER", 23.0))
SILVER_SALE_LOWER = float(os.getenv("SILVER_SALE_LOWER", 21.0))

# 配置文件路径
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

def read_config():
    """读取动态配置（config.json）"""
    if not os.path.exists(CONFIG_PATH):
        logger.warning("config.json不存在，使用默认配置")
        return {
            "alert_template": "⚠️ {metal}价格告警：当前价{price}元/克，突破阈值{threshold}！",
            "monitor_metals": ["黄金", "白银"]
        }
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def check_price_threshold(price_data, config=None):
    """
    核心判断函数
    :param price_data: 抓取的价格数据
    :param config: 动态配置（可选）
    :return: 判断结果
    """
    # 读取配置
    if config is None:
        config = read_config()
    alert_template = config.get("alert_template", "⚠️ {metal}价格告警：当前价{price}元/克，突破阈值{threshold}！")
    monitor_metals = config.get("monitor_metals", ["黄金", "白银"])

    # 初始化告警列表
    alert_messages = []
    logger.info(f"开始判断阈值，监控品种：{monitor_metals}")

    # 1. 黄金判断（仅监控选中品种）
    if "黄金" in monitor_metals:
        gold_buyback = price_data.get("core_gold_price", "未知")
        if gold_buyback != "未知":
            try:
                gold_buyback = float(gold_buyback)
                # 高于上限
                if gold_buyback > GOLD_BUYBACK_UPPER:
                    msg = alert_template.format(
                        metal="黄金", price=gold_buyback, threshold=GOLD_BUYBACK_UPPER
                    )
                    alert_messages.append(msg)
                # 低于下限
                elif gold_buyback < GOLD_BUYBACK_LOWER:
                    msg = alert_template.format(
                        metal="黄金", price=gold_buyback, threshold=GOLD_BUYBACK_LOWER
                    )
                    alert_messages.append(msg)
            except ValueError:
                logger.error(f"黄金价格格式错误：{gold_buyback}")

    # 2. 白银判断（仅监控选中品种）
    if "白银" in monitor_metals:
        silver_buyback = price_data.get("core_silver_price", "未知")
        if silver_buyback != "未知":
            try:
                silver_buyback = float(silver_buyback)
                if silver_buyback > SILVER_BUYBACK_UPPER:
                    msg = alert_template.format(
                        metal="白银", price=silver_buyback, threshold=SILVER_BUYBACK_UPPER
                    )
                    alert_messages.append(msg)
                elif silver_buyback < SILVER_BUYBACK_LOWER:
                    msg = alert_template.format(
                        metal="白银", price=silver_buyback, threshold=SILVER_BUYBACK_LOWER
                    )
                    alert_messages.append(msg)
            except ValueError:
                logger.error(f"白银价格格式错误：{silver_buyback}")

    # 触发推送
    if alert_messages:
        final_msg = "\n".join(alert_messages)
        logger.info(f"触发{len(alert_messages)}条告警，开始推送...")
        push_result = send_wechat_alert(price_data, final_msg)
        return {"code":200, "msg":f"触发{len(alert_messages)}条告警，推送结果：{push_result['msg']}"}
    else:
        logger.info("所有价格未触发阈值，无需推送")
        return {"code":200, "msg":"所有价格未触发阈值，无需推送"}

# 测试判断（Trae中运行验证）
if __name__ == "__main__":
    test_data = {"core_gold_price":"1155", "core_silver_price":"21"}
    print(check_price_threshold(test_data))
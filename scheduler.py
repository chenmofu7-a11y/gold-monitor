# -*- coding: utf-8 -*-
"""
定时任务调度器（每3分钟执行一次价格抓取）
"""
import os
import logging
import json
from apscheduler.schedulers.blocking import BlockingScheduler
from gold_monitor import get_gold_silver_price, check_threshold
from dotenv import load_dotenv

# 配置日志
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - 抓取模块 - %(message)s")
logger = logging.getLogger("scheduler")

# 加载环境变量
load_dotenv()
WECHAT_WEBHOOK_URL = os.getenv("WECHAT_WEBHOOK_URL", "")
CONFIG_FILE = "config.json"

def get_cron_seconds():
    """获取抓取间隔（秒）"""
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                return int(config.get("cronSeconds", 180)) # 默认3分钟
    except Exception as e:
        logger.warning(f"读取配置文件失败，使用默认间隔: {str(e)}")
    return 180

def main_job():
    """定时任务主函数"""
    logger.info("开始执行定时抓取任务...")
    result = get_gold_silver_price()
    logger.info(f"定时任务执行结果：{result}")

    # 仅当抓取成功时进行阈值检查和推送
    if result["code"] == 200:
        is_alert, alert_msg = check_threshold(result['data'])
        
        if is_alert and WECHAT_WEBHOOK_URL:
            try:
                import requests
                data = {
                    "msgtype": "text",
                    "text": {
                        "content": alert_msg
                    }
                }
                requests.post(WECHAT_WEBHOOK_URL, json=data, timeout=10)
                logger.info(f"触发阈值告警，企微推送成功：{alert_msg}")
            except Exception as e:
                logger.error(f"企微推送失败：{str(e)}")
        elif is_alert and not WECHAT_WEBHOOK_URL:
            logger.warning("触发阈值告警，但未配置企微Webhook，无法推送")
        else:
            logger.info("当前价格未触发阈值告警")

if __name__ == "__main__":
    if not WECHAT_WEBHOOK_URL:
        logger.error("未配置企微Webhook地址（WECHAT_WEBHOOK_URL）")

    scheduler = BlockingScheduler()
    # 动态获取间隔
    interval_seconds = get_cron_seconds()
    
    # 使用interval触发器，按秒执行
    scheduler.add_job(main_job, "interval", seconds=interval_seconds)
    logger.info(f"定时任务已启动！执行间隔：{interval_seconds}秒")
    print(f"定时任务已启动！执行间隔：{interval_seconds}秒")
    print("按Ctrl+C停止任务")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("定时任务已手动停止")
        print("定时任务已停止")

# -*- coding: utf-8 -*-
import requests
import os
import logging
from dotenv import load_dotenv
from datetime import datetime

# 配置日志（Trae中可查看推送日志）
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - 企微推送 - %(message)s")
logger = logging.getLogger("wechat_alert")

# 加载环境变量
load_dotenv()

# 支持多个企微机器人（逗号分隔）
def get_wechat_urls():
    url_str = os.getenv("WECHAT_WEBHOOK_URL", "")
    urls = [url.strip() for url in url_str.split(",") if url.strip()]
    if not urls:
        logger.error("未配置企微Webhook地址（WECHAT_WEBHOOK_URL）")
    return urls

WECHAT_URLS = get_wechat_urls()

# 贵金属映射（容错）
METAL_MAP = {
    "XAU": "现货黄金",
    "XAG": "现货白银",
    "XPT": "现货铂金",
    "XPD": "现货钯金",
    "core_gold": "核心黄金",
    "core_silver": "核心白银"
}
REVERSE_METAL_MAP = {v: k for k, v in METAL_MAP.items()}

def send_wechat_alert(price_data, alert_msg="价格监控告警"):
    """
    推送价格告警到企微
    :param price_data: 价格字典（含core_gold_price等字段）
    :param alert_msg: 告警提示
    :return: 推送结果
    """
    if not WECHAT_URLS:
        return {"code":500, "msg":"未配置企微Webhook地址"}

    # 拼接Markdown内容
    price_text = ""
    # 核心价格（优先展示）
    core_gold = price_data.get("core_gold_price", "未知")
    core_silver = price_data.get("core_silver_price", "未知")
    if core_gold != "未知" or core_silver != "未知":
        price_text += f"### 🎯 核心回收价\n"
        price_text += f"- 黄金：{core_gold} 元/克\n"
        price_text += f"- 白银：{core_silver} 元/克\n\n"

    # 扩展品种（铂金/钯金）
    core_platinum = price_data.get("core_platinum_price", "未知")
    core_palladium = price_data.get("core_palladium_price", "未知")
    if core_platinum != "未知":
        price_text += f"- 铂金：{core_platinum} 元/克\n"
    if core_palladium != "未知":
        price_text += f"- 钯金：{core_palladium} 元/克\n\n"

    # 最终推送内容
    content = f"""### 💎 贵金属价格告警
{price_text if price_text else "⚠️ 暂无价格数据"}
### ⚠️ 告警提示
{alert_msg}
### 🕒 更新时间
{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
### 📊 数据来源
阿里云探数API
"""

    # 推送数据（Markdown格式）
    data = {
        "msgtype": "markdown",
        "markdown": {"content": content}
    }

    # 多机器人推送
    results = []
    success_count = 0
    for idx, url in enumerate(WECHAT_URLS):
        try:
            logger.info(f"推送第{idx+1}个企微机器人...")
            resp = requests.post(url, json=data, timeout=10, verify=False)
            resp.raise_for_status()
            res_json = resp.json()
            if res_json.get("errcode") == 0:
                results.append(f"第{idx+1}个：推送成功")
                success_count += 1
            else:
                results.append(f"第{idx+1}个：失败（{res_json.get('errmsg')}）")
        except Exception as e:
            err_msg = f"第{idx+1}个：异常（{str(e)[:50]}）"
            results.append(err_msg)
            logger.error(err_msg, exc_info=True)

    return {
        "code":200 if success_count > 0 else 500,
        "msg":"\n".join(results),
        "success_count": success_count,
        "total_count": len(WECHAT_URLS)
    }

# 测试推送（Trae中运行验证）
if __name__ == "__main__":
    test_data = {"core_gold_price":"1150", "core_silver_price":"22"}
    print(send_wechat_alert(test_data, "测试推送"))
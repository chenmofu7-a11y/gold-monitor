# -*- coding: utf-8 -*-
"""
H5可视化配置服务
"""
from flask import Flask, render_template, request, jsonify
import os
import json
import sqlite3
import datetime
from gold_monitor import get_gold_silver_price
from dotenv import load_dotenv, set_key
from supabase import create_client, Client

app = Flask(__name__)
load_dotenv()
CONFIG_FILE = "config.json"

# Supabase Configuration
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# Initialize Supabase client
supabase: Client = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        print(f"Supabase connection failed: {e}")

# 初始化配置
if not os.path.exists(CONFIG_FILE):
    default_config = {
        "wechatWebhook": os.getenv("WECHAT_WEBHOOK_URL", ""),
        "cronExpression": "*/3 * * * *",
        "aliases": []
    }
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(default_config, f, ensure_ascii=False, indent=2)

@app.route("/")
def index():
    """H5首页"""
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)
    return render_template("index.html", config=config)

@app.route("/settings")
def settings():
    """Settings Page"""
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)
    return render_template("settings.html", config=config)

@app.route("/save-config", methods=["POST"])
def save_config():
    """保存配置"""
    try:
        data = request.get_json()
        
        # Merge with existing config to prevent overwriting unprovided fields
        current_config = {}
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    current_config = json.load(f)
            except:
                pass
        
        current_config.update(data)
        
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(current_config, f, ensure_ascii=False, indent=2)
        
        # 更新.env
        set_key(".env", "WECHAT_WEBHOOK_URL", current_config.get("wechatWebhook", ""))
        # Also update legacy key if present or new key
        set_key(".env", "WECHAT_WEBHOOK_URL", current_config.get("wechat_webhook", current_config.get("wechatWebhook", "")))
        
        return jsonify({"success": True, "msg": "保存成功"})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})

@app.route("/test-push", methods=["POST"])
def test_push():
    """测试企微推送"""
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
        webhook = config.get("wechatWebhook", "")
        if not webhook:
            # Fallback to wechat_webhook if legacy
            webhook = config.get("wechat_webhook", "")
            
        if not webhook:
            return jsonify({"success": False, "msg": "未配置企微Webhook"})
        
        import requests
        data = {
            "msgtype": "text",
            "text": {"content": "贵金属监控系统测试推送 ✅"}
        }
        resp = requests.post(webhook, json=data, timeout=10)
        if resp.status_code == 200:
            return jsonify({"success": True, "msg": "推送成功"})
        else:
            return jsonify({"success": False, "msg": f"推送失败，状态码：{resp.status_code}"})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})

@app.route("/get-price", methods=["GET"])
def get_price():
    """获取当前价格"""
    result = get_gold_silver_price()
    return jsonify(result)

# --- User Favorites API (Supabase) ---

@app.route("/api/favorites", methods=["GET"])
def get_favorites():
    """Get user favorite list"""
    uid = request.args.get("uid")
    if not uid:
        return jsonify({"success": False, "msg": "Missing UID"})
    
    if not supabase:
        return jsonify({"success": False, "msg": "Supabase not configured"})

    try:
        # Supabase查询（逻辑删除过滤+排序）
        response = supabase.table('user_favorites') \
            .select('id, goods_id, goods_name, sort') \
            .eq('uid', uid) \
            .eq('is_deleted', 0) \
            .order('sort', desc=False) \
            .execute()
        
        # Map Supabase response to frontend format
        favorites = [{"id": item['goods_id'], "goods_id": item['goods_id'], "goods_name": item['goods_name'], "sort": item['sort']} for item in response.data]
        return jsonify({"success": True, "data": favorites})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})

@app.route("/api/favorites/add", methods=["POST"])
def add_favorite():
    """Add user favorite"""
    data = request.get_json()
    uid = data.get("uid")
    goods_id = data.get("goods_id") or data.get("goodsId")
    goods_name = data.get("goods_name") or data.get("goodsName")
    
    if not all([uid, goods_id, goods_name]):
        return jsonify({"success": False, "msg": "Missing parameters"})
        
    if not supabase:
        return jsonify({"success": False, "msg": "Supabase not configured"})

    try:
        # Check if already exists (active or soft-deleted)
        exist = supabase.table('user_favorites') \
            .select('id, is_deleted') \
            .eq('uid', uid) \
            .eq('goods_id', goods_id) \
            .execute()
        
        if exist.data:
            # If exists, update is_deleted = 0
            supabase.table('user_favorites') \
                .update({"is_deleted": 0, "goods_name": goods_name}) \
                .eq('id', exist.data[0]['id']) \
                .execute()
        else:
            # Insert new
            supabase.table('user_favorites').insert({
                "uid": uid,
                "goods_id": goods_id,
                "goods_name": goods_name
            }).execute()
            
        return jsonify({"success": True, "msg": "Added successfully"})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})

@app.route("/api/favorites/delete", methods=["POST"])
def delete_favorite():
    """Delete user favorite (soft delete)"""
    data = request.get_json()
    uid = data.get("uid")
    goods_id = data.get("goods_id") or data.get("goodsId")
    
    if not uid or not goods_id:
        return jsonify({"success": False, "msg": "Missing parameters"})
    
    if not supabase:
        return jsonify({"success": False, "msg": "Supabase not configured"})

    try:
        # 逻辑删除（大厂不建议物理删除）
        supabase.table('user_favorites') \
            .update({"is_deleted": 1}) \
            .eq('uid', uid) \
            .eq('goods_id', goods_id) \
            .execute()
        return jsonify({"success": True, "msg": "Deleted successfully"})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})

@app.route("/api/favorites/reorder", methods=["POST"])
def reorder_favorites():
    """Reorder user favorites"""
    data = request.get_json()
    uid = data.get("uid")
    goods_ids = data.get("goods_ids") # List of goods_id in new order
    
    if not uid or not goods_ids:
        return jsonify({"success": False, "msg": "Missing parameters"})
    
    if not supabase:
        return jsonify({"success": False, "msg": "Supabase not configured"})

    try:
        # 批量更新排序
        for index, goods_id in enumerate(goods_ids):
            supabase.table('user_favorites') \
                .update({"sort": index}) \
                .eq('uid', uid) \
                .eq('goods_id', goods_id) \
                .execute()
        return jsonify({"success": True, "msg": "Reordered successfully"})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host="0.0.0.0", port=port, debug=False)

# Expose app object for Gunicorn
application = app

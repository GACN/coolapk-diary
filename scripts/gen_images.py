#!/usr/bin/env python3
"""
酷安日记配图生成脚本

使用 gpt-image-2 模型生成 ip_illustration 风格配图。
需要设置环境变量 ZHENZHEN_API_KEY（贞贞API密钥）。

用法:
    # 设置 API Key
    export ZHENZHEN_API_KEY="your-api-key-here"

    # 运行（交互式）
    python3 gen_images.py

    # 或者传入自定义提示词 JSON
    python3 gen_images.py --items prompts.json --output ./output/
"""

import json
import time
import os
import sys
import argparse
import urllib.request
from typing import List, Tuple, Optional

# ─── 配置 ──────────────────────────────────────────────────

BASE_URL = os.environ.get("ZHENZHEN_BASE_URL", "https://ai.t8star.org")
MODEL = os.environ.get("ZHENZHEN_IMAGE_MODEL", "gpt-image-2")
QUALITY = os.environ.get("ZHENZHEN_IMAGE_QUALITY", "auto")
SIZE = os.environ.get("ZHENZHEN_IMAGE_SIZE", "1024x1024")

# ─── 风格锁定词（核心）──────────────────────────────────────

STYLE = (
    "EXTREMELY cute mini pen-doodle illustration, tiny chibi subject on a large "
    "pure-white page, naive dot-eye face, rough black ink contour, visibly hand-drawn "
    "line jitter, uneven stroke character, micro-hesitations, frequent tiny contour "
    "breaks and incomplete closures, imperfect pen control, simple clean flat color "
    "fills, very light fill misregistration, messy-cute and childlike, sparse "
    "article-relevant micro-scene."
)

CHARACTER = (
    "A 25-year-old Chinese male with short black hair, wearing a black t-shirt, "
    "tiny chibi proportions, dot eyes, simple blush on cheeks."
)

# ─── API 调用 ──────────────────────────────────────────────

def get_api_key() -> str:
    """从环境变量获取 API Key"""
    key = os.environ.get("ZHENZHEN_API_KEY", "")
    if not key:
        # 尝试从配置文件读取
        key_file = os.path.expanduser("~/tmp/.api_key")
        if os.path.exists(key_file):
            key = open(key_file).read().strip()
    if not key:
        print("ERROR: 未找到 API Key")
        print("请设置环境变量: export ZHENZHEN_API_KEY='your-key'")
        print("或确保 ~/tmp/.api_key 文件存在")
        sys.exit(1)
    return key


def submit_image_task(prompt: str, api_key: str) -> Optional[str]:
    """提交异步图片生成任务，返回 task_id"""
    payload = json.dumps({
        "model": MODEL,
        "prompt": prompt[:1500],
        "n": 1,
        "size": SIZE,
        "quality": QUALITY
    }).encode()

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }

    req = urllib.request.Request(
        f"{BASE_URL}/v1/images/generations?async=true",
        data=payload,
        headers=headers
    )

    try:
        resp = urllib.request.urlopen(req, timeout=60)
        result = json.loads(resp.read().decode())
        return result.get("task_id")
    except Exception as e:
        print(f"  提交失败: {e}")
        return None


def poll_task(task_id: str, api_key: str, max_attempts: int = 30) -> Optional[str]:
    """轮询任务状态，返回图片 URL"""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }

    for attempt in range(max_attempts):
        time.sleep(10)
        try:
            req = urllib.request.Request(
                f"{BASE_URL}/v1/images/tasks/{task_id}",
                headers=headers
            )
            resp = urllib.request.urlopen(req, timeout=30)
            data = json.loads(resp.read().decode())
            status = data.get("data", {}).get("status", "UNKNOWN")

            if status == "SUCCESS":
                arr = data.get("data", {}).get("data", {})
                if isinstance(arr, dict):
                    arr = arr.get("data", [])
                if isinstance(arr, list) and arr:
                    img_url = arr[0].get("url", "")
                    if img_url:
                        return img_url
                return None
            elif status in ("FAILED", "ERROR"):
                reason = data.get("data", {}).get("fail_reason", "未知")
                print(f"  失败: {reason}")
                return None

            if attempt % 5 == 0:
                print(f"  等待中... ({status})")

        except Exception as e:
            print(f"  轮询异常: {e}")

    print("  超时")
    return None


def download_image(url: str, output_path: str) -> bool:
    """下载图片到本地"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36"
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        data = urllib.request.urlopen(req, timeout=60).read()
        with open(output_path, "wb") as f:
            f.write(data)
        print(f"  已保存: {output_path} ({len(data)//1024}KB)")
        return True
    except Exception as e:
        print(f"  下载失败: {e}")
        return False


def generate_images(items: List[Tuple[str, str]], output_dir: str) -> dict:
    """
    批量生成图片

    Args:
        items: [(文件名不含后缀, prompt), ...]
        output_dir: 输出目录

    Returns:
        {"ok": [...], "fail": [...]}
    """
    api_key = get_api_key()
    os.makedirs(output_dir, exist_ok=True)

    results = {"ok": [], "fail": []}

    # Step 1: 提交所有任务
    print(f"\n=== 提交 {len(items)} 个图片任务 ===")
    task_ids = []
    for idx, (name, prompt) in enumerate(items, 1):
        tid = submit_image_task(prompt, api_key)
        if tid:
            task_ids.append((idx, name, tid))
            print(f"  [{idx}/{len(items)}] {name}: {tid}")
        else:
            results["fail"].append(name)
            print(f"  [{idx}/{len(items)}] {name}: 提交失败")
        time.sleep(1)

    # Step 2: 轮询等待完成
    print(f"\n=== 等待 {len(task_ids)} 个任务完成 ===")
    for idx, name, tid in task_ids:
        print(f"\n  轮询 {name}...")
        url = poll_task(tid, api_key)
        if url:
            out_path = os.path.join(output_dir, f"{name}.png")
            if download_image(url, out_path):
                results["ok"].append(name)
            else:
                results["fail"].append(name)
        else:
            results["fail"].append(name)

    # Step 3: 汇总
    print(f"\n=== 完成: {len(results['ok'])} 成功, {len(results['fail'])} 失败 ===")
    return results


# ─── 示例数据 ──────────────────────────────────────────────

def get_demo_items() -> List[Tuple[str, str]]:
    """演示用的5张配图提示词"""
    return [
        ("01_酷安观察",
         f"{STYLE} {CHARACTER} lying in bed scrolling phone, "
         "tiny floating notification icons around him (price tags, chat bubbles, "
         "heart icons), cozy warm lamp glow, morning curiosity expression."),

        ("02_热帖1",
         f"{STYLE} {CHARACTER} holding a tiny power bank with a big price tag "
         "showing 599, sweating nervously, surrounded by tiny angry comment bubbles "
         "and price comparison arrows, comedic tension, warm orange tones."),

        ("03_热帖2",
         f"{STYLE} {CHARACTER} sadly walking away from a tiny phone store with "
         "broken glass door, carrying a box of phone accessories, a tiny broken "
         "heart floating above, bittersweet blue-grey tones."),

        ("04_热帖3",
         f"{STYLE} {CHARACTER} sitting on a tiny wooden chair in small office, "
         "looking at phone showing dating app with question marks, tiny countryside "
         "hills visible through window, soft pink and green warm tones."),

        ("05_酷安总结",
         f"{STYLE} {CHARACTER} lying in bed under blanket, phone glowing on face, "
         "tiny floating like icons and comment bubbles around, satisfied smile, "
         "cozy nighttime yellow lamp glow, peaceful."),
    ]


# ─── CLI ───────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="酷安日记配图生成器")
    parser.add_argument("--items", help="提示词 JSON 文件路径")
    parser.add_argument("--output", "-o", default="./output", help="输出目录")
    parser.add_argument("--demo", action="store_true", help="使用内置演示数据")
    args = parser.parse_args()

    if args.items:
        with open(args.items) as f:
            data = json.load(f)
        items = [(d["name"], d["prompt"]) for d in data]
    elif args.demo:
        items = get_demo_items()
    else:
        print("用法:")
        print("  python3 gen_images.py --demo          # 演示模式")
        print("  python3 gen_images.py --items prompts.json  # 自定义提示词")
        print()
        print("提示词 JSON 格式:")
        print(json.dumps([{"name": "01_example", "prompt": "..."}], ensure_ascii=False, indent=2))
        return

    results = generate_images(items, args.output)
    print(f"\n输出目录: {os.path.abspath(args.output)}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
酷安 API 客户端 — 完整版
支持：搜索/浏览/登录/点赞/回复/关注

登录方式：
1. 密码登录：client.login_with_password("手机号", "密码")
2. Cookie 登录：client.set_cookies(uid, username, token)
3. 从 App 提取：client.extract_login_info()

使用方法:
    from coolapk_client import CoolapkClient

    client = CoolapkClient()
    # 密码登录
    ok = client.login_with_password("13800138000", "your_password")
    # 搜索
    results = client.search("小米")
    # 点赞帖子
    client.like_feed("12345678")
    # 回复帖子
    client.reply_feed("12345678", "好文章！")
"""

import subprocess
import requests
import json
import uuid
import re
import time
import random
import base64
import os
from typing import Optional, Dict, List, Any
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
JBCRYPT_JAR = SCRIPT_DIR / "jbcrypt-0.4.jar"
TOKEN_CLASS = "CoolapkToken"


class CoolapkClient:
    """酷安 API 客户端"""

    DEFAULT_DEVICE_CODE = None

    def __init__(self, device_code: str = None, app_version: str = None, app_code: str = None, api_version: str = None):
        self.device_code = device_code or self._generate_device_code()
        self.base_url = "https://api.coolapk.com"
        self.account_url = "https://account.coolapk.com"
        self.app_version = app_version or os.environ.get("COOLAPK_APP_VERSION", "16.2.2")
        self.app_code = app_code or os.environ.get("COOLAPK_APP_CODE", "2605201")
        self.api_version = api_version or os.environ.get("COOLAPK_API_VERSION", "16")
        self.session = requests.Session()
        self._setup_headers()
        self._sessid = None

    # ─── 登录 ──────────────────────────────────────────────

    def login_with_password(self, phone: str, password: str) -> bool:
        """用手机号+密码登录酷安

        流程源自 c001apk 逆向分析：
        1. GET /auth/login → 取 SESSID + requestHash
        2. GET /auth/loginByCoolApk → 更新 requestHash
        3. POST /auth/loginByCoolApk → 提交登录表单
        4. 从 Set-Cookie 提取 uid/username/token
        """
        # Step 1: 预登录，获取 SESSID 和 requestHash
        resp1 = self.session.get(
            f"{self.account_url}/auth/login",
            params={"type": "mobile"},
            headers={
                "User-Agent": "Mozilla/5.0 (Linux; Android 13; Generic) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "X-Requested-With": "com.coolapk.market",
                "X-App-Id": "com.coolapk.market",
            },
            timeout=15,
        )
        sessid = self._extract_sessid(resp1)
        if not sessid:
            raise Exception("无法获取 SESSID cookie")
        self._sessid = sessid
        request_hash = self._extract_request_hash(resp1.text)

        # Step 2: 获取登录参数页
        resp2 = self.session.get(
            f"{self.account_url}/auth/loginByCoolApk",
            headers={
                "User-Agent": "Mozilla/5.0 (Linux; Android 13; Generic) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,*/*",
                "X-Requested-With": "com.coolapk.market",
                "X-App-Id": "com.coolapk.market",
                "Cookie": f"{sessid}; forward=https://www.coolapk.com",
            },
            timeout=15,
        )
        request_hash = self._extract_request_hash(resp2.text) or request_hash

        # Step 3: 提交登录
        login_data = {
            "submit": "1",
            "randomNumber": self._random_number(),
            "requestHash": request_hash or "",
            "login": phone,
            "password": password,
            "captcha": "",
            "code": "",
        }

        resp3 = self.session.post(
            f"{self.account_url}/auth/loginByCoolApk",
            data=login_data,
            headers={
                "User-Agent": "Mozilla/5.0 (Linux; Android 13; Generic) AppleWebKit/537.36",
                "X-Requested-With": "XMLHttpRequest",
                "Content-Type": "application/x-www-form-urlencoded",
                "X-App-Id": "com.coolapk.market",
                "Cookie": f"{sessid}; forward=https://www.coolapk.com",
            },
            timeout=15,
        )

        # Step 4: 从 Set-Cookie 提取 uid/username/token
        uid = None
        username = None
        token = None
        for cookie_name, cookie_val in self.session.cookies.items():
            if cookie_name == "uid":
                uid = cookie_val
            elif cookie_name == "username":
                username = cookie_val
            elif cookie_name == "token":
                token = cookie_val

        if uid and username and token:
            self.session.cookies.set("uid", uid, domain=".coolapk.com")
            self.session.cookies.set("username", username, domain=".coolapk.com")
            self.session.cookies.set("token", token, domain=".coolapk.com")
            return True

        # 可能触发了图形验证码
        try:
            resp_json = resp3.json()
            if resp_json.get("status") != 1:
                msg = resp_json.get("message", "登录失败")
                raise Exception(f"登录失败: {msg}")
        except json.JSONDecodeError:
            pass

        return False

    def set_cookies(self, uid: str, username: str, token: str):
        """直接设置登录 Cookie（从 shared_prefs 提取的）"""
        self.session.cookies.set("uid", uid, domain=".coolapk.com")
        self.session.cookies.set("username", username, domain=".coolapk.com")
        self.session.cookies.set("token", token, domain=".coolapk.com")

    def extract_login_info(self) -> Optional[Dict[str, str]]:
        """从酷安 App 自动提取登录凭证（需要 root）"""
        try:
            result = subprocess.run(
                ["su", "-c", "cat /data/data/com.coolapk.market/shared_prefs/*.xml"],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode != 0:
                return None
            content = result.stdout
            uid_m = re.search(r'name="uid"[^>]*value="(\d+)"', content)
            uname_m = re.search(r'name="username"[^>]*value="([^"]+)"', content)
            token_m = re.search(r'name="token"[^>]*value="([^"]+)"', content)
            if uid_m and uname_m and token_m:
                return {"uid": uid_m.group(1), "username": uname_m.group(1), "token": token_m.group(1)}
        except Exception:
            pass
        return None

    def load_cookies_from_env_file(self, path: str = None) -> bool:
        """从 .coolapk_cookie.env 加载 Cookie。

        文件格式：
        COOLAPK_UID=...
        COOLAPK_USERNAME=...
        COOLAPK_TOKEN=...
        """
        env_path = Path(path) if path else SCRIPT_DIR.parent / ".coolapk_cookie.env"
        if not env_path.exists():
            return False
        vals = {}
        for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line or line.strip().startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip()
        uid = vals.get("COOLAPK_UID")
        username = vals.get("COOLAPK_USERNAME")
        token = vals.get("COOLAPK_TOKEN")
        if uid and username and token:
            self.set_cookies(uid, username, token)
            return True
        return False

    def is_logged_in(self) -> bool:
        """检查是否有登录 Cookie"""
        return bool(self.session.cookies.get("uid"))

    def get_login_info(self) -> Optional[Dict[str, str]]:
        """返回当前登录信息"""
        uid = self.session.cookies.get("uid")
        if not uid:
            return None
        return {
            "uid": uid,
            "username": self.session.cookies.get("username", ""),
            "token": self.session.cookies.get("token", ""),
        }

    # ─── 点赞 ──────────────────────────────────────────────

    def like_feed(self, feed_id: str) -> Dict:
        """点赞帖子"""
        return self._request("/v6/feed/like", method="POST", params={"id": feed_id})

    def unlike_feed(self, feed_id: str) -> Dict:
        """取消赞帖子"""
        return self._request("/v6/feed/unlike", method="POST", params={"id": feed_id})

    def like_reply(self, reply_id: str) -> Dict:
        """点赞评论/回复"""
        return self._request("/v6/feed/likeReply", method="POST", params={"id": reply_id})

    def unlike_reply(self, reply_id: str) -> Dict:
        """取消赞评论"""
        return self._request("/v6/feed/unlikeReply", method="POST", params={"id": reply_id})

    # ─── 回复 ──────────────────────────────────────────────

    def reply_feed(self, feed_id: str, message: str, reply_id: str = None) -> Dict:
        """回复帖子或评论

        Args:
            feed_id: 帖子 ID
            message: 回复内容
            reply_id: 要回复的评论 ID（回复楼主时留空）
        """
        data = {"message": message}
        rtype = "feed"
        rid = feed_id
        if reply_id:
            rtype = "reply"
            rid = reply_id
        return self._request(
            "/v6/feed/reply",
            method="POST",
            params={"id": rid, "type": rtype},
            data=data,
        )

    def reply_to_comment(self, feed_id: str, comment_id: str, message: str) -> Dict:
        """回复某条评论（楼中楼）"""
        return self.reply_feed(feed_id, message, reply_id=comment_id)

    # ─── 关注 ──────────────────────────────────────────────

    def follow_user(self, uid: str) -> Dict:
        """关注用户"""
        return self._request("/v6/user/follow", method="POST", params={"uid": uid})

    def unfollow_user(self, uid: str) -> Dict:
        """取消关注用户"""
        return self._request("/v6/user/unfollow", method="POST", params={"uid": uid})

    # ─── 发帖 ──────────────────────────────────────────────

    def create_feed(self, message: str, topic_tag: str = None, pics: List[str] = None) -> Dict:
        """发帖子/动态

        Args:
            message: 正文
            topic_tag: 可选话题标签（如 "小米"）
            pics: 图片 URL 列表（需先上传）
        """
        data = {
            "id": "",
            "message": message,
            "type": "feed",
            "status": "1",
        }
        if topic_tag:
            data["extra_key"] = topic_tag
        # 图片上传暂未实现；有图片时还需要 pic 字段和 OSS 上传流程
        return self._request("/v6/feed/createFeed", method="POST", data=data)

    # ─── 删除 ──────────────────────────────────────────────

    def delete_feed(self, feed_id: str) -> Dict:
        """删除帖子"""
        return self._request("/v6/feed/delete", method="POST", params={"id": feed_id})

    def delete_reply(self, reply_id: str) -> Dict:
        """删除回复"""
        return self._request("/v6/feed/deleteReply", method="POST", params={"id": reply_id})

    # ─── 核心请求方法 ──────────────────────────────────────

    def _request(
        self,
        endpoint: str,
        params: Dict = None,
        data: Dict = None,
        method: str = "GET",
    ) -> Dict:
        """发送 API 请求"""
        token = self._generate_token()
        headers = {**self.headers, "X-App-Token": token}

        url = f"{self.base_url}{endpoint}"
        if method == "POST":
            if data:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
                resp = self.session.post(url, headers=headers, params=params, data=data, timeout=15)
            else:
                resp = self.session.post(url, headers=headers, params=params, timeout=15)
        else:
            resp = self.session.get(url, headers=headers, params=params, timeout=15)

        if resp.status_code != 200:
            raise Exception(f"HTTP {resp.status_code}: {resp.text[:300]}")

        return resp.json()

    # ─── 搜索 / 浏览 ──────────────────────────────────────

    def search(self, keyword: str, search_type: str = "feed", page: int = 1, flatten: bool = True) -> List[Dict]:
        """搜索酷安内容
        search_type: feed, user, topic, app, product, question, trade
        """
        params = {
            "type": search_type,
            "feedType": "feed" if search_type == "feed" else None,
            "sort": "default",
            "searchValue": keyword,
            "page": page,
        }
        params = {k: v for k, v in params.items() if v is not None}
        data = self._request("/v6/search", params)
        results = data.get("data", [])
        if flatten and results:
            flattened = []
            for item in results:
                if item.get("entityType") == "card" and "entities" in item:
                    flattened.extend(item.get("entities", []))
                else:
                    flattened.append(item)
            return flattened
        return results

    def get_feed_detail(self, feed_id) -> Optional[Dict]:
        """获取帖子详情"""
        data = self._request("/v6/feed/detail", {"id": str(feed_id)})
        return data.get("data")

    def get_feed_comments(self, feed_id, page: int = 1) -> List[Dict]:
        """获取帖子评论"""
        params = {
            "id": str(feed_id),
            "page": page,
            "listType": "",
            "discussMode": 0,
            "feedType": "feed",
            "blockStatus": 0,
            "fromFeedAuthor": 0,
        }
        data = self._request("/v6/feed/replyList", params)
        return data.get("data", [])

    def get_comment_replies(self, comment_id, page: int = 1) -> List[Dict]:
        """获取楼中楼回复"""
        params = {"id": str(comment_id), "page": page, "feedType": "feed_reply"}
        data = self._request("/v6/feed/replyList", params)
        return data.get("data", [])

    def get_feed_comments_all(self, feed_id, max_pages: int = 20) -> List[Dict]:
        """获取全部评论（自动分页去重）"""
        all_comments = []
        for page in range(1, max_pages + 1):
            comments = self.get_feed_comments(feed_id, page=page)
            if not comments:
                break
            all_comments.extend(comments)
            time.sleep(0.3)
        seen = set()
        unique = []
        for c in all_comments:
            cid = c.get("id")
            if cid not in seen:
                seen.add(cid)
                unique.append(c)
        return unique

    def get_user_space(self, uid) -> Optional[Dict]:
        data = self._request("/v6/user/space", {"uid": str(uid)})
        return data.get("data")

    def get_user_feeds(self, uid, page: int = 1) -> List[Dict]:
        data = self._request("/v6/user/feedList", {"uid": str(uid), "page": page})
        return data.get("data", [])

    def search_user_feeds(self, uid, keyword: str, page: int = 1) -> List[Dict]:
        params = {"type": "feed", "searchValue": keyword, "page": page, "uid": uid}
        data = self._request("/v6/search", params)
        return data.get("data", [])

    def get_app_info(self, package_name: str) -> Optional[Dict]:
        data = self._request("/v6/apk/detail", {"id": package_name})
        return data.get("data")

    def get_topic_detail(self, tag: str) -> Optional[Dict]:
        data = self._request("/v6/topic/newTagDetail", {"tag": tag})
        return data.get("data")

    def get_topic_feeds(self, tag_id, page: int = 1) -> List[Dict]:
        data = self._request("/v6/topic/feedList", {"id": str(tag_id), "page": page})
        feeds = []
        for item in data.get("data", []):
            if item.get("entityType") in ("feed", "feedCover"):
                feeds.append(item)
        return feeds

    def search_topic_feeds(self, tag: str, keyword: str = None, page: int = 1) -> List[Dict]:
        search_value = f"#{tag}# {keyword}" if keyword else f"#{tag}#"
        return self.search(search_value, search_type="feed", page=page)

    # ─── 工具方法 ──────────────────────────────────────────

    def _generate_device_code(self) -> str:
        """生成 c001apk/酷安格式 X-App-Device。

        不是裸 uuid。酷安设备码是设备信息 UTF-8 Base64 后反转，去掉换行和 "="：
        {szlmId}; ; ; {mac}; {manufacturer}; {brand}; {model}; {buildNumber}; null
        旧版裸 32 位 hex 会导致接口返回 status=1004 请求验证错误。
        """
        szlm_id = uuid.uuid4().hex[:16].upper()
        mac = ":".join(f"{random.randrange(256):02X}" for _ in range(6))
        manufacturer = "Google"
        brand = "google"
        model = "Pixel 7 Pro"
        build_number = "TQ3A.230805.001"
        raw = f"{szlm_id}; ; ; {mac}; {manufacturer}; {brand}; {model}; {build_number}; null"
        encoded = base64.b64encode(raw.encode("utf-8")).decode("ascii")
        return encoded[::-1].replace("\r", "").replace("\n", "").replace("=", "")

    def _setup_headers(self):
        self.headers = {
            "User-Agent": (
                "Dalvik/2.1.0 (Linux; U; Android 13; Pixel 7 Pro TQ3A.230805.001) "
                "(#Build; google; Pixel 7 Pro; TQ3A.230805.001; 13) "
                f"+CoolMarket/{self.app_version}-{self.app_code}-universal"
            ),
            "X-Requested-With": "XMLHttpRequest",
            "X-Sdk-Int": "33",
            "X-Sdk-Locale": "zh-CN",
            "X-App-Id": "com.coolapk.market",
            "X-App-Version": self.app_version,
            "X-App-Code": self.app_code,
            "X-Api-Version": self.api_version,
            "X-App-Device": self.device_code,
            "X-Dark-Mode": "0",
            "X-App-Channel": "coolapk",
            "X-App-Mode": "universal",
            "X-App-Supported": self.app_code,
        }

    def _generate_token(self) -> str:
        result = subprocess.run(
            ["java", "-cp", f"{JBCRYPT_JAR}:{SCRIPT_DIR}", TOKEN_CLASS, self.device_code],
            capture_output=True, text=True, cwd=SCRIPT_DIR,
        )
        if result.returncode != 0:
            raise Exception(f"Token generation failed: {result.stderr}")
        return result.stdout.strip()

    @staticmethod
    def _extract_sessid(resp) -> Optional[str]:
        """从 Set-Cookie 提取 SESSID"""
        for cookie in resp.headers.get("Set-Cookie", "").split(","):
            for part in cookie.split(";"):
                part = part.strip()
                if part.startswith("SESSID="):
                    return part.split("=", 1)[1]
        # 也检查 requests 自动解析的 cookies
        for name, val in resp.cookies.items():
            if name == "SESSID":
                return val
        return None

    @staticmethod
    def _extract_request_hash(html: str) -> Optional[str]:
        """从 HTML 提取 data-request-hash"""
        m = re.search(r'data-request-hash="([^"]+)"', html)
        if m:
            return m.group(1)
        m = re.search(r"data-request-hash='([^']+)'", html)
        if m:
            return m.group(1)
        return None

    @staticmethod
    def _random_number() -> str:
        return str(random.random()).replace(".", "undefined")


# ─── 命令行测试 ────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    client = CoolapkClient()

    if len(sys.argv) >= 3 and sys.argv[1] == "login":
        phone, pwd = sys.argv[2], sys.argv[3]
        print(f"登录中... {phone}")
        ok = client.login_with_password(phone, pwd)
        print(f"登录结果: {'成功' if ok else '失败'}")
        if ok:
            info = client.get_login_info()
            print(f"UID: {info['uid']}, 用户名: {info['username']}")
    elif len(sys.argv) >= 2 and sys.argv[1] == "search":
        kw = sys.argv[2] if len(sys.argv) >= 3 else "小米"
        results = client.search(kw)
        print(f"搜索 '{kw}': {len(results)} 条")
        for i, r in enumerate(results[:5]):
            title = r.get("title", r.get("message", ""))[:60].replace("\n", " ")
            print(f"  {i+1}. {title}")
    elif len(sys.argv) >= 2 and sys.argv[1] == "me":
        if not client.load_cookies_from_env_file():
            print("未找到 .coolapk_cookie.env 或字段不完整")
            sys.exit(1)
        info = client.get_login_info()
        space = client.get_user_space(info["uid"])
        print(f"已登录: {space.get('username')} (uid={space.get('uid')}, level={space.get('level')})")
    elif len(sys.argv) >= 4 and sys.argv[1] == "like":
        phone, pwd, fid = sys.argv[2], sys.argv[3], sys.argv[4]
        ok = client.login_with_password(phone, pwd)
        if ok:
            resp = client.like_feed(fid)
            print(f"点赞 {fid}: {resp.get('message', resp.get('data', {}).get('count', 'OK'))}")
        else:
            print("登录失败")
    else:
        print("用法:")
        print("  python coolapk_client.py login <手机号> <密码>")
        print("  python coolapk_client.py search [关键词]")
        print("  python coolapk_client.py me")
        print("  python coolapk_client.py like <帖子ID>")

# 🎨 酷安日记 — AI 自动生成图文日记

> 扫描酷安热帖 → 撰写故事化文章 → AI 生成 ip_illustration 配图 → 组装精美 HTML  
> 全流程自动化，一键出稿。

![酷安日记示例](examples/images/05_酷安总结.jpg)

## 📸 效果预览

打开 `examples/html/` 目录下的 HTML 文件即可看到完整效果：

| 日期 | 文章 | HTML |
|------|------|------|
| 2026-08-08 | [查看](examples/articles/酷安日记_20260808.md) | [查看](examples/html/酷安日记_20260808.html) |
| 2026-08-10 | [查看](examples/articles/酷安日记_20260810.md) | [查看](examples/html/酷安日记_20260810.html) |
| 2026-08-11 | [查看](examples/articles/酷安日记_20260811.md) | [查看](examples/html/酷安日记_20260811.html) |

## 🏗️ 工作流架构

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  1. 扫描热帖    │ ──▶ │  2. 撰写文章     │ ──▶ │  3. 生成配图    │ ──▶ │  4. 组装 HTML   │
│  coolapk-api    │     │  AI 写作          │     │  gpt-image-2    │     │  单文件输出     │
│  indexV8 热帖   │     │  争议比排序       │     │  ip_illustration │     │  Material Design│
└─────────────────┘     └──────────────────┘     └─────────────────┘     └─────────────────┘
```

## 🚀 快速开始

### 前置条件

- Python 3.8+
- Java 17+（用于酷安 API Token 生成）
- 酷安 API 账号（见下方配置）
- 图片生成 API Key（可选，如用 gpt-image-2）

### 1. 克隆项目

```bash
git clone https://github.com/GACN/coolapk-diary.git
cd coolapk-diary
```

### 2. 配置 API

#### 酷安 API（扫描热帖用）

需要设置酷安 Cookie 或密码登录。参考 `references/` 目录下的文档。

```python
from scripts.coolapk_client import CoolapkClient

client = CoolapkClient()
# 方式1: 密码登录
client.login_with_password("手机号", "密码")

# 方式2: 设置 Cookie（从浏览器或 App 提取）
client.set_cookies(uid="xxx", username="xxx", token="xxx")

# 测试
feeds = client.search("小米")
print(f"找到 {len(feeds)} 条帖子")
```

#### 图片生成 API（配图用）

设置环境变量：

```bash
export ZHENZHEN_API_KEY="your-api-key"
```

或创建 `.env` 文件（不会被 Git 追踪）：

```bash
echo "ZHENZHEN_API_KEY=your-api-key" > .env
```

### 3. 生成配图

```bash
# 演示模式（内置 5 张示例提示词）
python3 scripts/gen_images.py --demo

# 自定义提示词
python3 scripts/gen_images.py --items prompts.json -o ./output/
```

提示词 JSON 格式：

```json
[
  {
    "name": "01_酷安观察",
    "prompt": "你的完整提示词..."
  },
  {
    "name": "02_热帖1",
    "prompt": "你的完整提示词..."
  }
]
```

### 4. 作为 Hermes Skill 使用

将整个项目复制到 Hermes skills 目录：

```bash
cp -r . ~/.hermes/skills/coolapk-diary/
```

然后在 Hermes 中说"做一篇酷安日记"即可触发。

## 📁 项目结构

```
coolapk-diary/
├── SKILL.md                  # Skill 说明（Hermes 格式）
├── README.md                 # 本文件
├── .gitignore                # 忽略密钥和临时文件
│
├── scripts/
│   ├── coolapk_client.py     # 酷安 API Python 客户端
│   ├── CoolapkToken.java     # Java Token 生成器
│   ├── jbcrypt-0.4.jar       # BCrypt 加密库
│   └── gen_images.py         # 配图生成脚本
│
├── references/               # 详细文档和踩坑记录
│
├── examples/
│   ├── articles/             # 示例文章（Markdown）
│   ├── html/                 # 示例 HTML（可直接浏览器打开）
│   ├── images/               # 示例配图（jpg/png）
│   └── prompts/              # 配图提示词模板
│
└── assets/                   # 静态资源
```

## 🎯 配图风格：ip_illustration

核心是 **手绘涂鸦风**——像用钢笔在白纸上随手画的可爱小人：

- **画面**：大量留白，小人物居中
- **线条**：粗糙手绘感，不完美的笔触
- **填色**：简单平涂，轻微错位
- **表情**：圆点眼睛，极简五官
- **情绪**：温暖治愈，带点呆萌

### 风格锁定词（每张图必带）

```
EXTREMELY cute mini pen-doodle illustration, tiny chibi subject on a large pure-white page,
naive dot-eye face, rough black ink contour, visibly hand-drawn line jitter, uneven stroke
character, micro-hesitations, frequent tiny contour breaks and incomplete closures, imperfect
pen control, simple clean flat color fills, very light fill misregistration, messy-cute and
childlike, sparse article-relevant micro-scene.
```

### 角色描述（根据自己调整）

```
A 25-year-old Chinese male with short black hair, wearing a black t-shirt,
tiny chibi proportions, dot eyes, simple blush on cheeks.
```

## ⚠️ 安全提醒

- **永远不要把 API Key 提交到 Git**
- `.gitignore` 已配置忽略 `.env`、`*.key`、`*.secret` 等文件
- 酷安 Cookie 文件（`.coolapk_cookie.env`）也不应提交
- 配图生成脚本通过环境变量读取密钥，不硬编码

## 🔧 常见问题

### Q: gpt-image-2 返回 FAILURE？

检查提示词是否包含攻击性词汇（treacherous/ruthless/violent），改为温和描述（mysterious/stern/regal）。

### Q: 线条太光滑怎么办？

在提示词末尾加修复条款：
```
The contour is too smooth. Redraw it with visibly rougher hand-controlled pen lines:
more natural wobble, uneven pressure, micro-hesitations, short broken segments,
tiny contour gaps, and slightly awkward curves.
```

### Q: 酷安 API 返回 1004 错误？

确保使用最新的 Token 生成器（CoolapkToken.java），检查请求头是否包含 `X-App-Supported`。详见 `references/` 目录。

### Q: 如何自定义人设？

修改 `scripts/gen_images.py` 中的 `CHARACTER` 变量，改成你自己的描述即可。

## 📄 License

MIT License — 自由使用，请遵守酷安社区规则。

## 🙏 致谢

- [c001apk](https://github.com/bggRGjQaUbCoE/c001apk) — 开源第三方酷安客户端
- [Hermes Agent](https://github.com/NousResearch/hermes-agent) — AI Agent 框架
- 贞贞 API — 图片生成服务

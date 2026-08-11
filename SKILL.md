---
name: coolapk-diary
description: 酷安日记自动生成。扫描热帖→写文章→生成ip_illustration配图→组装HTML。触发：酷安日记/热帖盘点。
tags: [coolapk, diary, article, illustration, html]
github: https://github.com/GACN/coolapk-diary
---

# 酷安日记 Skill

一键生成「酷安日记」图文文章。从扫描热帖到输出精美HTML，全流程自动化。

## 触发条件

用户说以下任意：
- "做一篇酷安日记"
- "写一篇酷安热帖盘点"
- "生成今天的酷安文章"
- "酷安日记 + 日期"

## 完整工作流

### Step 1: 扫描酷安热帖

使用 `coolapk-api` skill 扫描当日热门帖子。

```python
import sys, os
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/coolapk-api/scripts'))
from coolapk_client import CoolapkClient

client = CoolapkClient()
feeds = client.get_index_v8()  # 或用 search() 搜索关键词
```

**筛选逻辑**：
1. 取前 5 页 indexV8 数据
2. 按 `likenum + replynum * 3` 排序（评论权重更高，争议帖评论多）
3. 计算争议比 `replynum / max(likenum, 1)`，争议比 > 2 优先
4. 选 Top 5-8 条，确保话题多样性

### Step 2: 撰写文章

**文章结构**：
```
标题: 酷安日记 · YYYY年M月D日
引子: 一句话钩子

热帖1: 故事化叙述 + 小郭视角吐槽
热帖2: 故事化叙述 + 小郭视角吐槽
热帖3: 故事化叙述 + 小郭视角吐槽

---

热帖表格: Top 8 精选

小郭的酷安观察: 总结升华

落款
```

**写作风格**：
- 第一人称视角（或你自己的人设）
- 口语化、有温度、不端着
- 每个热帖配一句"内心OS"（引言块）
- 争议帖用对比手法呈现正反观点

### Step 3: 生成 ip_illustration 配图

为文章生成 5 张配图。

**风格锁定词**（每张图必须包含）：
```
EXTREMELY cute mini pen-doodle illustration, tiny chibi subject on a large pure-white page,
naive dot-eye face, rough black ink contour, visibly hand-drawn line jitter, uneven stroke
character, micro-hesitations, frequent tiny contour breaks and incomplete closures, imperfect
pen control, simple clean flat color fills, very light fill misregistration, messy-cute and
childlike, sparse article-relevant micro-scene.
```

**角色描述**（根据自己的形象调整）：
```
A 25-year-old Chinese male with short black hair, wearing a black t-shirt,
tiny chibi proportions, dot eyes, simple blush on cheeks.
```

**配图脚本**：
```bash
export ZHENZHEN_API_KEY="your-key"
python3 scripts/gen_images.py --demo  # 演示
python3 scripts/gen_images.py --items prompts.json -o ./output/  # 自定义
```

### Step 4: 组装 HTML

将文章 + 配图组装为 Material Design 风格单文件 HTML。

**设计规范**：
- 字体：Noto Sans SC + Noto Serif SC
- 主色：#1a1a2e（深蓝）、#ff6b35（橙色强调）
- Hero区：深色渐变背景 + 白色标题
- 图片：白色卡片 + 圆角16px + 阴影
- 引言块：左边框橙色 + 浅灰背景
- 表格：深色表头 + 橙色热度标签
- 移动端：max-width 720px + 响应式

**图片处理**：先压缩到 800px 宽、JPEG quality 85%，base64 内嵌

## 参考文件

- `examples/` — 完整示例（文章 + HTML + 配图提示词）
- `scripts/` — API 客户端 + 配图生成脚本
- `references/` — 详细文档和踩坑记录

## 配置

| 配置 | 说明 |
|------|------|
| ZHENZHEN_API_KEY | 图片生成 API 密钥（必需） |
| ZHENZHEN_BASE_URL | API 地址，默认 https://ai.t8star.org |
| ZHENZHEN_IMAGE_MODEL | 图片模型，默认 gpt-image-2 |
| ZHENZHEN_IMAGE_QUALITY | 图片质量，默认 auto |
| ZHENZHEN_IMAGE_SIZE | 图片尺寸，默认 1024x1024 |

## 注意事项

1. 争议比 > 2 优先，话题要多样
2. 写作口语化有温度，不要新闻稿
3. 每张图必须含完整风格锁定词 + 角色描述
4. HTML 内嵌前压缩图片，总文件 < 500KB
5. **永远不要把 API Key 提交到 Git 仓库**

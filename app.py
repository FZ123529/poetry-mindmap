"""
诗画笺·诗词考点思维导图 极致优化版
- 动态节点大小，完美适配文字内容
- 优化背景信息框与分支布局
- 纯Python本地绘图，美观稳定
"""

import json
import os
import base64
from io import BytesIO
from flask import Flask, render_template_string, request
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont

load_dotenv()

app = Flask(__name__)

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-key")
deepseek_client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")

SYSTEM_PROMPT = """
你是一位高中语文特级教师。请对以下诗词进行全面分析，输出JSON格式：

{
  "title": "诗词标题（4-6个字）",
  "poet": "作者姓名（含朝代）",
  "source": "出自何处（如《全唐诗》、《宋词三百首》等）",
  "background": "写作背景（50字左右）",
  "main_emotion": "核心情感（2-4个字）",
  "branches": [
    {"category": "意象分析", "items": [{"name": "意象名称", "detail": "象征意义与作用"}]},
    {"category": "情感脉络", "items": [{"name": "情感层次", "detail": "具体表现"}]},
    {"category": "艺术手法", "items": [{"name": "手法名称", "detail": "例句与效果"}]},
    {"category": "考试要点", "items": [{"name": "考点名称", "detail": "答题思路"}]}
  ],
  "appreciation": "100字左右的整体赏析，包含白话译文。"
}
要求：
- 每个detail字段控制在15个字以内，务必简洁
- 意象分析：列出3个核心意象
- 情感脉络：列出2个情感层次
- 艺术手法：列出2个主要手法
- 考试要点：列出2个高频考点
只输出JSON，无其他文字。
"""

def analyze_poem(poem_text):
    try:
        resp = deepseek_client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": poem_text}],
            temperature=0.2, max_tokens=800
        )
        text = resp.choices[0].message.content.strip()
        if text.startswith("```json"): text = text[7:]
        if text.endswith("```"): text = text[:-3]
        return json.loads(text)
    except Exception as e:
        print(f"⚠️ AI分析失败：{e}")
        return {"title": "分析失败", "poet": "", "source": "", "background": "", "main_emotion": "", "branches": [], "appreciation": "赏析生成失败，请重试。"}

def draw_mindmap(data):
    WIDTH, HEIGHT = 1500, 1000
    BG_COLOR = (255, 252, 245)
    CENTER_X = 220

    img = Image.new('RGB', (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)

    colors = {
        "意象分析": ("#E74C3C", "#FADBD8"),
        "情感脉络": ("#3498DB", "#D4E6F1"),
        "艺术手法": ("#16A085", "#D1F2EB"),
        "考试要点": ("#E67E22", "#FDEBD0"),
    }
    default_color = ("#7F8C8D", "#E5E7E9")

    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", 28)
        font_poet = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", 17)
        font_bg = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", 14)
        font_branch = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", 22)
        font_item_name = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", 18)
        font_item_detail = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", 15)
    except:
        font_title = font_poet = font_bg = font_branch = font_item_name = font_item_detail = ImageFont.load_default()

    # 1. 中央节点
    title = data.get("title", "诗词")
    poet = data.get("poet", "")
    emotion = data.get("main_emotion", "")
    center_radius = 75
    CENTER_Y = HEIGHT // 2
    draw.ellipse([CENTER_X-center_radius, CENTER_Y-center_radius, CENTER_X+center_radius, CENTER_Y+center_radius],
                  fill="#2C3E50", outline="#1A252F", width=5)
    draw.text((CENTER_X, CENTER_Y-20), title, fill="white", font=font_title, anchor="mm")
    if poet:
        draw.text((CENTER_X, CENTER_Y+15), poet, fill="#BDC3C7", font=font_poet, anchor="mm")
    if emotion:
        draw.text((CENTER_X, CENTER_Y+42), f"【{emotion}】", fill="#E67E22", font=font_poet, anchor="mm")

    # 2. 背景信息卡片（自动宽度）
    source = data.get("source", "")
    background = data.get("background", "")
    info_lines = []
    if source:
        info_lines.append(f"📚 出处：{source}")
    if poet:
        info_lines.append(f"✍️ 作者：{poet}")
    if background:
        info_lines.append(f"📖 背景：{background}")

    if info_lines:
        max_line_width = max(draw.textbbox((0,0), line, font=font_bg)[2] for line in info_lines)
        info_padding = 20
        info_w = max_line_width + info_padding * 2
        info_h = len(info_lines) * 28 + 30
        info_x = CENTER_X + 110
        info_y = CENTER_Y - info_h // 2
        draw.rounded_rectangle([info_x, info_y, info_x + info_w, info_y + info_h],
                                radius=12, fill="#F8F9FA", outline="#BDC3C7", width=2)
        for idx, line in enumerate(info_lines):
            draw.text((info_x + info_padding, info_y + 15 + idx * 28), line, fill="#2C3E50", font=font_bg, anchor="lm")

    # 3. 分支节点
    branches = data.get("branches", [])
    num_branches = len(branches)
    if num_branches == 0:
        return None

    branch_y_positions = []
    branch_start_y = 100
    branch_end_y = HEIGHT - 100
    branch_gap = (branch_end_y - branch_start_y) // num_branches

    for i, branch in enumerate(branches):
        branch_y = branch_start_y + i * branch_gap + branch_gap // 2
        branch_y_positions.append(branch_y)
        category = branch.get("category", "")
        items = branch.get("items", [])
        border_color, fill_color = colors.get(category, default_color)
        border_rgb = tuple(int(border_color.lstrip('#')[j:j+2], 16) for j in (0, 2, 4))
        fill_rgb = tuple(int(fill_color.lstrip('#')[j:j+2], 16) for j in (0, 2, 4))

        branch_x = CENTER_X + 280
        draw.line([(CENTER_X + center_radius, CENTER_Y), (branch_x, branch_y)], fill=border_rgb, width=4)

        # 分支标题框
        title_w, title_h = 160, 46
        draw.rounded_rectangle([branch_x-title_w//2, branch_y-title_h//2,
                                branch_x+title_w//2, branch_y+title_h//2],
                                radius=12, fill=fill_rgb, outline=border_rgb, width=3)
        draw.text((branch_x, branch_y), category, fill=border_rgb, font=font_branch, anchor="mm")

        # 子项节点（动态大小）
        item_start_x = branch_x + title_w//2 + 40
        item_gap = 30
        prev_item_right = item_start_x

        for item in items:
            item_name = item.get("name", "")
            item_detail = item.get("detail", "")

            # 动态计算节点尺寸
            name_bbox = draw.textbbox((0,0), item_name, font=font_item_name)
            detail_bbox = draw.textbbox((0,0), item_detail, font=font_item_detail)
            
            node_text_w = max(name_bbox[2], detail_bbox[2])
            node_w = node_text_w + 30
            node_h = 65
            
            item_x = prev_item_right + item_gap + node_w // 2
            item_y = branch_y

            # 连线
            draw.line([(prev_item_right, branch_y), (item_x - node_w//2, branch_y)], fill=border_rgb, width=2)

            # 绘制节点
            draw.rounded_rectangle([item_x-node_w//2, item_y-node_h//2,
                                    item_x+node_w//2, item_y+node_h//2],
                                    radius=10, fill="white", outline=border_rgb, width=2)

            draw.text((item_x, item_y-15), item_name, fill=border_rgb, font=font_item_name, anchor="mm")
            draw.text((item_x, item_y+15), item_detail, fill="#555", font=font_item_detail, anchor="mm")
            
            prev_item_right = item_x + node_w // 2

    buffer = BytesIO()
    img.save(buffer, format='PNG', quality=95)
    return f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode('utf-8')}"


INDEX_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>诗画笺 · 古诗词考点思维导图</title>
    <style>
        body { font-family: 'Microsoft YaHei', sans-serif; background: #f3efe8; margin: 20px; }
        .container { max-width: 1200px; margin: 0 auto; background: white; border-radius: 24px; padding: 30px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); }
        h1 { color: #2C3E50; text-align: center; margin-bottom: 10px; }
        .subtitle { text-align: center; color: #7F8C8D; margin-bottom: 30px; }
        textarea { width: 100%; height: 120px; padding: 18px; font-size: 16px; border-radius: 16px; border: 1px solid #ddd; resize: vertical; box-sizing: border-box; }
        button { background: #3498DB; color: white; border: none; padding: 14px 40px; font-size: 18px; border-radius: 40px; cursor: pointer; margin: 15px 0; display: block; margin-left: auto; margin-right: auto; }
        button:hover { background: #2980B9; }
        .result-box { margin-top: 30px; }
        .info-card { background: #f0f7fb; border-radius: 16px; padding: 15px 20px; margin-bottom: 20px; display: flex; flex-wrap: wrap; gap: 20px; border-left: 5px solid #3498DB; }
        .info-item { display: flex; align-items: center; gap: 8px; font-size: 15px; color: #2C3E50; }
        .info-label { color: #7F8C8D; font-weight: bold; }
        .appreciation-card { background: #f9f9f9; border-radius: 20px; padding: 25px; margin-bottom: 25px; border-left: 6px solid #16A085; }
        .appreciation-text { font-size: 16px; line-height: 1.9; color: #2C3E50; }
        .mindmap-card { text-align: center; background: #FFFCED; border-radius: 20px; padding: 20px; overflow-x: auto; }
        .mindmap-card img { max-width: 100%; min-width: 800px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
        .mindmap-caption { color: #888; font-size: 14px; margin-top: 10px; }
        .emotion-tag { display: inline-block; background: #E67E22; color: white; padding: 6px 18px; border-radius: 30px; }
    </style>
</head>
<body>
<div class="container">
    <h1>🖋️ 诗画笺</h1>
    <div class="subtitle">输入古诗词，AI 为您生成考点思维导图 · 意象·情感·手法·考点一目了然</div>
    <form method="POST">
        <textarea name="poem" placeholder="例如：床前明月光，疑是地上霜。举头望明月，低头思故乡。">{% if ctx_poem %}{{ ctx_poem }}{% endif %}</textarea>
        <button type="submit">✨ 生成思维导图</button>
    </form>

    {% if ctx_appreciation %}
    <div class="result-box">

        <div class="info-card">
            <div class="info-item"><span class="info-label">📚 出处：</span>{{ ctx_source or '不详' }}</div>
            <div class="info-item"><span class="info-label">✍️ 作者：</span>{{ ctx_poet or '不详' }}</div>
            {% if ctx_background %}
            <div class="info-item" style="flex-basis: 100%;"><span class="info-label">📖 背景：</span>{{ ctx_background }}</div>
            {% endif %}
            {% if ctx_emotion %}
            <div class="info-item"><span class="info-label">💭 核心情感：</span><span class="emotion-tag">{{ ctx_emotion }}</span></div>
            {% endif %}
        </div>

        <div class="appreciation-card">
            <div style="display:flex; align-items:center; margin-bottom:15px;">
                <span style="font-size:24px; margin-right:10px;">📖</span>
                <h3 style="margin:0; color:#2C3E50;">深度赏析</h3>
            </div>
            <div class="appreciation-text">{{ ctx_appreciation }}</div>
        </div>

        {% if ctx_mindmap %}
        <div class="mindmap-card">
            <div style="display:flex; align-items:center; justify-content:center; margin-bottom:15px;">
                <span style="font-size:24px; margin-right:10px;">🧠</span>
                <h3 style="margin:0; color:#2C3E50;">考点思维导图</h3>
            </div>
            <img src="{{ ctx_mindmap }}" alt="诗词考点思维导图">
            <div class="mindmap-caption">* AI生成 · 意象分析 | 情感脉络 | 艺术手法 | 考试要点</div>
        </div>
        {% endif %}
    </div>
    {% endif %}
</div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    poem = ""
    ctx_source = ""
    ctx_poet = ""
    ctx_background = ""
    ctx_emotion = ""
    ctx_appreciation = ""
    ctx_mindmap = None

    if request.method == "POST":
        poem = request.form.get("poem", "").strip()
        if poem:
            print(f"\n📖 分析诗词：{poem[:30]}...")
            data = analyze_poem(poem)
            
            ctx_appreciation = data.get("appreciation", "")
            ctx_emotion = data.get("main_emotion", "")
            ctx_source = data.get("source", "")
            ctx_poet = data.get("poet", "")
            ctx_background = data.get("background", "")
            
            print(f"  📚 出处：{ctx_source} | ✍️ 作者：{ctx_poet} | 💭 情感：{ctx_emotion}")

            print(f"🧠 生成思维导图...")
            ctx_mindmap = draw_mindmap(data)
            print(f"  {'✅ 成功' if ctx_mindmap else '❌ 失败'}")

    return render_template_string(
        INDEX_HTML,
        ctx_poem=poem,
        ctx_source=ctx_source,
        ctx_poet=ctx_poet,
        ctx_background=ctx_background,
        ctx_emotion=ctx_emotion,
        ctx_appreciation=ctx_appreciation,
        ctx_mindmap=ctx_mindmap
    )


if __name__ == "__main__":
    print("=" * 50)
    print("诗画笺·考点思维导图（极致优化版）已启动")
    print("请打开浏览器访问: http://127.0.0.1:5000")
    print("=" * 50)
    app.run(debug=True, host="127.0.0.1", port=5000)
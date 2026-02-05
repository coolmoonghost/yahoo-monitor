import requests
from bs4 import BeautifulSoup
from googletrans import Translator
from datetime import datetime
import time
from jinja2 import Template

# --- 配置区 ---
# 目标网址：雅虎日本电商商务公告 (此处以 Shopping 为例)
TARGET_URL = "https://business-ec.yahoo.co.jp/info/"
OUTPUT_FILE = "yahoo_seller_news.html"


# --- 翻译模块 ---
def translate_text(text, dest_lang='zh-cn'):
    """
    使用 Google Translate 翻译文本。
    注意：在大量请求时可能会受限，建议生产环境使用官方付费API。
    """
    translator = Translator()
    try:
        # 简单清洗文本
        clean_text = text.strip()
        if not clean_text:
            return ""
        result = translator.translate(clean_text, dest=dest_lang)
        return result.text
    except Exception as e:
        print(f"翻译失败: {e}")
        return text  # 翻译失败则返回原文


# --- 抓取模块 ---
def fetch_yahoo_news():
    print("正在连接雅虎日本服务器...")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        response = requests.get(TARGET_URL, headers=headers)
        response.encoding = 'utf-8'  # 确保编码正确

        if response.status_code != 200:
            print(f"无法访问页面，状态码: {response.status_code}")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')

        news_items = []
        # 注意：这里的 CSS 选择器需要根据雅虎实际页面结构调整
        # 下面是针对 business-ec.yahoo.co.jp/info/ 的通用结构假设
        # 抓取前 10 条新闻
        articles = soup.select('ul.infoList li')[:10]

        print(f"获取到 {len(articles)} 条原始新闻，开始处理...")

        for article in articles:
            # 提取日期
            date_elem = article.select_one('.date')
            date_text = date_elem.text.strip() if date_elem else "未知日期"

            # 提取标题和链接
            link_elem = article.select_one('a')
            if link_elem:
                title_jp = link_elem.text.strip()
                link = link_elem.get('href')
                if not link.startswith('http'):
                    link = "https://business-ec.yahoo.co.jp" + link

                print(f"正在翻译: {title_jp[:15]}...")
                title_cn = translate_text(title_jp)

                # 简单的关键词判断是否与卖家紧密相关
                tags = []
                important_keywords = ['手数料', '送料', '改定', '禁止', '規約', 'Fee', 'Shipping', 'Ban']
                if any(k in title_jp for k in important_keywords):
                    tags.append("重要变更")

                news_items.append({
                    'date': date_text,
                    'title_cn': title_cn,
                    'title_jp': title_jp,
                    'link': link,
                    'tags': tags
                })

                # 礼貌性延迟，防止被封IP
                time.sleep(1)

        return news_items

    except Exception as e:
        print(f"抓取过程出错: {e}")
        return []


# --- 网页生成模块 ---
def generate_html(news_data):
    html_template = """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>雅虎卖家公告监控看板</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f6f8; color: #333; max-width: 900px; margin: 0 auto; padding: 20px; }
            .header { background: #6001d2; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
            .header h1 { margin: 0; font-size: 24px; }
            .header p { margin: 5px 0 0; opacity: 0.8; font-size: 14px; }
            .update-time { float: right; font-size: 12px; background: rgba(0,0,0,0.2); padding: 5px 10px; border-radius: 4px; }
            .news-card { background: white; padding: 20px; margin-bottom: 15px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); border-left: 5px solid #ddd; transition: transform 0.2s; }
            .news-card:hover { transform: translateY(-2px); box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
            .news-card.important { border-left-color: #e74c3c; }
            .date { color: #888; font-size: 13px; margin-bottom: 5px; display: block; }
            .title-cn { font-size: 18px; font-weight: bold; color: #2c3e50; margin: 0 0 10px 0; }
            .title-jp { font-size: 13px; color: #999; margin-bottom: 10px; }
            .tag { display: inline-block; background: #e74c3c; color: white; font-size: 12px; padding: 2px 6px; border-radius: 4px; margin-bottom: 5px; }
            .link-btn { display: inline-block; text-decoration: none; background: #6001d2; color: white; padding: 8px 15px; border-radius: 4px; font-size: 14px; }
            .link-btn:hover { background: #4a00a0; }
        </style>
    </head>
    <body>
        <div class="header">
            <span class="update-time">最后更新: {{ update_time }}</span>
            <h1>雅虎(Yahoo) 卖家公告监控</h1>
            <p>实时抓取雅虎日本商务中心公告并生成中文摘要</p>
        </div>

        {% if news_list %}
            {% for item in news_list %}
            <div class="news-card {% if item.tags %}important{% endif %}">
                <span class="date">{{ item.date }}</span>
                {% for tag in item.tags %}
                <span class="tag">{{ tag }}</span>
                {% endfor %}
                <h2 class="title-cn">{{ item.title_cn }}</h2>
                <div class="title-jp">原文: {{ item.title_jp }}</div>
                <a href="{{ item.link }}" target="_blank" class="link-btn">查看原文公告</a>
            </div>
            {% endfor %}
        {% else %}
            <div class="news-card">
                <h3>暂无获取到数据或连接失败，请检查网络或脚本日志。</h3>
            </div>
        {% endif %}
    </body>
    </html>
    """

    template = Template(html_template)
    html_content = template.render(
        news_list=news_data,
        update_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"成功生成网页文件: {OUTPUT_FILE}")


# --- 主程序 ---
if __name__ == "__main__":
    news = fetch_yahoo_news()
    generate_html(news)
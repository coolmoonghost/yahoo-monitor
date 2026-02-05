import requests
from bs4 import BeautifulSoup
from googletrans import Translator
from datetime import datetime
import time
from jinja2 import Template

# --- 配置区 ---
# 切换到一个更稳定的公告聚合页
TARGET_URL = "https://topics.shopping.yahoo.co.jp/notice/index.html"
OUTPUT_FILE = "yahoo_seller_news.html"

def translate_text(text, dest_lang='zh-cn'):
    translator = Translator()
    try:
        # 简单清洗
        clean_text = text.strip()
        if not clean_text: return ""
        # 增加超时处理
        result = translator.translate(clean_text, dest=dest_lang)
        return result.text
    except:
        return f"【翻译暂不可用】{text}"

def fetch_yahoo_news():
    print(f"正在尝试连接: {TARGET_URL}")
    # 模拟真实浏览器的 Header
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'ja,en-US;q=0.9,en;q=0.8',
        'Referer': 'https://www.yahoo.co.jp/'
    }
    
    try:
        response = requests.get(TARGET_URL, headers=headers, timeout=15)
        response.encoding = 'utf-8'
        
        if response.status_code != 200:
            print(f"访问失败，状态码: {response.status_code}")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')
        news_items = []
        
        # 针对 Yahoo Japan Shopping 公告页的结构优化
        # 寻找包含公告的列表元素
        articles = soup.select('dl.noticeList dt, ul.listContent li')[:15]
        
        if not articles:
            # 备选方案：尝试更通用的选择器
            articles = soup.find_all(['dt', 'li'], class_=lambda x: x and 'item' in x.lower())[:10]

        for article in articles:
            try:
                # 寻找日期和链接
                link_elem = article.find('a')
                if not link_elem: continue
                
                title_jp = link_elem.get_text().strip()
                link = link_elem.get('href')
                if link.startswith('/'):
                    link = "https://topics.shopping.yahoo.co.jp" + link
                
                # 尝试寻找附近的日期文本
                date_elem = article.find_previous_sibling('dd') or article.select_one('.date')
                date_text = date_elem.get_text().strip() if date_elem else datetime.now().strftime("%Y-%m-%d")

                print(f"发现文章: {title_jp[:20]}...")
                title_cn = translate_text(title_jp)
                
                tags = []
                if any(k in title_jp for k in ['重要', '改定', '停止', 'メンテナンス']):
                    tags.append("重要通知")
                
                news_items.append({
                    'date': date_text,
                    'title_cn': title_cn,
                    'title_jp': title_jp,
                    'link': link,
                    'tags': tags
                })
                time.sleep(0.5) # 微小延迟
            except Exception as e:
                print(f"处理单条新闻出错: {e}")
                continue
        
        return news_items

    except Exception as e:
        print(f"网络请求出错: {e}")
        return []

def generate_html(news_data):
    # (保持之前的 HTML 模板不变，仅更新数据渲染部分)
    html_template = """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <title>雅虎卖家公告监控看板</title>
        <style>
            body { font-family: sans-serif; background: #f0f2f5; padding: 20px; max-width: 800px; margin: auto; }
            .header { background: #6001d2; color: white; padding: 15px; border-radius: 10px; margin-bottom: 20px; }
            .card { background: white; padding: 15px; border-radius: 8px; margin-bottom: 10px; border-left: 5px solid #6001d2; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
            .date { color: #666; font-size: 0.8em; }
            .tag { background: #ff4d4f; color: white; padding: 2px 6px; border-radius: 4px; font-size: 0.8em; }
            a { color: #1890ff; text-decoration: none; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>雅虎日本卖家看板 (自动更新)</h1>
            <p>更新时间: {{ update_time }}</p>
        </div>
        {% for item in news_list %}
        <div class="card">
            <div class="date">{{ item.date }} {% if item.tags %}<span class="tag">重要</span>{% endif %}</div>
            <h3>{{ item.title_cn }}</h3>
            <p style="font-size: 0.9em; color: #888;">原文: {{ item.title_jp }}</p>
            <a href="{{ item.link }}" target="_blank">阅读原公告 →</a>
        </div>
        {% else %}
        <p>暂时没有抓取到新公告，请检查源站连接。</p>
        {% endfor %}
    </body>
    </html>
    """
    template = Template(html_template)
    html_content = template.render(news_list=news_data, update_time=datetime.now().strftime("%Y-%m-%d %H:%M"))
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html_content)

if __name__ == "__main__":
    news = fetch_yahoo_news()
    generate_html(news)

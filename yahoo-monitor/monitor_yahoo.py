import requests
from bs4 import BeautifulSoup
from googletrans import Translator
from datetime import datetime, timedelta
import time
from jinja2 import Template

# --- 配置区 ---
TARGET_URL = "https://topics.shopping.yahoo.co.jp/notice/index.html"
OUTPUT_FILE = "index.html"

def translate_text(text, dest_lang='zh-cn'):
    translator = Translator()
    try:
        if not text.strip(): return ""
        return translator.translate(text, dest=dest_lang).text
    except:
        return text

def fetch_detail_content(url):
    """进入详情页提取正文摘要"""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    try:
        # 简单过滤，防止抓取非雅虎域名的链接
        if "yahoo.co.jp" not in url: return "点击原公告查看详情"
        
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = 'utf-8'
        detail_soup = BeautifulSoup(resp.text, 'html.parser')
        
        # 雅虎公告正文通常在这些 ID 或类名下
        content_elem = detail_soup.select_one('.articleBody, #contents, .main_box')
        if content_elem:
            # 只取前 200 个字符并翻译
            raw_text = content_elem.get_text(separator=' ', strip=True)[:200]
            print(f"  正在抓取详情摘要...")
            return translate_text(raw_text)
        return "摘要提取失败，请点击链接查看全文。"
    except:
        return "无法自动加载详情内容。"

def fetch_yahoo_news():
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    try:
        print(f"正在扫描公告列表...")
        response = requests.get(TARGET_URL, headers=headers, timeout=15)
        response.encoding = 'utf-8'
        soup = BeautifulSoup(response.text, 'html.parser')
        
        news_items = []
        # 准确定位雅虎日本购物公告列表
        articles = soup.select('li.list-item') or soup.select('.noticeList dt')
        
        for article in articles[:8]: # 仅处理最新的 8 条，避免运行超时
            link_elem = article.find('a')
            if not link_elem: continue
            
            title_jp = link_elem.get_text().strip()
            link = link_elem['href']
            if link.startswith('/'): link = "https://topics.shopping.yahoo.co.jp" + link
            
            # --- 新增步骤：抓取详情内容 ---
            summary_cn = fetch_detail_content(link)
            
            news_items.append({
                'date': datetime.now().strftime("%m-%d"),
                'title_cn': translate_text(title_jp),
                'title_jp': title_jp,
                'link': link,
                'summary_cn': summary_cn,
                'tags': ["新动态"]
            })
            time.sleep(1) # 礼貌间断
            
        return news_items
    except Exception as e:
        print(f"抓取失败: {e}")
        return []

def generate_html(news_data):
    html_template = """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: system-ui, -apple-system, sans-serif; background: #f4f7f9; padding: 20px; }
            .container { max-width: 800px; margin: 0 auto; }
            .card { background: white; border-radius: 12px; padding: 20px; margin-bottom: 20px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); border-top: 4px solid #6001d2; }
            .title { font-size: 20px; font-weight: 700; color: #1a202c; text-decoration: none; margin-bottom: 10px; display: block; }
            .summary { background: #f8f9fa; border-radius: 8px; padding: 15px; color: #4a5568; font-size: 15px; line-height: 1.6; border: 1px solid #edf2f7; }
            .jp-orig { font-size: 12px; color: #a0aec0; margin-top: 10px; }
            .meta { font-size: 12px; color: #718096; margin-bottom: 8px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1 style="color:#6001d2;">雅虎卖家实时看板</h1>
            <p style="font-size:12px; color:#666;">更新于: {{ update_time }}</p>
            {% for item in news_list %}
            <div class="card">
                <div class="meta">📅 {{ item.date }}</div>
                <a href="{{ item.link }}" target="_blank" class="title">{{ item.title_cn }}</a>
                <div class="summary">
                    <strong>摘要内容：</strong><br>
                    {{ item.summary_cn }}
                </div>
                <div class="jp-orig">原文标题：{{ item.title_jp }}</div>
            </div>
            {% endfor %}
        </div>
    </body>
    </html>
    """
    template = Template(html_template)
    beijing_time = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(template.render(news_list=news_data, update_time=beijing_time))

if __name__ == "__main__":
    news = fetch_yahoo_news()
    generate_html(news)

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
    # 尝试多个可能的公告入口，增加容错率
    urls = [
        "https://topics.shopping.yahoo.co.jp/notice/index.html",
        "https://business-ec.yahoo.co.jp/info/"
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    for url in urls:
        try:
            print(f"尝试抓取: {url}")
            response = requests.get(url, headers=headers, timeout=15)
            if response.status_code == 200:
                print(f"成功连接到: {url}")
                response.encoding = 'utf-8'
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 针对 topics.shopping 结构的提取
                news_items = []
                # 查找包含链接的列表项
                articles = soup.select('li.list-item, .noticeList dt') 
                
                if not articles:
                    # 备用方案：抓取所有包含公告链接的 a 标签
                    articles = [a.parent for a in soup.find_all('a', href=True) if 'notice' in a['href']][:10]

                for article in articles:
                    link_elem = article.find('a')
                    if link_elem and link_elem.text.strip():
                        title_jp = link_elem.get_text().strip()
                        link = link_elem['href']
                        if link.startswith('/'):
                            link = "https://topics.shopping.yahoo.co.jp" + link
                        
                        title_cn = translate_text(title_jp)
                        news_items.append({
                            'date': "最新公告",
                            'title_cn': title_cn,
                            'title_jp': title_jp,
                            'link': link,
                            'tags': ["新发布"]
                        })
                
                if news_items:
                    return news_items
            else:
                print(f"页面返回状态码: {response.status_code}")
        except Exception as e:
            print(f"抓取 {url} 时出错: {e}")
            
    return [] # 如果全部失败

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


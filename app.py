from flask import Flask, request, redirect, url_for, session, jsonify
from datetime import datetime, timedelta
import json
import os
import xml.etree.ElementTree as ET
import requests
import google.generativeai as genai

app = Flask(__name__)
app.secret_key = "ekweb1500_super_secret_key_2026"
PASSWORD = "1500"
FEEDBACK_FILE = "geri_bildirimler.json"

# ====================== GEMINI API ======================
GEMINI_API_KEY = os.getenv("api") 
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# ====================== YETKİ KONTROLÜ ======================
def yetki_kontrol():
    if 'unlock_until' not in session: 
        return False
    try:
        if datetime.now() > datetime.fromisoformat(session['unlock_until']):
            session.pop('unlock_until', None)
            return False
        return True
    except: 
        return False

def kalan_sure_html():
    if 'unlock_until' not in session: 
        return ""
    try:
        unlock_time = datetime.fromisoformat(session['unlock_until'])
        kalan = unlock_time - datetime.now()
        if kalan.total_seconds() <= 0: 
            return ""
        return """
        <div class="timer-badge">
            <span class="pulse-dot"></span>
            <span class="timer-label">Oturum:</span>
            <span id="sure" class="timer-clock">--:--:--</span>
        </div>
        """
    except: 
        return ""

@app.route('/login', methods=['GET', 'POST'])
@app.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('code') == PASSWORD:
            session['unlock_until'] = (datetime.now() + timedelta(hours=8)).isoformat()
            return redirect(url_for('ana_sayfa'))
        else:
            return "<script>alert('Hatalı Şifre!'); window.location.href='/login';</script>"

    return """
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <title>Giriş | Finans Portalı</title>
        <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }
            body { background: #0b0f19; color: #fff; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px; }
            .login-card { background: #111827; border: 1px solid #1f2937; padding: 32px 24px; border-radius: 20px; width: 100%; max-width: 400px; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5); text-align: center; }
            .login-card h2 { margin-bottom: 8px; color: #3b82f6; font-size: 22px; }
            .login-card p { color: #9ca3af; font-size: 14px; margin-bottom: 24px; }
            input[type="password"] { width: 100%; padding: 14px; border-radius: 10px; border: 1px solid #374151; background: #1f2937; color: #fff; font-size: 16px; margin-bottom: 20px; outline: none; transition: 0.3s; }
            input[type="password"]:focus { border-color: #3b82f6; box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2); }
            button { width: 100%; padding: 14px; border-radius: 10px; border: none; background: #3b82f6; color: #fff; font-size: 16px; font-weight: 600; cursor: pointer; transition: 0.3s; }
            button:hover { background: #2563eb; }
        </style>
    </head>
    <body>
        <div class="login-card">
            <h2>📈 Finans Terminali</h2>
            <p>Erişim sağlamak için şifrenizi girin</p>
            <form method="POST">
                <input type="password" name="code" placeholder="Erişim Şifresi" autofocus required>
                <button type="submit">Giriş Yap</button>
            </form>
        </div>
    </body>
    </html>
    """

# ====================== ORTAK ARAYÜZ (RESPONSIVE LAYOUT) ======================
def ortak_html(icerik, aktif_sekme="genel"):
    if not yetki_kontrol():
        return redirect(url_for('login'))

    mt_open = "open" if aktif_sekme in ["metaller", "enerjiler"] else ""
    mt_display = "block" if aktif_sekme in ["metaller", "enerjiler"] else "none"

    return f"""
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <title>Finans Terminali</title>
        <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }}
            html, body {{ width: 100%; max-width: 100vw; overflow-x: hidden; background-color: #0b0f19; color: #f3f4f6; }}
            body {{ display: flex; min-height: 100vh; position: relative; }}
            
            /* MOBİL MENÜ MASKESİ */
            .overlay {{ display: none; position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; background: rgba(0,0,0,0.7); z-index: 999; }}
            .overlay.active {{ display: block; }}

            /* SIDEBAR DÜZENİ */
            .sidebar {{ width: 260px; background-color: #111827; border-right: 1px solid #1f2937; padding: 24px 16px; display: flex; flex-direction: column; gap: 8px; flex-shrink: 0; transition: transform 0.3s ease; z-index: 1000; }}
            .logo {{ font-size: 18px; font-weight: 700; color: #3b82f6; margin-bottom: 24px; display: flex; align-items: center; justify-content: space-between; gap: 10px; }}
            .nav-item {{ padding: 12px 16px; border-radius: 10px; color: #9ca3af; text-decoration: none; font-weight: 500; transition: 0.2s; display: flex; align-items: center; justify-content: space-between; cursor: pointer; border: none; background: transparent; width: 100%; font-size: 15px; text-align: left; }}
            .nav-item:hover, .nav-item.active {{ background-color: #1f2937; color: #3b82f6; }}
            
            .dropdown-container {{ display: flex; flex-direction: column; gap: 4px; padding-left: 12px; margin-top: 4px; }}
            .dropdown-item {{ padding: 10px 14px; border-radius: 8px; color: #9ca3af; text-decoration: none; font-size: 14px; font-weight: 500; transition: 0.2s; display: flex; align-items: center; gap: 8px; }}
            .dropdown-item:hover, .dropdown-item.active {{ background-color: #1f2937; color: #10b981; }}
            .arrow-icon {{ transition: transform 0.3s; font-size: 12px; }}
            .arrow-icon.rotated {{ transform: rotate(180deg); }}

            /* MAIN CONTENT */
            .main-content {{ flex: 1; padding: 24px; width: 100%; max-width: 100%; box-sizing: border-box; overflow-y: auto; }}
            .header-bar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; gap: 12px; flex-wrap: wrap; }}
            .mobile-toggle-btn {{ display: none; background: #1f2937; border: 1px solid #374151; color: #fff; padding: 8px 14px; border-radius: 8px; font-size: 20px; cursor: pointer; }}

            .timer-badge {{ background: #1f2937; border: 1px solid #374151; padding: 6px 14px; border-radius: 20px; display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 600; color: #e5e7eb; }}
            .pulse-dot {{ width: 8px; height: 8px; background-color: #10b981; border-radius: 50%; box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); animation: pulse 1.5s infinite; }}
            @keyframes pulse {{ 0% {{ transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }} 70% {{ transform: scale(1); box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }} 100% {{ transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }} }}

            /* RESPONSIVE GRID KONTROLÜ */
            .grid-container {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 480px), 1fr)); gap: 16px; width: 100%; }}
            .card {{ background: #111827; border: 1px solid #1f2937; border-radius: 16px; padding: 14px; height: 500px; min-height: 420px; display: flex; flex-direction: column; width: 100%; box-sizing: border-box; gap: 10px; }}
            
            .not-found-box {{ height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; background: #1f2937; border-radius: 12px; border: 1px dashed #374151; padding: 16px; text-align: center; gap: 10px; }}
            .not-found-title {{ font-size: 13px; font-weight: 600; color: #f59e0b; }}
            .not-found-sub {{ font-size: 12px; color: #9ca3af; max-width: 100%; }}
            .tv-btn {{ display: inline-flex; align-items: center; gap: 6px; background: #2563eb; color: #fff; padding: 8px 14px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 12px; margin-top: 6px; transition: 0.2s; }}
            
            /* CANLI HABER AKIŞI */
            .news-section {{ background: #111827; border: 1px solid #1f2937; border-radius: 16px; padding: 14px; margin-bottom: 20px; width: 100%; box-sizing: border-box; }}
            .news-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; border-bottom: 1px solid #1f2937; padding-bottom: 8px; flex-wrap: wrap; gap: 8px; }}
            .news-list {{ display: flex; flex-direction: column; gap: 10px; max-height: 240px; overflow-y: auto; }}
            .news-item {{ padding: 10px 12px; background: #1f2937; border-radius: 8px; font-size: 13px; border-left: 3px solid #3b82f6; display: flex; justify-content: space-between; align-items: center; text-decoration: none; color: #e5e7eb; gap: 12px; }}
            .news-time {{ font-size: 11px; color: #9ca3af; font-weight: 500; white-space: nowrap; }}

            /* CHATBOT */
            .chat-box {{ background: #1f2937; border-radius: 12px; padding: 14px; height: 350px; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; margin-bottom: 16px; }}
            .chat-msg {{ padding: 10px 14px; border-radius: 10px; max-width: 90%; font-size: 13px; line-height: 1.5; }}
            .user-msg {{ background: #3b82f6; color: #fff; align-self: flex-end; }}
            .bot-msg {{ background: #374151; color: #e5e7eb; align-self: flex-start; }}
            .chat-input-area {{ display: flex; gap: 8px; }}
            .chat-input {{ flex-grow: 1; padding: 12px; border-radius: 8px; border: 1px solid #374151; background: #1f2937; color: #fff; outline: none; font-size: 14px; }}
            .chat-btn {{ padding: 12px 16px; border-radius: 8px; border: none; background: #10b981; color: #fff; font-weight: 600; cursor: pointer; font-size: 14px; }}

            /* TAM MOBİL/TABLET UYUM MEKANİZMASI */
            @media (max-width: 992px) {{
                body {{ flex-direction: column; }}
                .mobile-toggle-btn {{ display: block; }}
                .sidebar {{ position: fixed; top: 0; left: 0; height: 100vh; transform: translateX(-100%); box-shadow: 5px 0 15px rgba(0,0,0,0.5); }}
                .sidebar.active {{ transform: translateX(0); }}
                .main-content {{ padding: 12px; width: 100%; }}
                .grid-container {{ grid-template-columns: 1fr; gap: 12px; }}
                .card {{ height: 420px; padding: 8px; }}
                .header-bar h2 {{ font-size: 16px; }}
                .news-item {{ flex-direction: column; align-items: flex-start; gap: 4px; }}
                .news-time {{ text-align: left; }}
                .close-menu-icon {{ display: block !important; }}
            }}
        </style>
    </head>
    <body>
        <div class="overlay" id="overlay" onclick="closeSidebar()"></div>

        <div class="sidebar" id="sidebar">
            <div class="logo">
                <span>📈 EKONOMİ GÜNDEMİ</span>
                <span class="close-menu-icon" style="cursor:pointer; font-size:20px; display:none;" onclick="closeSidebar()">✕</span>
            </div>
            <a href="/" class="nav-item {'active' if aktif_sekme=='genel' else ''}">📊 Genel Bakış</a>
            <a href="/doviz" class="nav-item {'active' if aktif_sekme=='doviz' else ''}">💵 Döviz & Parite</a>
            
            <button class="nav-item {'active' if aktif_sekme in ['metaller', 'enerjiler'] else ''}" onclick="toggleMtaMenu()">
                <span>📦 Emtia (MTA)</span>
                <span id="mtaArrow" class="arrow-icon {'rotated' if mt_open else ''}">▼</span>
            </button>
            <div id="mtaDropdown" class="dropdown-container" style="display: {mt_display};">
                <a href="/metaller" class="dropdown-item {'active' if aktif_sekme=='metaller' else ''}">🏅 Metaller</a>
                <a href="/enerjiler" class="dropdown-item {'active' if aktif_sekme=='enerjiler' else ''}">⚡ Enerji (Petrol & Gaz)</a>
            </div>

            <a href="/borsalar" class="nav-item {'active' if aktif_sekme=='borsal' else ''}">🚀 Borsalar</a>
            <a href="/asistan" class="nav-item {'active' if aktif_sekme=='asistan' else ''}">🤖 Yapay Zeka Asistanı</a>
            <a href="/öneri" class="nav-item {'active' if aktif_sekme=='öneri' else ''}">📝 Sorun Bildir / Öneri</a>
        </div>

        <div class="main-content">
            <div class="header-bar">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <button class="mobile-toggle-btn" onclick="openSidebar()">☰</button>
                    <h2>{get_header_title(aktif_sekme)}</h2>
                </div>
                {kalan_sure_html()}
            </div>
            {icerik}
        </div>

        <script>
            function openSidebar() {{
                document.getElementById("sidebar").classList.add("active");
                document.getElementById("overlay").classList.add("active");
            }}

            function closeSidebar() {{
                document.getElementById("sidebar").classList.remove("active");
                document.getElementById("overlay").classList.remove("active");
            }}

            function toggleMtaMenu() {{
                var menu = document.getElementById("mtaDropdown");
                var arrow = document.getElementById("mtaArrow");
                if (menu.style.display === "none" || menu.style.display === "") {{
                    menu.style.display = "block";
                    arrow.classList.add("rotated");
                }} else {{
                    menu.style.display = "none";
                    arrow.classList.remove("rotated");
                }}
            }}

            function updateTimer() {{
                fetch('/get_kalan_sure')
                    .then(r => r.json())
                    .then(data => {{
                        var el = document.getElementById('sure');
                        if(el && data.kalan) {{
                            el.innerText = data.kalan;
                        }}
                    }});
            }}
            setInterval(updateTimer, 1000);
            updateTimer();
        </script>
    </body>
    </html>
    """

def get_header_title(sekme):
    titles = {
        "genel": "Ana Sayfa",
        "doviz": "Döviz ve Parite Piyasaları",
        "metaller": "Metaller (Altın, Gümüş, Bakır, Çinko)",
        "enerjiler": "Enerji Piyasası (Petrol ve Doğalgaz)",
        "borsal": "Küresel Borsalar",
        "asistan": "AI Finans Asistanı",
        "öneri": "Geri Bildirim Ve Öneriler"
    }
    return titles.get(sekme, "Finans Terminali")

def tradingview_widget(symbol, name, tv_url=None):
    if tv_url:
        widget_body = f"""
        <div class="not-found-box">
            <div class="not-found-title">⚠️ Sembol Widget Üzerinde Gösterilemiyor</div>
            <div class="not-found-sub"><b>{name}</b> grafiği TradingView embed widget'ında doğrudan yüklenemiyor. Canlı grafiği doğrudan TradingView resmi sayfasından inceleyebilirsiniz.</div>
            <a href="{tv_url}" target="_blank" class="tv-btn">📈 TradingView'de Grafiği İncele</a>
        </div>
        """
    else:
        # Fiyat ve Günlük Değişimi Grafik Üzerinde Açık Gösteren Düzen
        widget_body = f"""
        <iframe src="https://s.tradingview.com/widgetembed/?frameElementId=tv_{symbol.replace(':', '_')}&symbol={symbol}&interval=D&hidesidetoolbar=0&symboledit=1&saveimage=1&toolbarbg=111827&theme=dark&style=1&timezone=Etc%2FUTC&showpopupbutton=1&details=true&hotlist=0&calendar=0" style="width: 100%; height: 100%; border: none; border-radius: 8px;"></iframe>
        """

    return f"""
    <div class="card">
        <div style="height: 100%; width: 100%;">
            {widget_body}
        </div>
    </div>
    """

# ====================== HABER ÇEKME FONKSİYONU ======================
def haberleri_getir():
    rss_kaynaklari = [
        "https://www.aa.com.tr/tr/rss/default?cat=ekonomi",
        "https://www.dunya.com/rss?kategori=ekonomi",
        "https://www.bloomberght.com/rss"
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    for url in rss_kaynaklari:
        try:
            response = requests.get(url, headers=headers, timeout=4)
            if response.status_code == 200:
                root = ET.fromstring(response.content)
                haberler = []
                
                for item in root.findall('.//item')[:8]:
                    baslik = item.find('title').text if item.find('title') is not None else ''
                    link = item.find('link').text if item.find('link') is not None else '#'
                    pubDate = item.find('pubDate').text if item.find('pubDate') is not None else ''
                    
                    baslik = baslik.strip().replace('<![CDATA[', '').replace(']]>', '')

                    tarih_str = datetime.now().strftime("%d.%m.%Y %H:%M")
                    if pubDate:
                        for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S GMT", "%a, %d %b %Y %H:%M:%S +0300"):
                            try:
                                tarih_obj = datetime.strptime(pubDate.strip(), fmt)
                                tarih_str = tarih_obj.strftime("%d.%m.%Y %H:%M")
                                break
                            except:
                                continue

                    if baslik:
                        haberler.append({'baslik': baslik, 'link': link, 'tarih': tarih_str})
                
                if len(haberler) > 0:
                    return haberler
        except Exception:
            continue

    now_str = datetime.now().strftime("%d.%m.%Y %H:%M")
    return [
        {'baslik': 'Küresel Piyasalar ve Ekonomi Gündeminde Son Gelişmeler', 'link': 'https://www.bloomberght.com', 'tarih': now_str},
        {'baslik': 'Borsa İstanbul ve Döviz Piyasalarında Güncel Görünüm', 'link': 'https://www.bloomberght.com', 'tarih': now_str},
        {'baslik': 'Merkez Bankaları Faiz Kararları ve Piyasa Analizleri', 'link': 'https://www.bloomberght.com', 'tarih': now_str}
    ]

# ====================== ROTALAR ======================

@app.route('/')
def ana_sayfa():
    if not yetki_kontrol(): return redirect(url_for('login'))
    
    haber_html = """
    <div class="news-section">
        <div class="news-header">
            <h3>📡 Canlı Ekonomi & Finans Haberleri</h3>
            <span style="font-size: 11px; color: #10b981;" id="news-status">⏰ Son Güncelleme: <span id="last-update">--:--</span></span>
        </div>
        <div class="news-list" id="news-container">
            Yükleniyor...
        </div>
    </div>
    <script>
        function haberleriYukle() {
            fetch('/api/haberler')
                .then(r => r.json())
                .then(data => {
                    let html = '';
                    data.forEach(h => {
                        html += `<a href="${h.link}" target="_blank" class="news-item">
                                    <span>${h.baslik}</span>
                                    <span class="news-time">📅 ${h.tarih}</span>
                                 </a>`;
                    });
                    document.getElementById('news-container').innerHTML = html;
                    let now = new Date();
                    document.getElementById('last-update').innerText = now.getHours().toString().padStart(2, '0') + ':' + now.getMinutes().toString().padStart(2, '0');
                });
        }
        setInterval(haberleriYukle, 30000);
        haberleriYukle();
    </script>
    """

    widgets = f"""
    {haber_html}
    <h3 style="margin-bottom: 12px;">📈 Öne Çıkan Piyasalar & Canlı Değişimler</h3>
    <div class="grid-container">
        {tradingview_widget("OANDA:XAUUSD", "ONS ALTIN ($)")}
        {tradingview_widget("FX_IDC:USDTRY", "DOLAR / TL")}
        {tradingview_widget("TVC:UKOIL", "BRENT PETROL ($)")}
        {tradingview_widget("BIST:XU100", "BİST 100", tv_url="https://tr.tradingview.com/symbols/BIST-XU100/")}
    </div>
    """
    return ortak_html(widgets, "genel")

@app.route('/doviz')
def doviz():
    if not yetki_kontrol(): return redirect(url_for('login'))
    widgets = f"""
    <div class="grid-container">
        {tradingview_widget("FX_IDC:USDTRY", "DOLAR / TL")}
        {tradingview_widget("FX_IDC:EURTRY", "EURO / TL")}
        {tradingview_widget("EURUSD", "EUR / USD")}
        {tradingview_widget("GBPUSD", "GBP / USD")}
    </div>
    """
    return ortak_html(widgets, "doviz")

@app.route('/metaller')
def metaller():
    if not yetki_kontrol(): return redirect(url_for('login'))
    widgets = f"""
    <div class="grid-container">
        {tradingview_widget("FX_IDC:XAUTRYG", "GRAM ALTIN (TL)")}
        {tradingview_widget("OANDA:XAUUSD", "ONS ALTIN ($)")}
        {tradingview_widget("FX_IDC:XAGTRYG", "GRAM GÜMÜŞ (TL)")}
        {tradingview_widget("OANDA:XAGUSD", "ONS GÜMÜŞ ($)")}
        {tradingview_widget("COMEX:HG1!", "BAKIR ($)", tv_url="https://tr.tradingview.com/symbols/COMEX-HG1!/")}
        {tradingview_widget("LME:ZS1!", "ÇİNKO ($)", tv_url="https://tr.tradingview.com/symbols/LME-ZS1!/")}
    </div>
    """
    return ortak_html(widgets, "metaller")

@app.route('/enerjiler')
def enerjiler():
    if not yetki_kontrol(): return redirect(url_for('login'))
    widgets = f"""
    <div class="grid-container">
        {tradingview_widget("TVC:UKOIL", "BRENT PETROL ($)")}
        {tradingview_widget("TVC:USOIL", "WTI HAM PETROL ($)")}
        {tradingview_widget("NYMEX:NG1!", "DOĞALGAZ ($)", tv_url="https://tr.tradingview.com/symbols/NYMEX-NG1!/")}
    </div>
    """
    return ortak_html(widgets, "enerjiler")

@app.route('/borsalar')
def borsalar():
    if not yetki_kontrol(): return redirect(url_for('login'))
    widgets = f"""
    <div class="grid-container">
        {tradingview_widget("BIST:XU100", "BİST 100", tv_url="https://tr.tradingview.com/symbols/BIST-XU100/")}
        {tradingview_widget("FOREXCOM:SPXUSD", "S&P 500")}
        {tradingview_widget("FOREXCOM:NSXUSD", "NASDAQ 100", tv_url="https://tr.tradingview.com/symbols/NASDAQ-NDX/")}
        {tradingview_widget("INDEX:BTCUSD", "BITCOIN ($)")}
    </div>
    """
    return ortak_html(widgets, "borsal")

@app.route('/asistan')
def asistan():
    if not yetki_kontrol(): return redirect(url_for('login'))
    
    chat_html = """
    <div style="max-width: 800px; margin: 0 auto; width: 100%;">
        <p style="color: #9ca3af; margin-bottom: 16px; font-size: 13px;">Finansal veriler, piyasa analizleri veya yatırım araçları hakkında soru sorabilirsiniz.</p>
        <div class="chat-box" id="chatBox">
            <div class="chat-msg bot-msg">Merhaba! Ben AI Finans Asistanınız. Piyasalar hakkında ne öğrenmek istersiniz?</div>
        </div>
        <div class="chat-input-area">
            <input type="text" id="chatInput" class="chat-input" placeholder="Soru yazın..." onkeypress="if(event.key==='Enter') mesajGonder()">
            <button class="chat-btn" onclick="mesajGonder()">Gönder</button>
        </div>
    </div>
    <script>
        function mesajGonder() {
            var input = document.getElementById('chatInput');
            var msg = input.value.trim();
            if(!msg) return;

            var chatBox = document.getElementById('chatBox');
            chatBox.innerHTML += `<div class="chat-msg user-msg">${msg}</div>`;
            input.value = '';
            chatBox.scrollTop = chatBox.scrollHeight;

            chatBox.innerHTML += `<div class="chat-msg bot-msg" id="loading">Düşünüyor...</div>`;
            chatBox.scrollTop = chatBox.scrollHeight;

            fetch('/api/chat', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({prompt: msg})
            })
            .then(r => r.json())
            .then(data => {
                document.getElementById('loading').remove();
                chatBox.innerHTML += `<div class="chat-msg bot-msg">${data.reply}</div>`;
                chatBox.scrollTop = chatBox.scrollHeight;
            });
        }
    </script>
    """
    return ortak_html(chat_html, "asistan")

@app.route('/öneri', methods=['GET', 'POST'])
def oneri():
    if not yetki_kontrol(): return redirect(url_for('login'))
    
    mesaj = ""
    if request.method == 'POST':
        not_metni = request.form.get('not', '').strip()
        if not_metni:
            veriler = []
            if os.path.exists(FEEDBACK_FILE):
                try:
                    with open(FEEDBACK_FILE, "r", encoding="utf-8") as f:
                        veriler = json.load(f)
                except: veriler = []
            
            veriler.append({
                "tarih": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "not": not_metni
            })
            
            with open(FEEDBACK_FILE, "w", encoding="utf-8") as f:
                json.dump(veriler, f, ensure_ascii=False, indent=4)
            mesaj = "✅ Geri bildiriminiz başarıyla iletildi. Teşekkür ederiz!"

    form_html = f"""
    <div style="max-width: 600px; margin: 0 auto; background: #111827; border: 1px solid #1f2937; padding: 20px; border-radius: 16px; width: 100%;">
        <h3 style="margin-bottom: 12px;">Sorun Bildir / Öneri Paylaş</h3>
        <p style="color: #9ca3af; font-size: 13px; margin-bottom: 16px;">Sistemde karşılaştığınız bir hatayı veya eklenmesini istediğiniz bir özelliği yazabilirsiniz.</p>
        
        {f'<div style="background: #064e3b; color: #10b981; padding: 12px; border-radius: 8px; margin-bottom: 16px;">{mesaj}</div>' if mesaj else ''}

        <form method="POST">
            <textarea name="not" rows="5" placeholder="Görüş ve önerilerinizi buraya yazabilirsiniz..." required style="width: 100%; padding: 12px; border-radius: 8px; border: 1px solid #374151; background: #1f2937; color: #fff; outline: none; margin-bottom: 16px; font-size: 14px;"></textarea>
            <button type="submit" style="width: 100%; padding: 12px; border-radius: 8px; border: none; background: #3b82f6; color: #fff; font-weight: 600; cursor: pointer; font-size: 14px;">Gönder</button>
        </form>
    </div>
    """
    return ortak_html(form_html, "öneri")

# ====================== API ENDPOINTLERI ======================

@app.route('/api/haberler')
def api_haberler():
    return jsonify(haberleri_getir())

@app.route('/api/chat', methods=['POST'])
def api_chat():
    if not yetki_kontrol(): return jsonify({'reply': 'Yetkisiz erişim.'})
    
    prompt = request.json.get('prompt', '')
    if not GEMINI_API_KEY:
        return jsonify({'reply': 'Gemini API anahtarı ayarlanmamış (Environment variable "api" giriniz).'})
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(f"Sen uzman bir finansal asistansın. Türkçe olarak kısa ve net yanıt ver: {prompt}")
        return jsonify({'reply': response.text})
    except Exception as e:
        return jsonify({'reply': f'Hata oluştu: {str(e)}'})

@app.route('/get_kalan_sure')
def get_kalan_sure():
    if 'unlock_until' not in session: 
        return jsonify({'kalan': None})
    try:
        unlock_time = datetime.fromisoformat(session['unlock_until'])
        kalan = unlock_time - datetime.now()
        if kalan.total_seconds() <= 0:
            session.pop('unlock_until', None)
            return jsonify({'kalan': None})
        
        saat = int(kalan.total_seconds() // 3600)
        dakika = int((kalan.total_seconds() % 3600) // 60)
        saniye = int(kalan.total_seconds() % 60)
        return jsonify({'kalan': f"{saat:02d}:{dakika:02d}:{saniye:02d}"})
    except:
        return jsonify({'kalan': None})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

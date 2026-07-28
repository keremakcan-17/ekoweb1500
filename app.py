from flask import Flask, request, redirect, url_for, session, jsonify
from datetime import datetime, timedelta
import json
import os
import xml.etree.ElementTree as ET
import requests
import google.generativeai as genai

app = Flask(__name__)
app.secret_key = "ekweb1500_super_secret_key_2026"
PASSWORD = "ekweb1500"
FEEDBACK_FILE = "geri_bildirimler.json"

# ====================== GEMINI API (YAPAY ZEKA) ======================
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
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Giriş | Finans Portalı</title>
        <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }
            body { background: radial-gradient(circle at top right, #1e293b, #090d16); color: #f8fafc; height: 100vh; display: flex; align-items: center; justify-content: center; }
            .login-card { background: rgba(19, 27, 46, 0.75); backdrop-filter: blur(16px); border: 1px solid rgba(255,255,255,0.08); padding: 40px; border-radius: 20px; width: 100%; max-width: 420px; }
            .login-card h2 { text-align: center; margin-bottom: 8px; font-weight: 700; color: #38bdf8; font-size: 24px; }
            .login-card p { text-align: center; color: #94a3b8; font-size: 14px; margin-bottom: 28px; }
            input { width: 100%; padding: 14px 16px; background: #0b0f19; border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; color: white; margin-bottom: 20px; outline: none; }
            button { width: 100%; padding: 14px; background: linear-gradient(135deg, #38bdf8, #0284c7); border: none; border-radius: 10px; color: white; font-weight: 600; cursor: pointer; }
        </style>
    </head>
    <body>
        <div class="login-card">
            <h2>🔑 EK-TERMINAL</h2>
            <p>Erişim sağlamak için şifrenizi girin</p>
            <form method="POST">
                <input type="password" name="code" placeholder="Şifre: ekweb1500" required autofocus>
                <button type="submit">Sisteme Bağlan</button>
            </form>
        </div>
    </body>
    </html>
    """

# ====================== HABER API (STABİL RSS KAYNAĞI) ======================
@app.route('/api/haberler')
def api_haberler():
    if not yetki_kontrol(): 
        return jsonify([])
    
    sources = [
        "https://www.sozcu.com.tr/feeds-rss-category-ekonomi",
        "https://www.dunya.com/rss"
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    for url in sources:
        try:
            response = requests.get(url, headers=headers, timeout=4, verify=False)
            if response.status_code == 200:
                root = ET.fromstring(response.content)
                haberler = []
                for item in root.findall('.//item')[:6]:
                    title_elem = item.find('title')
                    link_elem = item.find('link')
                    date_elem = item.find('pubDate')
                    
                    title = title_elem.text if title_elem is not None else ''
                    link = link_elem.text if link_elem is not None else '#'
                    pubDate = date_elem.text if date_elem is not None else ''
                    
                    if title:
                        haberler.append({'title': title, 'link': link, 'date': pubDate})
                
                if haberler:
                    return jsonify(haberler)
        except Exception as e:
            print(f"Haber çekme hatası ({url}):", e)
            continue
            
    return jsonify([])

# ====================== ORTAK ARAYÜZ ======================
def ortak_html(baslik, icerik):
    unlock = session.get('unlock_until')
    toplam = int((datetime.fromisoformat(unlock) - datetime.now()).total_seconds()) if unlock else 0

    return f"""
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{baslik} | Finans Terminali</title>
        <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            :root {{
                --bg-main: #090d16; --bg-card: #131b2e; --sidebar-bg: #0d1322; 
                --accent-blue: #38bdf8; --accent-gold: #fbbf24; --accent-green: #34d399; 
                --text-main: #f8fafc; --text-sub: #94a3b8; --border-color: rgba(255, 255, 255, 0.07);
            }}
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }}
            body {{ background-color: var(--bg-main); color: var(--text-main); display: flex; min-height: 100vh; }}
            
            .sidebar {{ width: 260px; background: var(--sidebar-bg); border-right: 1px solid var(--border-color); padding: 28px 20px; position: fixed; height: 100vh; display: flex; flex-direction: column; gap: 8px; z-index: 100; }}
            .brand {{ font-size: 19px; font-weight: 800; color: var(--accent-blue); padding: 0 12px 24px 12px; border-bottom: 1px solid var(--border-color); margin-bottom: 12px; }}
            .nav-link {{ display: flex; align-items: center; gap: 12px; color: var(--text-sub); padding: 12px 16px; border-radius: 12px; text-decoration: none; font-weight: 600; font-size: 14px; transition: all 0.2s; }}
            .nav-link:hover {{ background: rgba(255,255,255,0.04); color: var(--text-main); }}
            .nav-link.active {{ background: linear-gradient(135deg, rgba(56,189,248,0.15), rgba(56,189,248,0.05)); color: var(--accent-blue); border: 1px solid rgba(56,189,248,0.2); }}

            .main {{ margin-left: 260px; flex: 1; padding: 36px 40px; width: calc(100% - 260px); }}
            .header-bar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 28px; }}
            .page-title {{ font-size: 26px; font-weight: 700; }}

            .timer-badge {{ position: fixed; top: 24px; right: 40px; background: rgba(19, 27, 46, 0.85); backdrop-filter: blur(12px); border: 1px solid var(--border-color); padding: 8px 18px; border-radius: 30px; font-size: 13px; display: flex; align-items: center; gap: 10px; z-index: 1000; }}
            .pulse-dot {{ width: 8px; height: 8px; background: var(--accent-green); border-radius: 50%; box-shadow: 0 0 10px var(--accent-green); }}
            .timer-clock {{ font-family: monospace; font-size: 14px; color: var(--accent-blue); font-weight: 700; }}

            .grid-container {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(480px, 1fr)); gap: 24px; margin-top: 10px; }}
            .card {{ background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 18px; padding: 20px; overflow: hidden; }}
            .card-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }}
            .card-title {{ font-size: 16px; font-weight: 700; display: flex; align-items: center; gap: 8px; }}
            .symbol-tag {{ font-size: 12px; color: var(--text-sub); background: rgba(255,255,255,0.05); padding: 2px 8px; border-radius: 6px; font-family: monospace; }}
            .live-price-box {{ font-size: 13px; font-weight: 700; color: var(--accent-gold); font-family: monospace; background: rgba(251, 191, 36, 0.08); padding: 6px 14px; border-radius: 10px; border: 1px solid rgba(251, 191, 36, 0.25); }}
            .chart-wrapper {{ height: 380px; border-radius: 12px; overflow: hidden; margin-top: 10px; border: 1px solid var(--border-color); }}
            
            .warning-card-box {{ height: 380px; border-radius: 12px; margin-top: 10px; border: 1px dashed rgba(239, 68, 68, 0.4); background: rgba(239, 68, 68, 0.03); padding: 30px; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; gap: 16px; }}
            .warning-title {{ color: #f87171; font-weight: 700; font-size: 15px; font-family: monospace; }}
            .warning-text {{ color: var(--text-sub); font-size: 13.5px; line-height: 1.6; max-width: 440px; }}
            .warning-btn {{ display: inline-block; background: linear-gradient(135deg, #38bdf8, #0284c7); color: white; text-decoration: none; padding: 12px 20px; border-radius: 10px; font-weight: 600; font-size: 13px; transition: 0.2s; }}
            .warning-btn:hover {{ opacity: 0.9; transform: translateY(-1px); }}
        </style>
    </head>
    <body>

    {kalan_sure_html()}

    <aside class="sidebar">
        <div class="brand">📈 EKONOMİ GÜNDEMİ</div>
        <a href="/" class="nav-link {'active' if baslik=='Ana Sayfa' else ''}">📊 Genel Bakış</a>
        <a href="/doviz" class="nav-link {'active' if baslik=='Döviz & Pariteler' else ''}">💵 Döviz & Parite</a>
        <a href="/metaller" class="nav-link {'active' if baslik=='Değerli Metaller' else ''}">🏅 Metaller</a>
        <a href="/endeksler" class="nav-link {'active' if baslik=='Borsalar' else ''}">🚀 Borsalar</a>
        <a href="/ai-asistan" class="nav-link {'active' if baslik=='Yapay Zeka Asistanı' else ''}">🤖 Yapay Zeka Asistanı</a>
        <a href="/geri-bildirim" class="nav-link {'active' if baslik=='Sorun Bildir & Öneri' else ''}">📝 Sorun Bildir / Öneri</a>
    </aside>

    <main class="main">
        <div class="header-bar">
            <h1 class="page-title">{baslik}</h1>
        </div>
        {icerik}
    </main>

    <script>
    let t = {toplam};
    function say(){{
        if(t <= 0) return;
        let h = Math.floor(t / 3600); let m = Math.floor((t % 3600) / 60); let s = t % 60;
        let target = document.getElementById("sure");
        if(target) target.innerHTML = h.toString().padStart(2,'0') + ":" + m.toString().padStart(2,'0') + ":" + s.toString().padStart(2,'0');
        t--;
        setTimeout(say, 1000);
    }}
    say();

    async function canliFiyatlariGuncelle() {{
        try {{
            let xauUSD = 0, xagUSD = 0, usdTRY = 0;
            let goldRes = await fetch("https://api.gold-api.com/price/XAU");
            if(goldRes.ok) {{
                let d = await goldRes.json(); xauUSD = d.price;
                document.querySelectorAll(".price-XAUUSD").forEach(el => el.innerHTML = "$ " + xauUSD.toFixed(2));
            }}
            let silverRes = await fetch("https://api.gold-api.com/price/XAG");
            if(silverRes.ok) {{
                let d = await silverRes.json(); xagUSD = d.price;
                document.querySelectorAll(".price-XAGUSD").forEach(el => el.innerHTML = "$ " + xagUSD.toFixed(2));
            }}
            let fxRes = await fetch("https://open.er-api.com/v6/latest/USD");
            if(fxRes.ok) {{
                let fxData = await fxRes.json(); usdTRY = fxData.rates.TRY;
                let eurTry = fxData.rates.TRY / fxData.rates.EUR;
                document.querySelectorAll(".price-USDTRY").forEach(el => el.innerHTML = "₺ " + usdTRY.toFixed(2));
                document.querySelectorAll(".price-EURTRY").forEach(el => el.innerHTML = "₺ " + eurTry.toFixed(2));
            }}
            if(xauUSD > 0 && usdTRY > 0) {{
                let gramAltinTL = (xauUSD * usdTRY) / 31.1034768;
                document.querySelectorAll(".price-GRAMGOLD").forEach(el => el.innerHTML = "₺ " + gramAltinTL.toFixed(2));
            }}
            if(xagUSD > 0 && usdTRY > 0) {{
                let gramGumusTL = (xagUSD * usdTRY) / 31.1034768;
                document.querySelectorAll(".price-GRAMSILVER").forEach(el => el.innerHTML = "₺ " + gramGumusTL.toFixed(2));
            }}
        }} catch(e) {{ console.log("Canlı fiyat hatası", e); }}
    }}
    canliFiyatlariGuncelle(); setInterval(canliFiyatlariGuncelle, 5000);

    // ================= CANLI VE SERVER-SIDE HABER YÜKLEYİCİ =================
    async function haberleriYukle() {{
        let container = document.getElementById("haberler-grid");
        let statusSpan = document.getElementById("guncelleme-tarihi");
        if(!container) return;
        
        try {{
            let res = await fetch('/api/haberler');
            let data = await res.json();
            
            if(data && data.length > 0) {{
                let html = "";
                data.forEach(item => {{
                    let formattedDate = item.date;
                    try {{
                        let d = new Date(item.date);
                        if(!isNaN(d)) formattedDate = d.toLocaleString('tr-TR', {{ day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }});
                    }} catch(e) {{}}

                    html += `
                    <div style="background:var(--bg-card); border:1px solid var(--border-color); border-radius:12px; padding:16px;">
                        <a href="${{item.link}}" target="_blank" style="color:var(--text-main); text-decoration:none; font-weight:600; display:block; line-height:1.4;">${{item.title}}</a>
                        <div style="color:var(--text-sub); font-size:12px; margin-top:10px;">📅 ${{formattedDate}}</div>
                    </div>`;
                }});
                container.innerHTML = html;
                if(statusSpan) statusSpan.innerHTML = "⏰ Son Güncelleme: " + new Date().toLocaleTimeString('tr-TR', {{hour: '2-digit', minute:'2-digit'}});
            }} else {{
                container.innerHTML = '<p style="color:var(--text-sub);">Güncel haber verisine ulaşılamadı.</p>';
            }}
        }} catch(e) {{
            console.log("Haber yükleme hatası:", e);
            container.innerHTML = '<p style="color:#ef4444;">Haberler yüklenirken bağlantı hatası oluştu.</p>';
        }}
    }}
    haberleriYukle();
    setInterval(haberleriYukle, 180000);
    </script>
    </body>
    </html>
    """

# ====================== TRADINGVIEW WIDGET ======================
def tradingview_widget(symbol, title, price_class=""):
    live_badge = f'<div class="live-price-box {price_class}">Canlı Fiyat</div>' if price_class else '<div class="live-price-box">Canlı Grafik</div>'
    return f"""
    <div class="card">
        <div class="card-header">
            <span class="card-title">{title} <span class="symbol-tag">{symbol}</span></span>
            {live_badge}
        </div>
        <div class="chart-wrapper">
            <div class="tradingview-widget-container" style="height:100%;width:100%">
              <div class="tradingview-widget-container__widget" style="height:calc(100% - 32px);width:100%"></div>
              <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>
              {{
              "autosize": true,
              "symbol": "{symbol}",
              "interval": "D",
              "timezone": "Europe/Istanbul",
              "theme": "dark",
              "style": "1",
              "locale": "tr",
              "allow_symbol_change": true,
              "calendar": false,
              "support_host": "https://www.tradingview.com"
              }}
              </script>
            </div>
        </div>
    </div>
    """

# ====================== LİSANS UYARI KARTLARI ======================
def bist100_uyari_karti():
    return """
    <div class="card">
        <div class="card-header">
            <span class="card-title">BİST 100 <span class="symbol-tag">BIST:XU100</span></span>
            <div class="live-price-box" style="color:#ef4444; border-color:rgba(239,68,68,0.3); background:rgba(239,68,68,0.08);">404 NOT FOUND</div>
        </div>
        <div class="warning-card-box">
            <div class="warning-title">⚠️ 404 NOT FOUND / TEMPLATE ERROR</div>
            <div class="warning-text">
                TradingView widget'ı BIST:XU100 sembolünü iframe içinde dış sitelerde gösterilmesini lisans kısıtlamaları nedeniyle engelliyor. Borsa İstanbul verileri ücretli lisansa tabidir.
            </div>
            <a href="https://tr.tradingview.com/symbols/BIST-XU100/" target="_blank" class="warning-btn">
                🔗 BIST100 İÇİN BU SİTEYİ KULLANIN
            </a>
        </div>
    </div>
    """

def nasdaq100_uyari_karti():
    return """
    <div class="card">
        <div class="card-header">
            <span class="card-title">NASDAQ 100 <span class="symbol-tag">NASDAQ:NDX</span></span>
            <div class="live-price-box" style="color:#ef4444; border-color:rgba(239,68,68,0.3); background:rgba(239,68,68,0.08);">404 NOT FOUND</div>
        </div>
        <div class="warning-card-box">
            <div class="warning-title">⚠️ 404 NOT FOUND / TEMPLATE ERROR</div>
            <div class="warning-text">
                TradingView widget'ı NDX sembolünü iframe içinde dış sitelerde gösterilmesini lisans kısıtlamaları nedeniyle engelliyor.
            </div>
            <a href="https://tr.tradingview.com/symbols/NASDAQ-NDX/" target="_blank" class="warning-btn">
                🔗 NASDAQ100 İÇİN BUNU KULLANIN
            </a>
        </div>
    </div>
    """

# ====================== ROTANIN VE SAYFALARIN TANIMI ======================
@app.route('/')
def ana_sayfa():
    if not yetki_kontrol(): 
        return redirect('/login')
    
    icerik = f"""
    <div style="background: rgba(30, 41, 59, 0.4); border: 1px solid var(--border-color); border-left: 4px solid var(--accent-blue); border-radius: 14px; padding: 16px 20px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: center;">
        <span style="font-weight:700;">📡 Anlık Ekonomi Haberleri (Canlı Akış)</span>
        <span id="guncelleme-tarihi" style="font-size:12px; color:var(--accent-gold); background:rgba(251, 191, 36, 0.1); padding:4px 10px; border-radius:20px;">⏰ Yükleniyor...</span>
    </div>
    
    <div id="haberler-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; margin-bottom: 32px;">
        <p style="color:var(--text-sub);">Haberler yükleniyor, lütfen bekleyin...</p>
    </div>

    <h2 style="font-size:18px; margin-bottom:12px; font-weight:700;">📈 Öne Çıkan Piyasalar</h2>
    <div class="grid-container">
        {tradingview_widget("OANDA:XAUUSD", "ONS ALTIN", "price-XAUUSD")}
        {bist100_uyari_karti()}
    </div>
    """
    return ortak_html("Ana Sayfa", icerik)

@app.route('/doviz')
def doviz():
    if not yetki_kontrol(): 
        return redirect('/login')
    icerik = f"""
    <div class="grid-container">
        {tradingview_widget("FX_IDC:USDTRY", "USD / TRY", "price-USDTRY")}
        {tradingview_widget("FX_IDC:EURTRY", "EUR / TRY", "price-EURTRY")}
    </div>
    """
    return ortak_html("Döviz & Pariteler", icerik)

@app.route('/metaller')
def metaller():
    if not yetki_kontrol(): 
        return redirect('/login')
    icerik = f"""
    <div class="grid-container">
        {tradingview_widget("FX_IDC:XAUTRYG", "GRAM ALTIN (TL)", "price-GRAMGOLD")}
        {tradingview_widget("OANDA:XAUUSD", "ONS ALTIN ($)", "price-XAUUSD")}
        {tradingview_widget("FX_IDC:XAGTRYG", "GRAM GÜMÜŞ (TL)", "price-GRAMSILVER")}
        {tradingview_widget("OANDA:XAGUSD", "ONS GÜMÜŞ ($)", "price-XAGUSD")}
    </div>
    """
    return ortak_html("Değerli Metaller", icerik)

@app.route('/endeksler')
def endeksler():
    if not yetki_kontrol(): 
        return redirect('/login')
    icerik = f"""
    <div class="grid-container">
        {nasdaq100_uyari_karti()}
        {bist100_uyari_karti()}
    </div>
    """
    return ortak_html("Borsalar", icerik)

@app.route('/ai-asistan')
def ai_asistan():
    if not yetki_kontrol(): 
        return redirect('/login')
    icerik = """
    <div class="card" style="max-width: 800px; margin: 0 auto; padding: 30px;">
        <h3 style="margin-bottom: 12px; color: var(--accent-blue);">🤖 Finansal Yapay Zeka (Gemini AI)</h3>
        <div id="chat-box" style="background: #0b0f19; border: 1px solid var(--border-color); border-radius: 12px; height: 380px; padding: 16px; overflow-y: auto; margin-bottom: 16px; display: flex; flex-direction: column; gap: 12px;">
            <div style="background: rgba(56,189,248,0.1); padding: 12px; border-radius: 10px; max-width: 80%; border: 1px solid rgba(56,189,248,0.2);">
                <strong style="color: var(--accent-blue);">Asistan:</strong> Merhaba! Piyasalar, altın veya döviz hakkında sorularınızı sorabilirsiniz.
            </div>
        </div>
        <div style="display: flex; gap: 10px;">
            <input type="text" id="user-input" placeholder="Bir soru yazın..." style="flex: 1; padding: 12px; background: #0b0f19; border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; color: white; outline: none;">
            <button onclick="mesajGonder()" style="padding: 0 24px; background: linear-gradient(135deg, #38bdf8, #0284c7); border: none; border-radius: 10px; color: white; font-weight: 600; cursor: pointer;">Gönder</button>
        </div>
    </div>
    <script>
    async function mesajGonder() {
        let input = document.getElementById("user-input");
        let box = document.getElementById("chat-box");
        let text = input.value.trim();
        if(!text) return;
        
        box.innerHTML += `<div style="background: rgba(255,255,255,0.05); padding: 12px; border-radius: 10px; align-self: flex-end;"><strong>Siz:</strong> ${text}</div>`;
        input.value = "";
        
        try {
            let response = await fetch('/api/ask', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text })
            });
            let data = await response.json();
            box.innerHTML += `<div style="background: rgba(56,189,248,0.1); padding: 12px; border-radius: 10px; align-self: flex-start;"><strong style="color: var(--accent-blue);">Asistan:</strong><br>${data.reply}</div>`;
            box.scrollTop = box.scrollHeight;
        } catch (e) {
            box.innerHTML += `<div style="color:red;">Hata oluştu!</div>`;
        }
    }
    </script>
    """
    return ortak_html("Yapay Zeka Asistanı", icerik)

@app.route('/api/ask', methods=['POST'])
def api_ask():
    if not yetki_kontrol(): 
        return jsonify({"error": "Yetkisiz"})
    user_message = request.json.get("message", "")
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(f"Sen finans asistanısın. Yatırım tavsiyesi vermeden Türkçe cevapla: {user_message}")
        return jsonify({"reply": response.text})
    except Exception as e:
        return jsonify({"reply": "Şu an yanıt üretilemiyor."})

@app.route('/geri-bildirim', methods=['GET', 'POST'])
def geri_bildirim():
    if not yetki_kontrol(): 
        return redirect('/login')
    if request.method == 'POST':
        yeni_veri = {"zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "tur": request.form.get('tur'), "icerik": request.form.get('icerik')}
        veri_listesi = []
        if os.path.exists(FEEDBACK_FILE):
            try:
                with open(FEEDBACK_FILE, "r", encoding="utf-8") as f: 
                    veri_listesi = json.load(f)
            except: 
                pass
        veri_listesi.append(yeni_veri)
        with open(FEEDBACK_FILE, "w", encoding="utf-8") as f: 
            json.dump(veri_listesi, f, ensure_ascii=False, indent=4)

    icerik = """
    <div class="card" style="max-width: 600px; margin: 0 auto; padding: 30px;">
        <h3>📝 Sorun Bildir / Öneri Yap</h3>
        <form method="POST" style="margin-top:15px;">
            <select name="tur" style="width:100%; padding:10px; background:#0b0f19; border:1px solid rgba(255,255,255,0.1); color:white; border-radius:8px; margin-bottom:12px;">
                <option value="Hata">Hata Bildirimi</option>
                <option value="Öneri">Öneri</option>
            </select>
            <textarea name="icerik" rows="4" placeholder="Mesajınız..." required style="width:100%; padding:10px; background:#0b0f19; border:1px solid rgba(255,255,255,0.1); color:white; border-radius:8px; margin-bottom:12px;"></textarea>
            <button type="submit" style="width:100%; padding:12px; background:#38bdf8; border:none; border-radius:8px; color:white; font-weight:600; cursor:pointer;">Gönder</button>
        </form>
    </div>
    """
    return ortak_html("Sorun Bildir & Öneri", icerik)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

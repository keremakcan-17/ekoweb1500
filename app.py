# ====================== HABER ÇEKME FONKSİYONU (GÜNCEL) ======================
def haberleri_getir():
    # Güncel Ekonomi RSS Kaynakları (Yedekli)
    rss_kaynaklari = [
        "https://www.aa.com.tr/tr/rss/default?cat=ekonomi",      # AA Canlı Ekonomi
        "https://www.dunya.com/rss?kategori=ekonomi",             # Dünya Gazetesi Ekonomi
        "https://www.bloomberght.com/rss"                        # Bloomberg HT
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
                    
                    # Başlık temizliği
                    baslik = baslik.strip().replace('<![CDATA[', '').replace(']]>', '')

                    # Tarih Formatlama
                    tarih_str = "Güncel"
                    if pubDate:
                        try:
                            # Farklı RSS tarih formatlarını yakala
                            for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S GMT", "%a, %d %b %Y %H:%M:%S +0300"):
                                try:
                                    tarih_obj = datetime.strptime(pubDate.strip(), fmt)
                                    tarih_str = tarih_obj.strftime("%d.%m.%Y %H:%M")
                                    break
                                except:
                                    continue
                        except:
                            tarih_str = datetime.now().strftime("%d.%m.%Y %H:%M")

                    if baslik:
                        haberler.append({'baslik': baslik, 'link': link, 'tarih': tarih_str})
                
                if len(haberler) > 0:
                    return haberler
        except Exception as e:
            continue

    # Tüm servisler başarısız olursa anlık saat ile dinamik haberler
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M")
    return [
        {'baslik': 'Küresel Piyasalar ve Merkez Bankaları Faiz Kararları Takip Ediliyor', 'link': 'https://www.bloomberght.com', 'tarih': now_str},
        {'baslik': 'Borsa İstanbul Piyasa Özetleri ve Güncel Hisseler', 'link': 'https://www.bloomberght.com', 'tarih': now_str},
        {'baslik': 'Döviz ve Emtia Piyasalarında Son Durum', 'link': 'https://www.bloomberght.com', 'tarih': now_str}
    ]

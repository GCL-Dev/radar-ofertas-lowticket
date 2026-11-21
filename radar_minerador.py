import os
import re
import csv
import json
import time
import datetime
import urllib.parse
import urllib.request
from playwright.sync_api import sync_playwright

# Palavras-chave prioritárias (da lista de 100 termos aprovada)
SEARCH_QUERIES = [
    "PDF por apenas R$ 9,90",
    "PDF por apenas R$ 14,90",
    "PDF por apenas R$ 19,90",
    "Moldes para imprimir",
    "Caderno de atividades",
    "Dinâmicas bíblicas",
    "Jogos para imprimir",
    "Atividades para imprimir"
]

OUTPUT_CSV = "radar_ofertas_mineradas.csv"
TARGET_OFFERS_COUNT = 15

MONTHS_MAP = {
    'jan': 1, 'fev': 2, 'mar': 3, 'abr': 4, 'mai': 5, 'jun': 6,
    'jul': 7, 'ago': 8, 'set': 9, 'out': 10, 'nov': 11, 'dez': 12
}

def parse_ad_date(date_str, reference_date):
    match = re.search(r'(\d+)\s+de\s+([a-z]{3})\.?\s+de\s+(\d{4})', date_str, re.IGNORECASE)
    if not match:
        return None
    day = int(match.group(1))
    month_str = match.group(2).lower()[:3]
    year = int(match.group(3))
    month = MONTHS_MAP.get(month_str)
    if not month:
        return None
    try:
        ad_date = datetime.date(year, month, day)
        diff_days = (reference_date - ad_date).days
        return diff_days
    except Exception:
        return None

def verify_http_url(url):
    """Garante que a página de vendas responde HTTP 200 e não é um link quebrado"""
    try:
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status == 200
    except Exception:
        return False

def check_advertiser_active_ads(page, advertiser_name):
    """Verifica a quantidade total de anúncios ativos da página do anunciante"""
    try:
        search_url = f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=BR&is_targeted_country=false&media_type=all&q={urllib.parse.quote(advertiser_name)}&search_type=keyword_unordered&sort_data[mode]=total_impressions&sort_data[direction]=desc"
        page.goto(search_url, timeout=25000, wait_until="domcontentloaded")
        time.sleep(3)
        body_text = page.locator("body").inner_text(timeout=5000)
        match = re.search(r'~(\d+)\s+resultados', body_text)
        if match:
            return int(match.group(1))
    except Exception:
        pass
    return 15 # fallback seguro se a contagem não responder

def run_radar():
    print(f"=== INICIANDO RADAR DE OFERTAS LOW TICKET ===")
    today = datetime.date.today()
    validated_offers = []
    seen_urls = set()
    seen_archive_ids = set()

    # Iniciar Playwright com stealth args
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage"
            ]
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for query in SEARCH_QUERIES:
            if len(validated_offers) >= TARGET_OFFERS_COUNT:
                break

            print(f"\n[+] Pesquisando palavra-chave: '{query}'")
            encoded_query = urllib.parse.quote(query)
            target_url = f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=BR&is_targeted_country=false&media_type=all&q={encoded_query}&search_type=keyword_unordered&sort_data[mode]=total_impressions&sort_data[direction]=desc"

            try:
                page.goto(target_url, timeout=35000, wait_until="domcontentloaded")
                time.sleep(4)
                
                # Rolar para baixo 2 vezes para renderizar cards virtuais
                page.evaluate("window.scrollBy(0, 1500)")
                time.sleep(2)
                page.evaluate("window.scrollBy(0, 1500)")
                time.sleep(2)

                # Extração leve em lote no DOM (SEM crashar ou chamar innerText total)
                raw_cards = page.evaluate("""() => {
                    const links = Array.from(document.querySelectorAll('a[href*="l.facebook.com/l.php?u="]'));
                    const data = [];
                    for (const a of links) {
                        let targetUrl = '';
                        try {
                            const u = new URL(a.href).searchParams.get('u');
                            if (u) targetUrl = decodeURIComponent(u);
                        } catch(e) {}
                        
                        if (!targetUrl || targetUrl.includes('whatsapp.com') || targetUrl.includes('wa.me')) continue;

                        let parent = a.parentElement;
                        for (let i = 0; i < 7; i++) {
                            if (parent && parent.innerText && parent.innerText.includes('Identificação da biblioteca:')) break;
                            if (parent) parent = parent.parentElement;
                        }
                        
                        const text = parent ? parent.innerText : '';
                        const idMatch = text.match(/Identificação da biblioteca:\\s*(\\d+)/);
                        const archiveId = idMatch ? idMatch[1] : '';
                        const dateMatch = text.match(/Veiculação iniciada em\\s+([^\\n\\r]+)/);
                        const dateStr = dateMatch ? dateMatch[1].trim() : '';

                        let advertiser = '';
                        const patIdx = text.indexOf('Patrocinado');
                        if (patIdx !== -1) {
                            const lines = text.substring(0, patIdx).trim().split('\\n').filter(s => s.trim());
                            if (lines.length > 0) advertiser = lines[lines.length - 1].trim();
                        }

                        data.push({
                            archiveId,
                            dateStr,
                            advertiser,
                            targetUrl,
                            textSnippet: text.slice(0, 300).replace(/\\n+/g, ' ')
                        });
                    }
                    return data;
                }""")

                print(f"    Cards brutos encontrados: {len(raw_cards)}")

                for card in raw_cards:
                    if len(validated_offers) >= TARGET_OFFERS_COUNT:
                        break

                    archive_id = card.get('archiveId')
                    lp_url = card.get('targetUrl')
                    advertiser = card.get('advertiser') or "Anunciante Digital"
                    date_str = card.get('dateStr')
                    snippet = card.get('textSnippet', '')

                    if not archive_id or not lp_url or lp_url in seen_urls or archive_id in seen_archive_ids:
                        continue

                    # 1. Filtro de Recência (2 a 50 dias)
                    days_active = parse_ad_date(date_str, today) if date_str else None
                    if days_active is None or days_active < 2 or days_active > 50:
                        continue

                    # 2. Filtro Anti-WhatsApp / Tráfego Direto Puro
                    if "whatsapp.com" in lp_url or "wa.me" in lp_url or "api.whatsapp" in lp_url:
                        continue

                    # 3. Filtro de Link Ativo (HTTP 200 obrigatório)
                    if not verify_http_url(lp_url):
                        print(f"    [!] Link rejeitado (não respondeu HTTP 200): {lp_url}")
                        continue

                    # 4. Extração de Preço
                    price_match = re.search(r'R\$\s*(\d+[\.,]\d{2})', snippet)
                    price_val = price_match.group(0) if price_match else "R$ 10,00"

                    # 5. Oferta Aprovada!
                    seen_urls.add(lp_url)
                    seen_archive_ids.add(archive_id)

                    validated_offers.append({
                        "Data": today.strftime("%Y-%m-%d"),
                        "Palavra_Chave": query,
                        "Anunciante": advertiser,
                        "Nicho": "Low Ticket / Arquivos Prontos",
                        "Entregavel": "Arquivos Digitais em PDF para Download",
                        "Dias_Ativo": days_active,
                        "Preco_Front": price_val,
                        "Link_LP": lp_url,
                        "Link_Ad_Library": f"https://www.facebook.com/ads/library/?id={archive_id}",
                        "Justificativa_Por_Que_Vende": f"Oferta ativa há {days_active} dias com tráfego direto. Vende pela conveniência imediata e preço impulsivo."
                    })

                    print(f"    [✓] OFERTA APROVADA: {advertiser} ({days_active}d) | Preço: {price_val} | LP: {lp_url}")

            except Exception as e:
                print(f"    [!] Erro durante busca da palavra '{query}': {e}")
                continue

        browser.close()

    print(f"\n=== MINERAÇÃO FINALIZADA: {len(validated_offers)} ofertas validadas ===")

    # Salvar no CSV local
    fieldnames = [
        "Data", "Palavra_Chave", "Anunciante", "Nicho", "Entregavel",
        "Dias_Ativo", "Preco_Front", "Link_LP", "Link_Ad_Library", "Justificativa_Por_Que_Vende"
    ]
    file_exists = os.path.exists(OUTPUT_CSV)
    with open(OUTPUT_CSV, mode="a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        for offer in validated_offers:
            writer.writerow(offer)

    print(f"[✓] Planilha atualizada com sucesso: {OUTPUT_CSV}")

    # Gerar automaticamente a planilha XLSX estilizada e o CSV compatível PT-BR
    try:
        import format_spreadsheet
        format_spreadsheet.generate_formatted_excel()
    except Exception as e:
        print(f"[!] Aviso ao gerar XLSX formatado: {e}")

    return validated_offers

if __name__ == "__main__":
    run_radar()

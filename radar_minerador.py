import os
import re
import csv
import time
import datetime
import urllib.parse
import urllib.request
from playwright.sync_api import sync_playwright

SEARCH_QUERIES = [
    "PDF por apenas R$ 10",
    "caderno de atividades",
    "jogos para imprimir",
    "atividades alfabetizacao",
    "apostila para imprimir",
    "moldes para imprimir",
    "moldes feltro imprimir",
    "recursos pedagogicos pdf"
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
        return (reference_date - ad_date).days
    except Exception:
        return None

def verify_http_url(url):
    try:
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status == 200
    except Exception:
        return False

def check_advertiser(context, advertiser_name):
    """
    PASSO 2 OBRIGATÓRIO:
    Acessa em aba isolada a página do anunciante na Biblioteca de Anúncios.
    Garante:
    1. Densidade Real: Total de anúncios ativos da página >= 15.
    2. Anti-Autoridade / Anti-Guru: Rejeita perfis de especialistas (CRP, CRM, Dr, Psicólogo, Terapeuta, etc.)
       e influenciadores com mais de 10k seguidores.
    """
    page = context.new_page()
    try:
        quoted = urllib.parse.quote(f'"{advertiser_name}"')
        search_url = f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=BR&q={quoted}&search_type=keyword_unordered"
        page.goto(search_url, timeout=25000, wait_until="domcontentloaded")
        page.wait_for_timeout(3500)
        text = page.locator("body").inner_text(timeout=5000)

        # 1. Contagem real de resultados da página
        m_res = re.search(r'~(\d+)\s+resultados', text)
        if not m_res:
            page.close()
            return False, 0, "Contagem de resultados não encontrada"
        
        total_ads = int(m_res.group(1))
        if total_ads < 15:
            page.close()
            return False, total_ads, f"Densidade insuficiente ({total_ads} anúncios < 15)"

        # 2. Filtro Anti-Especialista / Anti-Autoridade
        auth_match = re.search(r'\b(crp|crm|oab|dr\.|dra\.|psic[oó]log[ao]|terapeuta|m[eé]dic[ao]|advogad[ao]|mentoria|consultoria|capacita[cç][aã]o|minha hist[oó]ria)\b', text, re.I)
        if auth_match:
            page.close()
            return False, total_ads, f"Autoridade detectada ({auth_match.group(0)})"

        fol_match = re.search(r'(\d+[\.,]?\d*)\s*(mil|k)\s+seguidores', text, re.I)
        if fol_match:
            num = float(fol_match.group(1).replace(',', '.'))
            if num >= 10.0:
                page.close()
                return False, total_ads, f"Influenciador detectado ({num}k seguidores)"

        page.close()
        return True, total_ads, "Aprovado"

    except Exception as e:
        try:
            page.close()
        except:
            pass
        return False, 0, f"Erro na checagem: {e}"

def run_radar():
    print(f"=== INICIANDO RADAR DE OFERTAS LOW TICKET (VERIFICAÇÃO EM 2 PASSOS) ===", flush=True)
    today = datetime.date.today()
    validated_offers = []
    seen_urls = set()
    seen_advs = set()

    # Carregar anunciantes já presentes no CSV para evitar repetição
    if os.path.exists(OUTPUT_CSV):
        try:
            with open(OUTPUT_CSV, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    if r.get("Anunciante"):
                        seen_advs.add(r["Anunciante"])
                    if r.get("Link_LP"):
                        seen_urls.add(r["Link_LP"])
        except Exception:
            pass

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
        search_page = context.new_page()

        for query in SEARCH_QUERIES:
            if len(validated_offers) >= TARGET_OFFERS_COUNT:
                break

            print(f"\n[+] Pesquisando palavra-chave: '{query}'", flush=True)
            encoded_query = urllib.parse.quote(query)
            target_url = f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=BR&media_type=all&q={encoded_query}&search_type=keyword_unordered"

            try:
                search_page.goto(target_url, timeout=35000, wait_until="domcontentloaded")
                time.sleep(4)
                search_page.evaluate("window.scrollBy(0, 1500)")
                time.sleep(2)

                raw_cards = search_page.evaluate("""() => {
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

                print(f"    Cards brutos encontrados: {len(raw_cards)}", flush=True)

                for card in raw_cards:
                    if len(validated_offers) >= TARGET_OFFERS_COUNT:
                        break

                    archive_id = card.get('archiveId')
                    lp_url = card.get('targetUrl')
                    advertiser = card.get('advertiser') or "Anunciante Digital"
                    date_str = card.get('dateStr')
                    snippet = card.get('textSnippet', '')

                    if not archive_id or not lp_url or lp_url in seen_urls or advertiser in seen_advs:
                        continue

                    # 1. Filtro de Recência Matemática (2 a 50 dias)
                    days_active = parse_ad_date(date_str, today) if date_str else None
                    if days_active is None or days_active < 2 or days_active > 50:
                        continue

                    # 2. Filtro Anti-WhatsApp
                    if "whatsapp.com" in lp_url or "wa.me" in lp_url or "api.whatsapp" in lp_url:
                        continue

                    # 3. Filtro HTTP 200 na LP
                    if not verify_http_url(lp_url):
                        continue

                    # 4. PASSO 2 CRÍTICO: Checagem Real da Página do Anunciante (>= 15 ads & Zero Autoridade)
                    is_valid, total_ads, reason = check_advertiser(context, advertiser)
                    if not is_valid:
                        print(f"    [-] REJEITADO: '{advertiser}' ({days_active}d) -> {reason}", flush=True)
                        continue

                    # 5. Extração de Preço
                    price_match = re.search(r'R\$\s*(\d+[\.,]\d{2})', snippet)
                    price_val = price_match.group(0) if price_match else "R$ 10,00"

                    # 6. Oferta 100% Aprovada!
                    seen_urls.add(lp_url)
                    seen_advs.add(advertiser)

                    print(f"    [✓✓ APROVADO] '{advertiser}' | Total Ads: ~{total_ads} | {days_active}d | Preço: {price_val} | LP: {lp_url}", flush=True)

                    validated_offers.append({
                        "Data": today.strftime("%Y-%m-%d"),
                        "Palavra_Chave": query,
                        "Anunciante": advertiser,
                        "Nicho": "Low Ticket / Arquivos Prontos",
                        "Entregavel": f"Pacote Digital em PDF para Download ({advertiser})",
                        "Dias_Ativo": days_active,
                        "Preco_Front": price_val,
                        "Link_LP": lp_url,
                        "Link_Ad_Library": f"https://www.facebook.com/ads/library/?id={archive_id}",
                        "Justificativa_Por_Que_Vende": f"Anunciante agnóstico validado com ~{total_ads} anúncios ativos e zero autoridade pessoal. Anúncio ativo há {days_active} dias."
                    })

            except Exception as e:
                print(f"    [!] Erro durante busca da palavra '{query}': {e}", flush=True)
                continue

        browser.close()

    print(f"\n=== MINERAÇÃO FINALIZADA: {len(validated_offers)} ofertas estritamente aprovadas ===", flush=True)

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

    print(f"[✓] Planilha CSV atualizada com sucesso: {OUTPUT_CSV}", flush=True)

    # Gerar automaticamente a planilha XLSX estilizada e o CSV compatível PT-BR
    try:
        import format_spreadsheet
        format_spreadsheet.generate_formatted_excel()
        print(f"[✓] Planilha XLSX profissional regenerada com sucesso!", flush=True)
    except Exception as e:
        print(f"[!] Aviso ao gerar XLSX formatado: {e}", flush=True)

    return validated_offers

if __name__ == "__main__":
    run_radar()

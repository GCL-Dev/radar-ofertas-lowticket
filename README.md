# 🛰️ Radar Diário de Ofertas Low Ticket (Nuvem 100% Autônoma)

Este repositório executa de forma 100% autônoma nos servidores do GitHub Actions **todos os dias às 07:00 da manhã (BRT)**, sem depender de computador ligado ou Antigravity aberto.

---

## ⚙️ O Que Este Robô Faz Diariamente:
1. **Varre a Meta Ads Library** nas palavras-chave validadas (`PDF por apenas R$ 9,90`, `Moldes para imprimir`, `Dinâmicas bíblicas`, etc.).
2. **Filtros Rigorosos de Validação:**
   - **Recência:** Apenas anúncios entre 2 e 50 dias ativos.
   - **Tráfego Direto Puro:** Descarta qualquer oferta com WhatsApp ou vendedora humanizada.
   - **Auditoria de Links:** Checa se o site da oferta responde `HTTP 200` (Zero links mortos).
   - **Ticket:** Filtra ofertas de R$ 5,90 a R$ 47,00 em arquivos digitais (PDFs/moldes).
   - **Sem Influenciadores:** Foco em ofertas que vendem pelo tráfego direto.
3. **Persistência Dupla:**
   - Atualiza a planilha `radar_ofertas_mineradas.csv` no próprio repositório (com histórico de commits).
   - Faz o upload / atualização da planilha no seu **Google Drive**.

---

## 🚀 Como Subir Para o Seu GitHub (Passo a Passo em 3 Minutos)

### Passo 1: Criar o Repositório no GitHub
1. Acesse [github.com/new](https://github.com/new).
2. Dê o nome de `radar-ofertas-lowticket`.
3. Marque como **Private** (Privado) e clique em **Create repository**.

### Passo 2: Subir os Arquivos desta Pasta
No terminal, dentro desta pasta (`D:\ANTIGRAVITY KIT\4-TEMPLATES-E-REFERENCIAS\radar-nuvem`), execute:
```bash
git init
git add .
git commit -m "feat: radar de mineracao diario na nuvem"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/radar-ofertas-lowticket.git
git push -u origin main
```

### Passo 3: Configurar o Google Drive (Opcional se quiser salvar no Drive)
1. No seu repositório no GitHub, vá em **Settings** > **Secrets and variables** > **Actions** > **New repository secret**.
2. Adicione o secret:
   - **Nome:** `GDRIVE_SERVICE_ACCOUNT_KEY`
   - **Valor:** O JSON da sua Service Account do Google Cloud com permissão no Google Drive.
3. *(Opcional)* Se quiser que o arquivo caia em uma pasta específica do Drive, crie o secret `GDRIVE_FOLDER_ID` com o ID da pasta.

> *Nota: Mesmo se você não colocar a chave do Google Drive imediatamente, o GitHub Actions continuará rodando todo dia às 7h, salvando o histórico no repositório e disponibilizando o download do CSV na aba "Actions".*

### Passo 4: Testar Agora com 1 Clique
1. Vá na aba **Actions** do seu repositório no GitHub.
2. Clique no workflow **"Radar Diário de Ofertas Low Ticket (7h BRT)"**.
3. Clique em **Run workflow** para ver o robô minerando na nuvem ao vivo!

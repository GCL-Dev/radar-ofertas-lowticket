import os
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

CSV_FILENAME = "radar_ofertas_mineradas.csv"

def upload_to_drive():
    creds_raw = os.environ.get("GDRIVE_SERVICE_ACCOUNT_KEY")
    folder_id = os.environ.get("GDRIVE_FOLDER_ID") # opcional

    if not creds_raw:
        print("[!] GDRIVE_SERVICE_ACCOUNT_KEY não encontrada nas variáveis de ambiente.")
        print("[i] O arquivo CSV foi gerado e salvo localmente como artefato no repositório.")
        return

    try:
        service_account_info = json.loads(creds_raw)
        credentials = service_account.Credentials.from_service_account_info(
            service_account_info,
            scopes=['https://www.googleapis.com/auth/drive']
        )
        service = build('drive', 'v3', credentials=credentials)

        # Verificar se o arquivo já existe no Drive
        query = f"name = '{CSV_FILENAME}' and trashed = false"
        if folder_id:
            query += f" and '{folder_id}' in parents"
        
        results = service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
        files = results.get('files', [])

        media = MediaFileUpload(CSV_FILENAME, mimetype='text/csv', resumable=True)

        if files:
            # Atualiza o arquivo existente
            file_id = files[0]['id']
            updated_file = service.files().update(
                fileId=file_id,
                media_body=media
            ).execute()
            print(f"[✓] Planilha no Google Drive ATUALIZADA com sucesso! (ID: {file_id})")
        else:
            # Cria novo arquivo
            file_metadata = {'name': CSV_FILENAME}
            if folder_id:
                file_metadata['parents'] = [folder_id]
            new_file = service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            print(f"[✓] Planilha CRIADA no Google Drive com sucesso! (ID: {new_file.get('id')})")

    except Exception as e:
        print(f"[!] Erro ao subir para o Google Drive: {e}")

if __name__ == "__main__":
    upload_to_drive()

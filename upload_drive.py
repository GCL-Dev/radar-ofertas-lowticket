import os
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

FILES_TO_UPLOAD = [
    ("radar_ofertas_mineradas.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    ("radar_ofertas_mineradas.csv", "text/csv"),
    ("radar_ofertas_mineradas_excel_ptbr.csv", "text/csv")
]

def upload_to_drive():
    creds_raw = os.environ.get("GDRIVE_SERVICE_ACCOUNT_KEY")
    folder_id = os.environ.get("GDRIVE_FOLDER_ID")

    if not creds_raw:
        print("[!] GDRIVE_SERVICE_ACCOUNT_KEY não encontrada nas variáveis de ambiente.")
        print("[i] Os arquivos foram gerados e salvos localmente como artefatos no repositório.")
        return

    try:
        service_account_info = json.loads(creds_raw)
        credentials = service_account.Credentials.from_service_account_info(
            service_account_info,
            scopes=['https://www.googleapis.com/auth/drive']
        )
        service = build('drive', 'v3', credentials=credentials)

        for filename, mime_type in FILES_TO_UPLOAD:
            if not os.path.exists(filename):
                continue

            query = f"name = '{filename}' and trashed = false"
            if folder_id:
                query += f" and '{folder_id}' in parents"
            
            results = service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
            files = results.get('files', [])

            media = MediaFileUpload(filename, mimetype=mime_type, resumable=True)

            if files:
                file_id = files[0]['id']
                updated_file = service.files().update(
                    fileId=file_id,
                    media_body=media
                ).execute()
                print(f"[✓] {filename} no Google Drive ATUALIZADO com sucesso! (ID: {file_id})")
            else:
                file_metadata = {'name': filename}
                if folder_id:
                    file_metadata['parents'] = [folder_id]
                new_file = service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields='id'
                ).execute()
                print(f"[✓] {filename} no Google Drive CRIADO com sucesso! (ID: {new_file.get('id')})")

    except Exception as e:
        print(f"[!] Erro ao subir para o Google Drive: {e}")

if __name__ == "__main__":
    upload_to_drive()

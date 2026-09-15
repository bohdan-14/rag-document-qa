from pypdf import PdfReader


def load_document(filepath: str) -> str:
    try:
        if filepath.endswith('.txt'):
            with open(filepath, 'r') as f:
                text = f.read()
            return text
        elif filepath.endswith('.pdf'):
            reader = PdfReader(filepath)
            full_text = ''
            for page in reader.pages:
                full_text += page.extract_text()
            return full_text
        else:
            print('File type not supported')
            return ''
    except Exception as e:
        print(f'Ошибка чтения файла:{e}')
        return ''


# # ---------------------------------------------------------------------------------------------------------------------

def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


# ---------------------------------------------------------------------------------------------------------------------

from openai import OpenAI, embeddings
import os
from dotenv import load_dotenv
load_dotenv()

def get_embedding(text: str) -> list[float]:
    try:
        client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

        response = client.embeddings.create(
            model = 'text-embedding-3-small',
            input = text
        )

        vector = response.data[0].embedding
        print(len(vector))
        return vector
    except Exception as e:
        print(f'Ошибка при эмбеддинге: {e}')
        return None


 # ---------------------------------------------------------------------------------------------------------------------

import psycopg

def create_table():
    try:
        conn = psycopg.connect(
            dbname=os.getenv('DB_NAME'),
            user=os.getenv('DB_USER'),
            host=os.getenv('DB_HOST'),
            port=os.getenv('DB_PORT'),
        )
        cur = conn.cursor()
        cur.execute('''
                CREATE TABLE IF NOT EXISTS chunks (
                     id SERIAL PRIMARY KEY,
                     content TEXT,
                     embedding VECTOR(1536))
                ''')
        conn.commit()

        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f'Ошибки при создании таблицы: {e}')
        return False



# ---------------------------------------------------------------------------------------------------------------------
def save_chunks(content: str, embedding: list[float]):
    try:
        conn = psycopg.connect(
            dbname=os.getenv('DB_NAME'),
            user=os.getenv('DB_USER'),
            host=os.getenv('DB_HOST'),
            port=os.getenv('DB_PORT'),
        )
        cur = conn.cursor()

        cur.execute(
             "INSERT INTO chunks (content, embedding) VALUES (%s, %s)",
             (content, embedding)
        )
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f'Ошибка при сохранении чанка: {e}')
        return False


if __name__ == '__main__':
        text = load_document('documents/text.txt')
        chunks = chunk_text(text, 15, 3)
        for chunk in chunks:
            vector_chunk = get_embedding(chunk)
            save_chunks(chunk, vector_chunk)
        table_created = create_table()
        print(f'Чанков: {len(chunks)}, таблица: {table_created}')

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


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


from openai import OpenAI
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


from pgvector.psycopg import register_vector

def search_similar_chunks(question: str, top_k: int = 3) -> list[str]:
    try:
        question_vector = get_embedding(question)

        conn = psycopg.connect(
             dbname=os.getenv('DB_NAME'),
             user=os.getenv('DB_USER'),
             host=os.getenv('DB_HOST'),
             port=os.getenv('DB_PORT'),
        )
        register_vector(conn)
        cur = conn.cursor()
        cur.execute(
            'SELECT content FROM chunks ORDER BY embedding <-> %s::vector LIMIT %s',
            (question_vector, top_k)
        )
        rows = cur.fetchall()
        result = [row[0] for row in rows]
        conn.close()
        cur.close()
        return result
    except Exception as e:
        print (f'Оибка при извлечении: {e}')


import anthropic

def generate_answer(question: str, context: str) -> str:
    try:
        API = os.getenv('API_ANTHROPIC')
        client = anthropic.Anthropic(api_key=API)

        response = client.messages.create(
            model='claude-opus-5',
            max_tokens=1024,
            system=f"На любой запрос отвечай, исключительно, отталкиваясь от {context}",
            messages = [{
                'role': 'user',
                'content': question,
            }]
        )

        user_reply = ''
        for block in response.content:
             if block.type == 'text':
                 user_reply = block.text
        return user_reply
    except Exception as e:
        print(f'Ошибка API: {e}')
        return ''


if __name__ == '__main__':
        text = load_document('documents/text.txt')
        # chunks = chunk_text(text, 15, 3)
        # for chunk in chunks:
        #     vector_chunk = get_embedding(chunk)
        #     save_chunks(chunk, vector_chunk)
        # table_created = create_table()
        # print(f'Чанков: {len(chunks)}, таблица: {table_created}')
        question = "What about Mordor?"
        found_chunks = search_similar_chunks(question)
        print(found_chunks)
        context = '\n'.join(found_chunks)
        answer = generate_answer(question, context)
        print(answer)


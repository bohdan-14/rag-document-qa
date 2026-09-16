from fastapi import FastAPI
from pydantic import BaseModel
from main import search_similar_chunks, generate_answer

# 1. Приложение для адресов-обработчиков
app = FastAPI()

# 2. Описание формы, в которой придут данные
class QuestionRequest(BaseModel):
    question: str

# 3. Обработчик
@app.post('/ask')
def ask_question(request: QuestionRequest):
    search_result = search_similar_chunks(request.question)
    result = '\n'.join(search_result)
    answer = generate_answer(request.question, result)
    return {'message': answer}
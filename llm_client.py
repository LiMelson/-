# llm_client.py
from volcenginesdkarkruntime import Ark
from config import API_KEY, BASE_URL, MAX_RETRIES, RETRY_DELAY
from tools import retry_decorator

class Your_Client:
    def __init__(self, model:str):
        self.model=model
        self.client=Ark(
    api_key=API_KEY, 
    base_url=BASE_URL  
)
    @retry_decorator()  # 模型调用失败自动重试
    def generate(self, prompt: str, system_prompt: str) -> str:
        """调用LLM API生成回复"""
        print("正在调用大模型...")
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.3,
            max_tokens=200
        )
        answer = response.choices[0].message.content
        print("大语言模型响应成功！")
        return answer
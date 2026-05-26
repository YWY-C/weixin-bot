import time
import requests
from dataclasses import dataclass, field

version = "1.0.1"


def log(message, level="INFO"):
    print(f"[{level}] {message}")


@dataclass
class DusConfig:
    api_key: str
    base_url: str
    model1: str = "deepseek-chat"
    prompt: str = "你是一个有帮助的AI助手。"
    api_type: str = "openai"  # "openai" or "anthropic"


class DusAPI:
    """兼容 OpenAI 和 Anthropic 两种 API 格式。"""

    def __init__(self, config: DusConfig):
        self.config = config
        self.DS_NOW_MOD = config.model1
        self.api_key = config.api_key
        self.base_url = config.base_url.rstrip('/')
        self.api_type = config.api_type

    def chat(self, message, model=None, stream=False, prompt=None, history=None):
        if model is None:
            model = self.DS_NOW_MOD
        if prompt is None:
            prompt = self.config.prompt

        if self.api_type == "openai":
            return self._chat_openai(message, model, prompt, history)
        else:
            return self._chat_anthropic(message, model, prompt, history)

    def _chat_openai(self, message, model, prompt, history):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        messages = [{"role": "system", "content": prompt}]
        if history:
            for h in history:
                role = "assistant" if h.get('attr') == 'self' else "user"
                t = h.get('time', '')
                content = f"[{t}] {h.get('content', '')}" if t else h.get('content', '')
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": message})

        payload = {
            "model": model,
            "max_tokens": 1024,
            "messages": messages,
        }
        api_endpoint = f"{self.base_url}/v1/chat/completions"

        return self._do_request(api_endpoint, headers, payload, model, is_openai=True)

    def _chat_anthropic(self, message, model, prompt, history):
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        messages = []
        if history:
            for h in history:
                role = "assistant" if h.get('attr') == 'self' else "user"
                t = h.get('time', '')
                content = f"[{t}] {h.get('content', '')}" if t else h.get('content', '')
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": message})

        payload = {
            "model": model,
            "max_tokens": 1024,
            "system": prompt,
            "messages": messages,
        }
        api_endpoint = f"{self.base_url}/v1/messages"

        return self._do_request(api_endpoint, headers, payload, model, is_openai=False)

    def _do_request(self, endpoint, headers, payload, model, is_openai):
        retry_delays = [2, 4, 8, 16, 32]
        max_retries = 5
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
                response.raise_for_status()
                response.encoding = 'utf-8'
                data = response.json()

                if is_openai:
                    result = data['choices'][0]['message']['content']
                else:
                    result = data['content'][0]['text']

                if attempt > 0:
                    log(message=f"API 第 {attempt} 次重试成功：{result[:100]}...")
                else:
                    log(message=f"API 返回成功：{result[:100]}...")
                return result

            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    delay = retry_delays[attempt]
                    log(level="WARNING", message=f"API 第 {attempt + 1} 次失败（{type(e).__name__}），{delay}s 后重试...")
                    time.sleep(delay)
                else:
                    log(level="ERROR", message=f"API 已重试 {max_retries} 次，最终失败: {last_error}")

        return "API接口失效，请联系管理员"

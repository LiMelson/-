# tools.py
import requests
import time
from tavily import TavilyClient
from config import AMAP_WEATHER_KEY, AMAP_WEATHER_URL, AMAP_CITY_CODE_URL, TAVILY_API_KEY,MAX_RETRIES,RETRY_DELAY,API_KEY,BASE_URL,MODEL

# 通用重试装饰器
def retry_decorator(max_retries=MAX_RETRIES, delay=RETRY_DELAY):
    def decorator(func):
        def wrapper(*args, **kwargs):
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    retries += 1
                    print(f"【工具重试】{func.__name__} 第{retries}次重试（错误：{e}）")
                    time.sleep(delay)
            return f"错误：{func.__name__} 调用失败（已重试{max_retries}次）"
        return wrapper
    return decorator
def translate_to_zh(text: str) -> str:
    """将英文文本转为中文"""
    if not API_KEY:
        return text  # 无API则返回原文
    try:
        from volcenginesdkarkruntime import Ark
        client=Ark(
            api_key=API_KEY, 
            base_url=BASE_URL  
        )
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "你是一个翻译助手，只需要将输入的英文文本翻译成准确、流畅的中文，不要添加任何额外内容。"},
                {"role": "user", "content": text}
            ],
            temperature=0.1
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"【翻译失败】{e}")
        return text
# 查天气工具
@retry_decorator()
def get_city_code(city: str) -> str:
    """将城市名（如北京）转为高德城市编码（如110000）"""
    url = AMAP_CITY_CODE_URL.format(city=city, key=AMAP_WEATHER_KEY)
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    data = response.json()
    if data['status'] != '1' or not data['districts']:
        raise ValueError(f"无法获取{city}的城市编码")
    city_code = data['districts'][0]['adcode']
    return city_code
@retry_decorator()
def get_weather(city: str) -> str:
    """查询国内城市实时天气（高德API）"""
    # 第一步：获取城市编码
    city_code = get_city_code(city)
    # 第二步：查询天气
    url = AMAP_WEATHER_URL.format(city_code=city_code, key=AMAP_WEATHER_KEY)
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    data = response.json()
    
    if data['status'] != '1' or not data['lives']:
        raise ValueError(f"无法获取{city}的天气信息")
    
    live_weather = data['lives'][0]
    weather_desc = live_weather['weather']  # 天气描述（晴/阴/雨）
    temp_c = live_weather['temperature']   # 气温
    wind = live_weather['winddirection'] + live_weather['windpower']  # 风向风力
    return f"{city}当前天气:{weather_desc}，气温{temp_c}℃，{wind}风"
# 查景点工具
@retry_decorator()
def get_attraction(city: str, weather: str, adjust_keyword: str="备选", preference: str="") -> str:
    if not TAVILY_API_KEY:
        return "错误:未配置TAVILY_API_KEY环境变量。"
    
    tavily = TavilyClient(api_key=TAVILY_API_KEY)
    # 构造查询（结合偏好）
    base_query = f"'{city}' 在'{weather}'天气下最值得去的旅游景点推荐及理由"
    if preference:
        base_query += f"，用户偏好{preference}类型的景点"
    
    if adjust_keyword:
        if adjust_keyword == "备选":
            query = f"'{city}' 在'{weather}'天气下第二推荐的旅游景点（备选）及理由"
            if preference:
                query += f"，优先满足{preference}偏好"
        else:
            query = f"{base_query}，优先推荐{adjust_keyword}的景点"
    else:
        query = base_query

    response = tavily.search(query=query, search_depth="basic", include_answer=True, timeout=10, language="zh")
    if response.get("answer"):
        result = response["answer"]
        # 判断是否为英文（简单判断：包含大量英文字母/无中文）
        if not any('\u4e00' <= char <= '\u9fff' for char in result):
            result = translate_to_zh(result)
        return result
    
    # 格式化原始结果并翻译
    formatted_results = []
    for result in response.get("results", []):
        title = result['title']
        content = result['content'][:200]
        # 翻译标题和内容（如果是英文）
        if not any('\u4e00' <= char <= '\u9fff' for char in title):
            title = translate_to_zh(title)
        if not any('\u4e00' <= char <= '\u9fff' for char in content):
            content = translate_to_zh(content)
        formatted_results.append(f"- {title}：{content}")
    
    if not formatted_results:
        return "抱歉，没有找到相关的旅游景点推荐。"
    
    return "根据搜索，为您推荐以下景点：\n" + "\n".join(formatted_results)

# 工具字典（供主程序调用）
available_tools = {
    "get_weather": get_weather,
    "get_attraction": get_attraction,
}
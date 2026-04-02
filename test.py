import requests
 
API_KEY = "sk-DJREr_GLMoN6_Rselu6Vig"  

BASE_URL = "http://13.234.214.173:4000"

MODEL = "gemini-2.5-flash"
 
headers = {

    "Authorization": f"Bearer {API_KEY}",

    "Content-Type": "application/json"

}
 
data = {

    "model": MODEL,

    "messages": [{"role": "user", "content": "Hello, Gemini!"}],

    "max_tokens": 1000,

    "temperature": 0.7

}
 
response = requests.post(

    f"{BASE_URL}/chat/completions",

    headers=headers,

    json=data,

    timeout=45

)
 
if response.status_code == 200:

    result = response.json()

    print(result["choices"][0]["message"]["content"])

else:

    print("Error:", response.status_code, response. Text)
 
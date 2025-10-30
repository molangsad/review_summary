
# from langchain_openai import ChatOpenAI # 챗 모델
# from langchain_openai import OpenAI  # 완성형 모델
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
import os, dotenv
# 매 input 마다 지침 역할을 프롬프트와 같이 입력하여 output의 편차를 줄이고자 함
dotenv.load_dotenv()
template_exam = """
 당신은 리뷰 요약 전문가입니다. 
아래에 제공된 식당 리뷰 데이터를 분석하여, 5줄로 요약해 주세요. 
각 요약문 앞에 목록 번호를 붙이세요.
리뷰 원문에 없는 정보는 추가하지 마세요.
"""
PROMPT = """
{review}
너는 리뷰 요약 및 평가 전문가야.
아래 매장 리뷰들(여러 출처, 최신/과거 혼재)을 읽고, 반드시 아래 JSON만 출력해.

출력 스키마(이 키/형식 그대로):
{{
  "one_liner": "30~40자 핵심 한 줄 평",
  "rating": 4.3,
  "complain": ["불만사항1", "불만사항2"]
}}

작성 규칙:
- 출력은 **JSON 한 덩어리만** 내고, 그 외 텍스트/설명/코드블록(``` 등)은 절대 포함하지 말 것.
- 언어는 한국어. 간결하고 사실 기반으로. 과장 금지, 이모지/해시태그 금지.
- "rating"은 **1.0~5.0** 사이 **소수점 한 자리**의 숫자(float)로. 근거 부족/리뷰 적으면 **3.0**에 가깝게 보수적.
- "complain"은 **리뷰에 실제로 나타난 반복/빈번한 불만**만 추출(1~2개). 사소한/단발성은 제외.
- 상반된 평이 있으면 **빈도/최근성**을 가볍게 반영해 평균적 체감 품질로 판단.
- 중복/동의어는 합치고, 각 항목은 **25자 내외**로 짧게.
- 매장명/출처/별점 숫자 등 메타는 본문에 넣지 말 것(오직 JSON 키만).

"""
prompt = PromptTemplate(template = PROMPT,
                        input_variables = ['review'])


# # 문장완성형 모델인 gpt-3.5-turbo
# llm = OpenAI(model_name="gpt-3.5-turbo",
#                  temperature=0)

# # local ollama 서버
# from langchain_ollama.llms import OllamaLLM
# chat_llm = OllamaLLM(
#     base_url='http://127.0.0.1:11434',
#     #model = 'llama2' # 명령 메시지에 따라 약 2~5분 정도 추론 소요
#     model = 'llama3.1' #
# )

# remote ollama 서버
from langchain_ollama.llms import OllamaLLM
chat_llm = OllamaLLM(
    base_url = os.getenv('OLLAMA_REMOTE_HOST'),
    # base_url = os.getenv('OLLAMA_HOST'),
    #model = 'llama2' # 명령 메시지에 따라 약 2~5분 정도 추론 소요
    model = 'llama3.1' #
)

# from langchain.chains.llm import LLMChain
# chain = LLMChain(llm = llm, prompt = prompt)
#LLMChain 방법 보다는 향후 LCEL 방식 추천
chain = (
    prompt
    | chat_llm
    | StrOutputParser()
)

# .txt 파일의 리뷰 데이터 읽어오기
with open("llm/review.txt", 'r', encoding='utf-8') as f:
    textdata = f.readlines()

reponse = chain.invoke({'review':PROMPT})
print(reponse)

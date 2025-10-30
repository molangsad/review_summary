import os

from dotenv import load_dotenv
load_dotenv()
os.environ['OPENAI_API_KEY'] = os.getenv('OPENAI_API_KEY')

from langchain_openai import ChatOpenAI # 챗 모델
#from langchain_openai import OpenAI  # 완성형 모델
from langchain_core.prompts import PromptTemplate


template_exam = """
{review} 당신은 리뷰 요약 전문가입니다. 
아래에 제공된 식당 리뷰 데이터를 분석하여, 
5줄로 요약해 주세요. 
리뷰 원문에 없는 정보는 추가하지 마세요.
"""
prompt = PromptTemplate(template = template_exam,
                        input_variables = ['review'])


# 문장완성형 모델인 gpt-3.5-turbo
chat_llm = ChatOpenAI(model_name="gpt-3.5-turbo",
                 temperature=0)

# from langchain_ollama.llms import OllamaLLM
# chat_llm = OllamaLLM(
#     base_url='http://127.0.0.1:11434',
#     #model = 'llama2' # 명령 메시지에 따라 약 2~5분 정도 추론 소요
#     model = 'llama3.1' #
# )

# from langchain.chains.llm import LLMChain
# chain = LLMChain(llm = llm, prompt = prompt)
#LLMChain 방법 보다는 향후 LCEL 방식 추천
chain = (
    prompt
    | chat_llm
)
stringdata = """
음식이 정갈하고 맛있어요!
차돌박이도 맛있네요! 꼭 드셔보세요!!
오늘도! 고기 먹으러 왔습니다. 고기질도 좋고 반찬도 매우 맛있어요!
가족모임으로도 데이트로도 자주 오는 한돈곳간
고기도 맛있고 서비스나 반찬이 진짜 최고에요!!
늘 인기가 많아서 미리 예약하고 옵니다
점심 특선 메뉴도 알차고 맛있어요! 인테리어나 분위기는 더 좋구용 편안하고 쾌적한 식사 였어요^^
음식이맛있고 매장이 깨끗해서 기분좋게 식사했어요
맛있습니다!
항상 애용하는 돼지고기집이에요 깔끔하고 고기도 맛있어요
너무 맛있고 직원분들도 친절하십니다
너무 맛있어요 ㅠㅠ 회식 최애장소
"""

# .txt 파일의 리뷰 데이터 읽어오기
with open("llm/review.txt", 'r', encoding='utf-8') as f:
    textdata = f.readlines()

reponse = chain.invoke({'review':textdata})
print(reponse.content)

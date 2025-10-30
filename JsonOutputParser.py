
# JsonOutputParser는 모델의 출력을 JSON으로 해석해 출력
# JSON 포멧 출력을 요청하지만, 스키마가 어떻게 되어야 하는지
# 구체적인 정보를 제공하지 않았기 때문에 LLM이 임의적으로
# 스키마를 판단해 출력함
from langchain_core.output_parsers import JsonOutputParser

# 내장 JsonOutputParser() 객체 생성
output_parser = JsonOutputParser()

#  JSON object 형태로 출력 지정하는 포맷 획득
format_instructions = output_parser.get_format_instructions()
print(format_instructions) # Return a JSON object.

from langchain_core.prompts import PromptTemplate
# prompt 구성
prompt = PromptTemplate(
    template="Answer the user query.\n{query}\n{format_instructions}",
    input_variables=["query"],
    partial_variables={"format_instructions": format_instructions},
)

#print(prompt)

from dotenv import load_dotenv
import os

load_dotenv()
os.environ['OPENAI_API_KEY']  = os.getenv('OPENAI_API_KEY')

from langchain_openai import ChatOpenAI

model = ChatOpenAI(model_name="gpt-3.5-turbo",
                 temperature=0)  # Modify model_name if you have access to GPT-4

# 랭체인 통합 체인 구성
chain = prompt | model | output_parser

# 모델 실행 및 요청
response = chain.invoke({"query": "Let me know how to study math"})
print(response)
# {'study_method': '1. Practice regularly and consistently. 2. Understand the concepts and principles before moving on to more advanced topics. 3. Use resources such as textbooks, online tutorials, and practice problems. 4. Seek help from teachers or tutors when needed. 5. Stay organized and manage your time effectively. 6. Review and revise regularly to reinforce your understanding.'}
print(type(response))
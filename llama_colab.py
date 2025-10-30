import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, TextStreamer

# ⇩ 접근 승인 필요: 허깅페이스에서 access 승인 후 로그인(huggingface-cli login)
MODEL_ID = "meta-llama/Llama-3.1-8B-Instruct"

# 디바이스 선택: CUDA(엔비디아) → MPS(맥) → CPU
device = (
    "cuda" if torch.cuda.is_available()
    else "mps" if torch.backends.mps.is_available()
    else "cpu"
)

# dtype 설정
# - CUDA: bfloat16 권장(성능/안정성 밸런스)
# - MPS: float16(메모리 절약) 또는 float32(안정성). 아래는 float16 예시
# - CPU: float32
if device == "cuda":
    dtype = torch.bfloat16
elif device == "mps":
    dtype = torch.float16
else:
    dtype = torch.float32

print(f"Using device: {device}, dtype: {dtype}")

# 토크나이저 & 모델 로드 (처음 한 번은 자동 다운로드)
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, use_fast=True)

# device_map="auto"는 가용 디바이스에 맞게 레이어를 자동 배치합니다.
# (CPU만 있을 땐 전체 CPU, MPS/CUDA면 해당 가속기로)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    torch_dtype=dtype,
    device_map="auto" if device != "cpu" else None,
)

# ---- 입력 구성 (Llama 3.1 권장 채팅 템플릿 사용) ----
reviews = '''
회사 동료들이랑 회식으로 갔는데, 보쌈 중자에 막걸리 곁들이니 진짜 제대로였어요🍶 고기 부드럽고 김치가 과일 단맛 덕에...
보쌈이 연하고 부드러운데 또 쫄깃하기도 하고 아주 입맛을 돋구는 식감이네요!! 잡내도 없어서 아주 만족...
'''

messages = [
    {"role": "system", "content": "너는 한국어 요약 어시스턴트야. 입력 리뷰 묶음을 중복 없이 핵심만 골라 정확히 5문장으로 요약해."},
    {"role": "user", "content": f"{reviews}\n\n이것은 한돈곳간 분당정자점의 리뷰 데이터야. 이 리뷰 데이터를 분석해서 5문장으로 알려줘."},
]

prompt = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=True,  # assistant 턴 생성 유도
)

inputs = tokenizer(prompt, return_tensors="pt")
if device == "cuda":
    inputs = {k: v.to("cuda") for k, v in inputs.items()}
elif device == "mps":
    inputs = {k: v.to("mps") for k, v in inputs.items()}

# (선택) 스트리머로 토큰 생성 과정을 실시간 출력
streamer = TextStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)

# 생성
gen_ids = model.generate(
    **inputs,
    max_new_tokens=512,
    do_sample=True,
    temperature=0.2,
    top_p=0.9,
    repetition_penalty=1.05,
    eos_token_id=tokenizer.eos_token_id,
    streamer=streamer,   # 실시간 스트리밍 출력 (원치 않으면 제거)
)

# 최종 텍스트 (streamer를 썼다면 이미 콘솔에 출력됨)
output_text = tokenizer.decode(gen_ids[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
print("\n---\n", output_text)

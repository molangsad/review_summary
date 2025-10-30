import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

BASE = "Qwen/Qwen3-8B"
ADAPTER_DIR = r"runs/qwen3-8b-lora"

tok = AutoTokenizer.from_pretrained(BASE, use_fast=True, trust_remote_code=True)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token

base_model = AutoModelForCausalLM.from_pretrained(
    BASE,
    torch_dtype=torch.float16,
    device_map={"": 0},
    trust_remote_code=True,
)

model = PeftModel.from_pretrained(base_model, ADAPTER_DIR)
model.eval()

def chat(instruction, user_input=""):
    system = "You are a helpful assistant."
    if user_input:
        user = f"{instruction}\n\n{user_input}"
    else:
        user = instruction

    prompt = (
        f"<|system|>\n{system}\n"
        f"<|user|>\n{user}\n"
        f"<|assistant|>\n"
    )

    inputs = tok(prompt, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=512,
            do_sample=True,
            top_p=0.9,
            temperature=0.7,
            pad_token_id=tok.eos_token_id,
        )
    text = tok.decode(out[0], skip_special_tokens=False)
    # assistant 구간만 깔끔히 추출(간단 파서)
    if "<|assistant|>" in text:
        text = text.split("<|assistant|>")[-1]
    return text.strip()

if __name__ == "__main__":
    print(chat("요약해줘", "라멘은 면과 육수로 구성된 일본 음식이다."))

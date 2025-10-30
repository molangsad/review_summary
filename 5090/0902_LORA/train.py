# train.py
import os
from dataclasses import dataclass, field
from typing import Optional, List

import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
)
from trl import SFTTrainer, DataCollatorForCompletionOnlyLM
from peft import LoraConfig, TaskType

# =========================
# 환경 기본값
# =========================
MODEL_NAME = os.environ.get("MODEL_NAME", "Qwen/Qwen3-8B")
DATA_PATH  = os.environ.get("DATA_PATH",  r"data/train.jsonl")
OUT_DIR    = os.environ.get("OUT_DIR",    r"runs/qwen3-8b-lora")
MAX_SEQ    = int(os.environ.get("MAX_SEQ_LEN", "2048"))

# RTX 5090 단일 GPU 가정
BATCH_SIZE_PER_DEVICE = int(os.environ.get("BATCH_SIZE", "1"))  # VRAM 여유 시 2로
GRAD_ACCUM_STEPS      = int(os.environ.get("ACC_STEPS", "16"))  # 유효 배치 = 1*16=16
EPOCHS                = float(os.environ.get("EPOCHS", "2"))
LR                    = float(os.environ.get("LR", "2e-4"))
WARMUP_RATIO          = float(os.environ.get("WARMUP_RATIO", "0.03"))

# LoRA 설정(보편적 안정 구성)
lora_config = LoraConfig(
    task_type=TaskType.CAUSAL_LM,
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    bias="none",
    target_modules=[
        "q_proj", "k_proj", "v_proj", "o_proj",
        "up_proj", "down_proj", "gate_proj"
    ],
)

# =========================
# 데이터 포맷터
# =========================
# Qwen3 포맷: 간단한 지시-입력-출력 프롬프트 템플릿
SYSTEM_PROMPT = "You are a helpful assistant."

def build_prompt(example):
    inst = example.get("instruction", "").strip()
    inp  = example.get("input", "").strip()
    out  = example.get("output", "").strip()

    if inp:
        user = f"{inst}\n\n{inp}"
    else:
        user = inst

    # 간단 템플릿 (ChatML 유사)
    # <|system|> ... <|user|> ... <|assistant|> ...
    return (
        f"<|system|>\n{SYSTEM_PROMPT}\n"
        f"<|user|>\n{user}\n"
        f"<|assistant|>\n{out}"
    )

# 라벨링을 위해 assistant 구간만 학습하도록 토큰 마스킹
# assistant 프롬프트 토큰 접두사
ASSISTANT_BEGIN = "<|assistant|>\n"

def formatting_func(example):
    text = build_prompt(example)
    return text

# =========================
# 메인
# =========================
def main():
    assert torch.cuda.is_available(), "CUDA GPU가 필요합니다."
    device = torch.device("cuda")

    # Tokenizer
    tok = AutoTokenizer.from_pretrained(
        MODEL_NAME,
        use_fast=True,
        trust_remote_code=True,
    )
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    # Model
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        torch_dtype=torch.float16,
        device_map={"": 0},           # 단일 GPU
        trust_remote_code=True,
        low_cpu_mem_usage=True,
    )

    # 메모리 절약
    model.gradient_checkpointing_enable()
    model.config.use_cache = False  # 학습 시 비활성화

    # Dataset
    ds = load_dataset("json", data_files={"train": DATA_PATH})
    # TRL SFTTrainer는 문자열 리스트/컬럼명을 받는다.
    ds = ds.map(lambda e: {"text": formatting_func(e)})

    # 오직 assistant 구간만 라벨링하도록 collator 생성
    collator = DataCollatorForCompletionOnlyLM(
        response_template=ASSISTANT_BEGIN,
        tokenizer=tok,
    )

    # TrainingArguments
    args = TrainingArguments(
        output_dir=OUT_DIR,
        per_device_train_batch_size=BATCH_SIZE_PER_DEVICE,
        gradient_accumulation_steps=GRAD_ACCUM_STEPS,
        num_train_epochs=EPOCHS,
        learning_rate=LR,
        warmup_ratio=WARMUP_RATIO,
        logging_steps=10,
        save_strategy="steps",
        save_steps=500,
        save_total_limit=3,
        bf16=False,                # Windows에선 FP16이 더 호환되는 편
        fp16=True,                 # 혼합정밀
        optim="adamw_torch",
        weight_decay=0.01,
        lr_scheduler_type="cosine",
        max_grad_norm=1.0,
        gradient_checkpointing=True,
        dataloader_num_workers=2,
        report_to=["tensorboard"], # 원하면 "wandb"
        run_name="qwen3-8b-lora",
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tok,
        train_dataset=ds["train"],
        dataset_text_field="text",
        max_seq_length=MAX_SEQ,
        data_collator=collator,
        packing=False,  # 처음엔 False 권장(안전)
        peft_config=lora_config,
        args=args,
    )

    trainer.train()
    trainer.save_model()  # LoRA 어댑터(및 학습 상태) 저장

    print("\n[OK] LoRA 어댑터가 저장되었습니다:", OUT_DIR)

if __name__ == "__main__":
    main()

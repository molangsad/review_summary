import requests
import json
import os
import time
from datetime import datetime


def count_characters(file_path: str) -> int:
    """
    텍스트 파일의 전체 글자 수를 반환합니다.

    :param file_path: 텍스트 파일 경로
    :return: 글자 수
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
            return len(content)
    except Exception as e:
        print(f"파일을 읽는 중 오류 발생: {e}")
        return 0


# 사용 예시
# file_path = "example.txt"  # 실제 파일 경로 입력
# char_count = count_characters(file_path)
# print(f"파일 '{file_path}'의 전체 글자 수: {char_count}")
def log_time(message):
    """타임스탬프 로그 출력"""
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}")


def count_characters(file_path: str) -> int:
    """
    텍스트 파일의 전체 글자 수를 반환합니다.

    :param file_path: 텍스트 파일 경로
    :return: 글자 수
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
            return len(content)
    except Exception as e:
        print(f"파일을 읽는 중 오류 발생: {e}")
        return 0


def call_ollama(model: str, prompt: str) -> str:
    """Ollama API 호출 (스트리밍)"""
    url = "http://localhost:11434/api/generate"
    payload = {"model": model, "prompt": prompt}

    start = time.time()
    log_time(f"▶️ call_ollama 시작 (model={model})")

    response = requests.post(url, json=payload, stream=True)
    output = ""
    for line in response.iter_lines():
        if line:
            data = json.loads(line.decode("utf-8"))
            output += data.get("response", "")

    elapsed = time.time() - start
    log_time(f"✅ call_ollama 완료 (걸린 시간: {elapsed:.2f}초)")
    return output.strip()


def call_ollamaHome(model: str, prompt: str) -> str:
    """Ollama Home API 호출 (스트리밍)"""
    url = "http://localhost:11434/api/generate"
    payload = {"model": model, "prompt": prompt}

    start = time.time()
    log_time(f"▶️ call_ollamaHome 시작 (model={model})")

    response = requests.post(url, json=payload, stream=True)
    output = ""
    for line in response.iter_lines():
        if line:
            data = json.loads(line.decode("utf-8"))
            output += data.get("response", "")

    elapsed = time.time() - start
    log_time(f"✅ call_ollamaHome 완료 (걸린 시간: {elapsed:.2f}초)")
    return output.strip()


def summarize_books(book_files):
    """모든 책을 qwq로 1차 요약"""
    start = time.time()
    log_time("📘 Phase 1: summarize_books 시작")

    summaries = {}
    for file_path in book_files:
        phase_start = time.time()
        book_name = os.path.splitext(os.path.basename(file_path))[0]
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        summary_prompt = (
            f" ''{book_name}'' 라는 책이야. 페이지번호는 무시하고.. "
            f"하단의 반복되는 문구나 실제페이지 번호도 무시해줘. "
            f"OCR스캔으로 추출한 내용이니까 많이 감안해서 봐야해. "
            f"앞뒤로 도서관 정보나 그외 다른 정보들은 생략하고.. "
            f"작가, 무엇보다 [작품의 내용]에 집중해서 english 2000자 정도로 요약해줘:[[[\n\n{text}]]]"
        )
        summaries[book_name] = call_ollama("qwen3:8b", summary_prompt)

        phase_elapsed = time.time() - phase_start
        log_time(f"✅ 1차 요약 완료: {book_name} (걸린 시간: {phase_elapsed:.2f}초)")

    total_elapsed = time.time() - start
    log_time(f"⏱ Phase 1 전체 걸린 시간: {total_elapsed:.2f}초")
    return summaries


def translate_summaries(summaries):
    """qwq 요약 결과를 phi4로 번역"""
    start = time.time()
    log_time("🌐 Phase 2: translate_summaries 시작")

    for book_name, summary in summaries.items():
        phase_start = time.time()
        translate_prompt = f"다음 글을 한국어로 정확하게 번역해줘:\n\n{summary}"
        translated = call_ollamaHome("phi4", translate_prompt)

        output_file = f"요약_{book_name}.txt"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(translated)

        phase_elapsed = time.time() - phase_start
        log_time(f"✅ 최종 번역 완료: {output_file} (걸린 시간: {phase_elapsed:.2f}초)")




if __name__ == "__main__":
    overall_start = time.time()
    log_time("🚀 전체 파이프라인 시작")

    # 사용 예시
    file_path = "결론부터써라.txt"  # 실제 파일 경로 입력
    char_count = count_characters(file_path)
    print(f"파일 '{file_path}'의 전체 글자 수: {char_count}")

    books = [file_path]

    # 1️⃣ Phase 1: 요약
    summaries = summarize_books(books)

    # 2️⃣ Phase 2: 번역
    translate_summaries(summaries)

    overall_elapsed = time.time() - overall_start
    log_time(f"🏁 전체 파이프라인 완료 (총 걸린 시간: {overall_elapsed:.2f}초)")

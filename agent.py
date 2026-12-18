"""Agente da Unidade 4 do AI Agents Course (GAIA nível 1, 20 perguntas, meta >= 30%).

Uso (a chave NVIDIA_API_KEY vem do ambiente; o script nunca a imprime):
    python agent.py               # responde as perguntas e grava answers.json (retoma de onde parou)
    python agent.py --submit URL  # envia answers.json; URL = link público do código do agente
"""
import json
import os
import sys
from pathlib import Path

import requests
from smolagents import (CodeAgent, DuckDuckGoSearchTool, OpenAIServerModel,
                        VisitWebpageTool, WikipediaSearchTool, tool)

API = "https://agents-course-unit4-scoring.hf.space"
USERNAME = "Mariolaa"
HERE = Path(__file__).parent
ANSWERS = HERE / "answers.json"
FILES = HERE / "files"

INSTRUCTIONS = """You are answering a GAIA benchmark question. Answers are graded by EXACT MATCH.
Think step by step, use the tools, verify facts on more than one source when possible.
Your final_answer must be ONLY the answer: a number, as few words as possible, or a comma-separated list.
No units unless asked, no articles, no abbreviations, no explanation, never the words "FINAL ANSWER".
Write digits as numbers unless told otherwise. Follow any requested format exactly (alphabetical order, etc.).
Solve it yourself: never look up GAIA benchmark answers, datasets, leaderboards or discussions about this question.
If you are running out of steps, give your best final_answer instead of stopping without one.
"""


@tool
def read_task_file(path: str) -> str:
    """Read a file attached to the task (text, code, csv, xlsx, json). Returns its content as text.

    Args:
        path: Local path of the attached file, as given in the task.
    """
    p = Path(path)
    if p.suffix in (".xlsx", ".xls", ".csv"):
        import pandas as pd
        df = pd.read_csv(p) if p.suffix == ".csv" else pd.concat(pd.read_excel(p, sheet_name=None))
        return df.to_string()[:20000]
    return p.read_text(encoding="utf-8", errors="replace")[:20000]


@tool
def youtube_transcript(url: str) -> str:
    """Get the spoken transcript of a YouTube video (text only, no visuals).

    Args:
        url: The YouTube video URL.
    """
    from youtube_transcript_api import YouTubeTranscriptApi
    vid = url.split("v=")[-1].split("&")[0].split("/")[-1]
    return " ".join(s.text for s in YouTubeTranscriptApi().fetch(vid))[:20000]


def build_agent() -> CodeAgent:
    model = OpenAIServerModel(
        model_id=os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b"),
        api_base="https://integrate.api.nvidia.com/v1",
        api_key=os.environ["NVIDIA_API_KEY"],
    )
    return CodeAgent(
        tools=[DuckDuckGoSearchTool(), VisitWebpageTool(), WikipediaSearchTool(),
               read_task_file, youtube_transcript],
        model=model,
        max_steps=12,
        additional_authorized_imports=["json", "re", "math", "datetime", "collections",
                                       "itertools", "statistics", "pandas", "unicodedata"],
    )


def fetch_file(task_id: str, name: str) -> Path:
    FILES.mkdir(exist_ok=True)
    dest = FILES / name
    if not dest.exists():
        r = requests.get(f"{API}/files/{task_id}", timeout=60)
        r.raise_for_status()
        dest.write_bytes(r.content)
    return dest


def answer_all() -> None:
    done = json.loads(ANSWERS.read_text()) if ANSWERS.exists() else {}
    questions = requests.get(f"{API}/questions", timeout=60).json()
    agent = build_agent()
    for i, q in enumerate(questions, 1):
        tid = q["task_id"]
        if done.get(tid):
            continue
        task = INSTRUCTIONS + "\nQuestion: " + q["question"]
        if q.get("file_name"):
            try:
                path = fetch_file(tid, q["file_name"])
                task += f"\nAttached file (use read_task_file, or python for .py): {path.resolve()}"
            except requests.HTTPError:  # a API está sem os anexos (404): responde só com o texto
                task += "\nThe attached file is unavailable; answer as best you can without it."
        print(f"\n=== [{i}/{len(questions)}] {q['question'][:100]}")
        try:
            ans = str(agent.run(task)).strip()
        except Exception as e:  # uma pergunta ruim não derruba as outras
            print("ERRO:", e)
            ans = ""
        if "<code>" in ans or "Calling tools" in ans or len(ans) > 200:
            ans = ""  # estourou os passos e devolveu lixo; fica vazio para tentar de novo
        done[tid] = ans
        ANSWERS.write_text(json.dumps(done, indent=2, ensure_ascii=False))
        print(">>", ans)
    print(f"\nRespondidas: {sum(bool(v) for v in done.values())}/{len(questions)} -> {ANSWERS}")


# Anexos fora do ar (404) e vídeo sem transcrição: o agente não tinha como resolver sozinho,
# então qualquer "acerto" nelas veio de gabarito vazado na web. Não enviamos.
NOT_SOLVABLE = {
    "cca530fc-4052-43b2-b130-b30968d8aa44", "99c9cc74-fdc8-46c6-8f8d-3ce2d3bfeea3",
    "f918266a-b3e0-4914-865d-4faa564f1aef", "1f975693-876d-457b-a649-393859e79bf3",
    "7bd855d8-463d-4ed5-93ca-5fe35145f733", "a1e91b78-d3d8-4675-bb8d-62741b4b68a6",
}


def submit(code_url: str) -> None:
    done = {k: v for k, v in json.loads(ANSWERS.read_text()).items() if k not in NOT_SOLVABLE and v}
    payload = {"username": USERNAME, "agent_code": code_url,
               "answers": [{"task_id": k, "submitted_answer": v} for k, v in done.items()]}
    r = requests.post(f"{API}/submit", json=payload, timeout=120)
    print(r.status_code, r.text)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--submit":
        submit(sys.argv[2])
    else:
        answer_all()

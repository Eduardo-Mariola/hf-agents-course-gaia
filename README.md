# GAIA agent — Hugging Face AI Agents Course, Unit 4

Final-project agent for the [Hugging Face AI Agents Course](https://huggingface.co/learn/agents-course).
A `smolagents` CodeAgent answers the 20 level-1 GAIA questions served by the course scoring API.

- **Model:** NVIDIA Nemotron 3 Ultra through the OpenAI-compatible NVIDIA API (`NVIDIA_API_KEY` read from the environment).
- **Tools:** web search, webpage reader, Wikipedia, attached-file reader (txt/csv/xlsx/py), YouTube transcript.
- **Answers:** cached in `answers.json` so an interrupted run resumes; malformed answers are discarded and retried.

```bash
pip install -r requirements.txt
python agent.py                 # answer the questions
python agent.py --submit <URL>  # submit to the course leaderboard
```

# Roda o agente da prova final (Unidade 4). A chave sai do seu ambiente de usuario e nao aparece na tela.
$env:NVIDIA_API_KEY = [Environment]::GetEnvironmentVariable("NVIDIA_API_KEY", "User")
$env:PYTHONUTF8 = "1"
Set-Location $PSScriptRoot
& "..\mcp-sentiment\venv\Scripts\python.exe" agent.py

# ADHITHIYA Architecture

ADHITHIYA is a Windows voice assistant:

`microphone -> STT -> AI tool loop -> TTS -> speakers`

## Core

- `main.py`: assistant event loop and tool dispatch
- `core/llm.py`: provider routing and speech
- `core/builtin_brain.py`: local Windows llama.cpp brain
- `actions/`: built-in Windows desktop actions
- `plugins/`: drop-in Windows plugins
- `memory/`: local memory and learning
- `ui.py`: PyQt6 interface
- `dashboard/server.py`: optional phone remote

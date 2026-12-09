# ADHITHIYA

ADHITHIYA is a Windows-first voice desktop assistant.

## Run from source

```bat
run_adhithiya.bat
```

To build the standalone Windows executable:

```bat
build_windows.bat
```

## Configuration

Configuration is stored under `%USERPROFILE%\.adhithiya\config\api_keys.json`.

Supported provider modes are Groq, OpenAI, an OpenAI-compatible gateway, Ollama,
and the built-in Windows offline brain.

## Documentation

- Architecture: [Adhithiya AI-main/ARCHITECTURE.md](Adhithiya%20AI-main/ARCHITECTURE.md)
- Windows build: [Adhithiya AI-main/build_windows.bat](Adhithiya%20AI-main/build_windows.bat)

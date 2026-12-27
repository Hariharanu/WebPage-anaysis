"""Browser-native speech controls for assistant responses."""

from __future__ import annotations

import json

import streamlit.components.v1 as components


def read_aloud_control(text: str) -> None:
    """Render browser text-to-speech controls for one answer."""
    safe_text = json.dumps(text, ensure_ascii=False).replace("</", "<\\/")
    components.html(
        f"""<!doctype html>
<html>
  <body style="font-family: sans-serif; margin: 0;">
    <button id="speak" type="button">🔊 Read aloud</button>
    <button id="stop" type="button">Stop</button>
    <span id="status" aria-live="polite" style="margin-left: 8px;"></span>
    <script>
      const text = {safe_text};
      const status = document.getElementById("status");
      document.getElementById("speak").addEventListener("click", () => {{
        if (!("speechSynthesis" in window)) {{
          status.textContent = "Text-to-speech is not supported by this browser.";
          return;
        }}
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = navigator.language || "en-US";
        utterance.onend = () => {{ status.textContent = "Finished."; }};
        utterance.onerror = () => {{ status.textContent = "Could not play speech."; }};
        status.textContent = "Reading…";
        window.speechSynthesis.speak(utterance);
      }});
      document.getElementById("stop").addEventListener("click", () => {{
        if ("speechSynthesis" in window) window.speechSynthesis.cancel();
        status.textContent = "Stopped.";
      }});
    </script>
  </body>
</html>""",
        height=42,
        scrolling=False,
    )

"""AI Assistant — dedicated DeepSeek chat page."""
from components.chat_panel import render_chat_page
from components.navigation import page_header

page_header(
    "AI Logistics Analyst",
    "Ask about the data or the website · natural-language dashboard control (DeepSeek)",
)
render_chat_page("assistant")

import os
from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight
import streamlit as st

load_dotenv()

MEMORY_BANK_ID = "quantum_project_intel"
MODEL_NAME = "llama-3.3-70b-versatile"

# Safely initialize Groq
try:
    groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
except Exception as e:
    groq_client = None

# Safely initialize Hindsight
try:
    hindsight_client = Hindsight(
        base_url="https://api.hindsight.vectorize.io",
        api_key=os.getenv("HINDSIGHT_API_KEY")
    )
except Exception as e:
    hindsight_client = None
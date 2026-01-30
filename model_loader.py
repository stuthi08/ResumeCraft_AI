from langchain_huggingface import HuggingFaceEndpoint, ChatHuggingFace
import os
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage
load_dotenv()

def load_model(user_streaming: bool = False):
    """
    Loads a model using Hugging Face Inference API.
    Returns a LangChain ChatHuggingFace object.
    """
    # Check for API Token
    if "HUGGINGFACEHUB_API_TOKEN" not in os.environ:
        # User requested to avoid manual input, so we just raise an error or print a message
        raise ValueError("HUGGINGFACEHUB_API_TOKEN not found. Please add it to your .env file.")

   
    
    # Using HuggingFaceH4/zephyr-7b-beta as requested
    repo_id = "mistralai/Mistral-7B-Instruct-v0.2"
    
    llm = HuggingFaceEndpoint(
        repo_id=repo_id,
        task="text-generation",
        max_new_tokens=512,
        do_sample=True,
        temperature=0,
        repetition_penalty=1.03,
        streaming=user_streaming
        # Add multiple stop sequences to ensure it stops after assistant response
       
    )
    chat_model=ChatHuggingFace(llm=llm)
    
    return chat_model

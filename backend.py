import os
import shutil
import tempfile
import sys
import threading
import queue
import time
from typing import Generator
import RouterAgent  # Importing the agent graph

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class ThreadedStdoutBuffer:
    """
    A file-like object that writes to a queue for consumption by another thread.
    """
    def __init__(self, output_queue):
        self.output_queue = output_queue

    def write(self, text):
        # sys.__stdout__.write(f"DEBUG: Buffering: {repr(text)}\n")
        self.output_queue.put(text)

    def flush(self):
        pass

def save_uploaded_file(uploaded_file) -> str:
    """
    Saves the uploaded file to a persistent 'uploads' directory.
    """
    try:
        suffix = os.path.splitext(uploaded_file.name)[1]
        # Use simple name or UUID to prevent collisions if needed, but keeping it simple
        filename = os.path.join(UPLOAD_DIR, uploaded_file.name)
        # If file exists, maybe overwrite or rename. Simplify: overwrite
        with open(filename, "wb") as f:
            f.write(uploaded_file.getvalue())
        return os.path.abspath(filename)
    except Exception as e:
        print(f"Error saving file: {e}")
        return ""

def save_text_as_file(text_content: str, filename: str = "job_description.txt") -> str:
    """
    Saves text content to a persistent file.
    """
    try:
        filepath = os.path.join(UPLOAD_DIR, f"{int(time.time())}_{filename}")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(text_content)
        return os.path.abspath(filepath)
    except Exception as e:
        print(f"Error saving text file: {e}")
        return ""

def process_query_stream(resume_path: str, jd_path: str, query: str, chat_history: list = None) -> Generator[str, None, None]:
    """
    Invokes the RouterAgent in a separate thread and yields its stdout output.
    This allows streaming the agent's print statements to the UI.
    Now supports chat_history for context using prompt injection.
    """
    output_queue = queue.Queue()
    
    # Context Injection
    effective_query = query
    if chat_history and len(chat_history) > 0:
        history_text = "\n".join([f"{msg['role'].title()}: {msg['content']}" for msg in chat_history])
        effective_query = f"""Previous Conversation:
{history_text}

Current Query:
{query}"""

    inputs = {
        "resume_file": resume_path,
        "jd_file": jd_path,
        "user_input": effective_query
    }

    def run_agent():
        # Redirect stdout within this thread
        buffer = ThreadedStdoutBuffer(output_queue)
        old_stdout = sys.stdout
        sys.stdout = buffer
        
        # Debug to real console
        sys.__stdout__.write(f"DEBUG: Starting agent with inputs: {inputs}\n")
        
        try:
            RouterAgent.app.invoke(inputs)
            sys.__stdout__.write("DEBUG: Agent output finished\n")
        except Exception as e:
            sys.__stdout__.write(f"DEBUG: Agent error: {e}\n")
            output_queue.put(f"Error executing agent: {e}")
        finally:
            sys.stdout = old_stdout
            output_queue.put(None) # Sentinel for completion

    # Start agent in separate thread
    thread = threading.Thread(target=run_agent)
    thread.start()

    # Yield output from queue
    while True:
        chunk = output_queue.get()
        if chunk is None:
            break
        yield chunk

# 🚀 ResumeCraft AI

**ResumeCraft AI** is an intelligent, agentic application designed to help job seekers optimize their resumes for specific job descriptions. Built with **Streamlit** and powered by **LangGraph** and **Hugging Face LLMs**, it acts as a personal career coach, offering real-time feedback, rewriting suggestions, and interview preparation.

## ✨ Features

- **📄 Resume & JD Analysis**: Upload your resume (PDF/TXT) and paste a Job Description to get started.
- **🤖 AI-Powered Agents**: Utilizes a routing agent to intelligently handle different types of user queries.
- **🎯 Smart Tools**:
    - **Rate My Resume**: Get a percentage match score with detailed strengths and weaknesses.
    - **Skill Gap Analysis**: Identify missing skills required for the target role.
    - **Resume Rewrite**: Get an ATS-optimized rewritten version of your resume.
    - **Interview Prep**: Generate tailored **HR** and **Technical** interview questions based on your specific profile.
- **💬 Interactive Chat**: Ask follow-up questions and refine your materials in a conversational interface.
- **💾 Session Management**: Save and resume your analysis sessions anytime.
- **🎨 Premium UI**: Features a modern "Deep Space" aesthetic for a focused working environment.

## 🛠️ Tech Stack

- **Frontend**: [Streamlit](https://streamlit.io/)
- **Orchestration**: [LangChain](https://www.langchain.com/) & [LangGraph](https://langchain-ai.github.io/langgraph/)
- **AI Models**: Hugging Face Inference API
- **Database**: SQLite (for session persistence)
- **Language**: Python 3.10+

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- A Hugging Face API Key

### Installation

1.  **Clone the repository**
    ```bash
    git clone https://github.com/stuthi08/ResumeCraft.git
    cd ResumeCraft
    ```

2.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Set up Environment Variables**
    Create a `.env` file in the root directory and add your Hugging Face API key:
    ```env
    HUGGINGFACEHUB_API_TOKEN=your_api_key_here
    ```

4.  **Run the Application**
    ```bash
    streamlit run streamlit_app.py
    ```

## 📂 Project Structure

- `streamlit_app.py`: The main entry point and UI logic.
- `RouterAgent.py`: Contains the LangGraph definition and node logic (the "Brain").
- `backend.py`: Helper functions for file handling and streaming responses.
- `model_loader.py`: Utilities for loading and configuring LLMs.
- `db.py`: Database operations for saving sessions and history.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is open-source and available under the [MIT License](LICENSE).

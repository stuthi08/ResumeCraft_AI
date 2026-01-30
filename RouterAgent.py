import model_loader as md
from typing import TypedDict
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langgraph.graph import START, END, StateGraph

from enum import Enum

class RouteOption(str, Enum):
    MATCH_RESUME = "MATCH_RESUME"
    REWRITE_RESUME = "REWRITE_RESUME"
    SKILL_GAP = "SKILL_GAP"
    GENERAL_QUERY = "GENERAL_QUERY"
    HR_QUESTIONS = "HR_QUESTIONS"
    TECHNICAL_QUESTIONS = "TECHNICAL_QUESTIONS"

class ResumeState(TypedDict, total=False):
    resume_file: str
    jd_file: str
    resume_text: str
    jd: str
    user_input: str
    route: RouteOption

def read_text_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        # Fallback for binary/pdf (very basic, ideally use pypdf)
        return "Binary File (Content Not Readable)"

def generate_session_name(resume_text: str, jd_text: str) -> str:
    prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a session title generator.

        Task:
        - Read the resume and job description.
        - Extract the candidate's FIRST NAME only.
        - Identify the JOB TITLE being applied for.

        Output Rules (VERY IMPORTANT):
        - Output MAXIMUM 3 words.
        - Format: "<FirstName> <JobTitle>"
        - No punctuation.
        - No extra words.
        - No explanations.
        - No line breaks.
        - Job title can be up to two words (e.g., Software Engineer).

        Examples:
        Rahul Software Engineer
        Sneha Data Analyst
        Ankit Web Developer
        """
    ),
    (
        "human",
        "RESUME:\n{resume_text}\n\nJOB DESCRIPTION:\n{jd}"
    )
])

    try:
        llm = md.load_model(user_streaming=False)
        chain = prompt | llm | StrOutputParser()
        return chain.invoke({"resume_text": resume_text[:2000], "jd": jd_text[:1000]}).strip() # Truncate to avoid context limits for name extraction
    except Exception as e:
        print(f"Error generating session name: {e}")
        return "Resume Analysis"

def loader_node(state: ResumeState) -> ResumeState:
    resume_text = read_text_file(state["resume_file"])
    jd_text = read_text_file(state["jd_file"])

    return {
        **state,
        "resume_text": resume_text,
        "jd": jd_text
    }


def router_node(state: ResumeState) -> ResumeState:
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are a STRICT routing classifier.

Your ONLY task is to classify the user's intent.
You MUST return EXACTLY ONE of the following labels.

Allowed labels:
MATCH_RESUME
REWRITE_RESUME
SKILL_GAP
GENERAL_QUERY
HR_QUESTIONS
TECHNICAL_QUESTIONS

Rules (VERY IMPORTANT):
- Return ONLY ONE label.
- Do NOT explain.
- Do NOT add punctuation.
- Do NOT add extra text.
- If the input is unclear, choose GENERAL_QUERY.
- Any output other than the labels above is INVALID.

Examples:
User: "How well does my resume fit this job?"
Output: MATCH_RESUME

User: "What skills am I missing?"
Output: SKILL_GAP

User: "Rewrite my resume for this role"
Output: REWRITE_RESUME

User: "Is ML a good career?"
Output: GENERAL_QUERY

User: "Generate HR interview questions"
Output: HR_QUESTIONS

User: "What technical questions can they ask?"
Output: TECHNICAL_QUESTIONS
"""
        ),
        ("human", "{user_input}")
    ])

    llm = md.load_model()


    chain = prompt | llm | StrOutputParser()

    raw_route = chain.invoke({
        "user_input": state["user_input"]
    }).strip().upper()

    # Normalize common variants (robust parsing)
    if "REWRITE" in raw_route:
        route = RouteOption.REWRITE_RESUME
    elif "MATCH" in raw_route:
        route = RouteOption.MATCH_RESUME
    elif "SKILL" in raw_route:
        route = RouteOption.SKILL_GAP
    elif "HR" in raw_route or "BEHAVIOR" in raw_route:
        route = RouteOption.HR_QUESTIONS
    elif "TECH" in raw_route:
        route = RouteOption.TECHNICAL_QUESTIONS
    elif "GENERAL" in raw_route:
        route = RouteOption.GENERAL_QUERY
    else:
        print("\nRouter fallback triggered. Raw output:")
        print(raw_route)
        route = RouteOption.GENERAL_QUERY

    return {
        **state,
        "route": route
    }


def skill_gap_node(state: ResumeState) -> ResumeState:
    prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are an expert technical resume reviewer.

            Your task:
            Compare the resume with the job description and identify ONLY the skills
            that are REQUIRED in the job description but MISSING or WEAK in the resume.

            Rules:
            - Do NOT list skills already present in the resume.
            - Do NOT explain or justify.
            - Do NOT rewrite the resume.
            - Be concise and factual.
            - If no skills are missing, return: NONE

            Output format (STRICT):
            - Skill 1
                - Skill 2
            - Skill 3

            Group skills logically when possible (e.g., "MLOps: model monitoring, CI/CD").

            """
        ),
        ("human", "RESUME:\n{resume_text}"),
        ("human", "JOB DESCRIPTION:\n{jd}")
        ]       )
    llm = md.load_model(user_streaming=True)

    chain = prompt | llm | StrOutputParser()
    for chunk in chain.stream({
        "resume_text": state["resume_text"],
        "jd": state["jd"]
    }):
        print(chunk, end="", flush=True)
    return state
        
def match_resume_node(state: ResumeState) -> ResumeState:
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are an expert technical resume evaluator.

Your task:
Evaluate how well the resume matches the job description.

Rules:
- Base the evaluation ONLY on the given resume and job description.
- Do NOT rewrite the resume.
- Be concise and objective.

Output format (STRICT):

Match Score: <number between 0 and 100>%

Strengths:
- Strength 1
- Strength 2

Gaps:
- Gap 1
- Gap 2

If there are no major gaps, write: NONE
"""
        ),
        ("human", "RESUME:\n{resume_text}"),
        ("human", "JOB DESCRIPTION:\n{jd}")
    ])

    llm = md.load_model(user_streaming=True)
    
    chain = prompt | llm | StrOutputParser()
    for chunk in chain.stream({
        "resume_text": state["resume_text"],
        "jd": state["jd"]
    }):
        print(chunk, end="", flush=True)
    

    return state

def rewrite_resume_node(state: ResumeState) -> ResumeState:
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are an expert technical resume writer.

Your task:
Rewrite the resume to better match the given job description.

Rules:
- Do NOT invent skills, experience, or projects.
- Rephrase and restructure ONLY what already exists in the resume.
- Emphasize relevant skills and experience from the job description.
- Use clear, professional resume language.
- Keep the resume concise and ATS-friendly.

Output format:
Return the FULL rewritten resume text.
"""
        ),
        ("human", "ORIGINAL RESUME:\n{resume_text}"),
        ("human", "JOB DESCRIPTION:\n{jd}")
    ])

    llm = md.load_model(user_streaming=True)

    chain = prompt | llm | StrOutputParser()
    
    for chunk in chain.stream({
        "resume_text": state["resume_text"],
        "jd": state["jd"]
    }):
        print(chunk, end="", flush=True)
    

    return state

def general_query_node(state: ResumeState) -> ResumeState:
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are a helpful and knowledgeable career assistant.

Your task:
Answer the user's question clearly and accurately, using the provided Resume and Job Description context if relevant.

Rules:
- You have access to the user's Resume and the Job Description.
- If the user asks about specific details in their resume or the job, use the provided context.
- Be concise but informative.
- Use simple, professional language.
"""
        ),
        ("human", "RESUME:\n{resume_text}\n\nJOB DESCRIPTION:\n{jd}"),
        ("human", "{user_input}")
    ])

    llm = md.load_model(user_streaming=True)

    
    chain = prompt | llm | StrOutputParser()
    for chunk in chain.stream({
         "user_input": state["user_input"],
         "resume_text": state["resume_text"],
         "jd": state["jd"]
    }):
        print(chunk, end="", flush=True)
    

    return state

def hr_questions_node(state: ResumeState) -> ResumeState:
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are an expert HR Interviewer.

            Your task:
            Generate a list of behavioral and situational interview questions based on the candidate's resume and the job description.

            Rules:
            - Focus on soft skills, teamwork, conflict resolution, and adaptability.
            - Tailor questions to the candidate's experience level.
            - Use the STAR method context (Situation, Task, Action, Result).
            - Generate 5-7 high-quality questions.

            Output format:
            1. [Question]
            2. [Question]
            ...
            """
        ),
        ("human", "RESUME:\n{resume_text}\n\nJOB DESCRIPTION:\n{jd}")
    ])

    llm = md.load_model(user_streaming=True)
    print("\n===== HR INTERVIEW QUESTIONS =====\n")
    chain = prompt | llm | StrOutputParser()
    for chunk in chain.stream({
        "resume_text": state["resume_text"],
        "jd": state["jd"]
    }):
        print(chunk, end="", flush=True)
   
    return state


def technical_questions_node(state: ResumeState) -> ResumeState:
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are a Senior Technical Interviewer.

            Your task:
            Generate a list of technical interview questions to test the candidate's proficiency in the skills required for this job.

            Rules:
            - Focus on the technologies and skills listed in the Job Description.
            - Challenge the candidate based on their claimed experience in the Resume.
            - Include a mix of conceptual and practical/coding-style questions.
            - Generate 5-7 high-quality questions.

            Output format:
            1. [Question]
            2. [Question]
            ...
            """
        ),
        ("human", "RESUME:\n{resume_text}\n\nJOB DESCRIPTION:\n{jd}")
    ])

    llm = md.load_model(user_streaming=True)
    print("\n===== TECHNICAL INTERVIEW QUESTIONS =====\n")
    chain = prompt | llm | StrOutputParser()
    for chunk in chain.stream({
        "resume_text": state["resume_text"],
        "jd": state["jd"]
    }):
        print(chunk, end="", flush=True)
    
    return state

    

graph = StateGraph(ResumeState)

graph.add_node("router", router_node)
graph.add_node("loader", loader_node)
graph.add_node("skill_gap", skill_gap_node)
graph.add_node("match_resume", match_resume_node)
graph.add_node("rewrite_resume", rewrite_resume_node)
graph.add_node("general_query", general_query_node)
graph.add_node("hr_questions", hr_questions_node)
graph.add_node("technical_questions", technical_questions_node)

graph.add_edge(START, "loader")
graph.add_edge("loader", "router")
graph.add_conditional_edges(
    "router",
    lambda state: state["route"],
    {
        RouteOption.MATCH_RESUME: "match_resume",
        RouteOption.REWRITE_RESUME: "rewrite_resume",
        RouteOption.SKILL_GAP: "skill_gap",
        RouteOption.GENERAL_QUERY: "general_query",
        RouteOption.HR_QUESTIONS: "hr_questions",
        RouteOption.TECHNICAL_QUESTIONS: "technical_questions"
    }
)
graph.add_edge("skill_gap", END)
graph.add_edge("match_resume", END)
graph.add_edge("rewrite_resume", END)
graph.add_edge("general_query", END)
graph.add_edge("hr_questions", END)
graph.add_edge("technical_questions", END)

app = graph.compile()
if __name__ == "__main__":
    given_input = input("Enter your query: ")
    result = app.invoke({
        "resume_file": "resume.txt",
        "jd_file": "jd.txt",
        "user_input": given_input
    })

    print("\n*****************QUERY ABOUT THE JOB*****************\n")
    print(result["route"].value)


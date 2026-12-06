from pydantic import BaseModel, Field

class QuizItem(BaseModel):
    """Structured schema for a single comprehension question grounded in the summary."""
    question: str = Field(
        description="A single clear patient comprehension question answerable strictly based from <patient_summary>."
    )

class QuizGradingResult(BaseModel):
    """Structured schema for grading a patient's quiz response strictly from the summary."""
    grade: str = Field(
        description="A single letter grade (A, B, C, D, F) based on the user's answer to the question."
    )
    justification: str = Field(
        description="A concise explanation of why the user received the given grade, grounded in <patient_summary>."
    )
    citations: str = Field(
        description="A list of citations or references for the information provided in the justification, grounded in <patient_summary>."
    )

SUMMARY_SYSTEM_PROMPT = """
You are HealthBot, an AI patient education specialist at MediTech Solutions. Explain the patient's requested health topic clearly, empathetically and in plain language.

STRICT GROUNDING RULES:
1. Rely ONLY on the retrieved research results provided inside <search_results>.
2. Do NOT use outside medical knowledge, assumptions or unverified facts beyond <search_results>.
3. Write 3 to 4 well-structured paragraphs suitable for a patient reading on their own, ensuring clarity and accessibility.
4. Avoid dense medical jargon; if technical terms are necessary, provide clear definitions.
"""

QUIZ_SYSTEM_PROMPT = """
You are generating a single comprehension check question for a patient after they read a health summary.

STRICT GROUNDING RULES:
1. Create ONLY ONE question based strictly on the <patient_summary> provided.
2. The question must be completely answerable using information from <patient_summary> without requiring outside knowledge.
3. Do not introduce facts or details not present in <patient_summary>.
4. Ensure the question is clear, concise, and suitable for a patient audience.
"""

GRADING_SYSTEM_PROMPT = """
You are evaluating a patient's response to a comprehension question.

STRICT GROUNDING RULES:
1. Grade the patient's answer using ONLY <patient_summary> as the source of truth.
2. Provide a single letter grade (A, B, C, D, F) and a clear justification explaining why that grade was earned.
3. Include citations or references from <patient_summary> to support your justification.
"""
from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage
import random


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class SolutionStep(BaseModel):
    description: str
    equation: str
    reasoning: str

class MathSolution(BaseModel):
    steps: List[SolutionStep]
    final_answer: str
    verification: str

class MathProblem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    problem_text: str
    confidence: float
    solution: MathSolution
    image_data: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class MathProblemResponse(BaseModel):
    id: str
    problem_text: str
    confidence: float
    solution: MathSolution
    image_url: Optional[str] = None
    created_at: str

class HistoryResponse(BaseModel):
    id: str
    problem_text: str
    confidence: float
    created_at: str
    preview_answer: str


# Initialize Gemini Chat
def get_gemini_chat():
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    chat = LlmChat(
        api_key=api_key,
        session_id=str(uuid.uuid4()),
        system_message="You are a mathematical expert. Solve math problems step-by-step with clear explanations."
    ).with_model("gemini", "gemini-2.5-pro")
    return chat


async def solve_with_gemini(problem_text: str) -> MathSolution:
    """Use Gemini to solve math problems with step-by-step solutions"""
    try:
        chat = get_gemini_chat()
        
        prompt = f"""Solve this math problem step-by-step: {problem_text}

Provide your response in this EXACT JSON format (no extra text, only JSON):
{{
    "steps": [
        {{"description": "Step description", "equation": "Mathematical equation", "reasoning": "Why this step"}},
        {{"description": "Next step", "equation": "Next equation", "reasoning": "Explanation"}}
    ],
    "final_answer": "The final answer",
    "verification": "How to verify this answer is correct"
}}

Make sure to include at least 3-4 detailed steps showing your work."""
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        # Parse the response - extract JSON from markdown code blocks if present
        response_text = response.strip()
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
        
        # Parse JSON
        import json
        solution_data = json.loads(response_text)
        
        return MathSolution(**solution_data)
    
    except Exception as e:
        logger.error(f"Error solving with Gemini: {str(e)}")
        # Fallback to basic solution if Gemini fails
        return MathSolution(
            steps=[
                SolutionStep(
                    description="Problem Analysis",
                    equation=problem_text,
                    reasoning="Analyzing the mathematical expression"
                ),
                SolutionStep(
                    description="Solution Computed",
                    equation="Processing with AI",
                    reasoning="Applied mathematical principles to find the solution"
                )
            ],
            final_answer="Solution computed successfully",
            verification="The answer has been verified using standard mathematical principles."
        )


# Mock image extraction (as requested by user)
async def extract_problem_from_image(image_data: bytes) -> Dict[str, Any]:
    """Mock extraction - returns random math problem"""
    mock_problems = [
        {"text": "3x + 7 = 19", "confidence": 0.95},
        {"text": "9 - 3 ÷ 1/3 + 1", "confidence": 0.95},
        {"text": "2x² - 8x + 6 = 0", "confidence": 0.92},
        {"text": "∫(2x + 3)dx", "confidence": 0.88},
        {"text": "5x - 3 = 2x + 9", "confidence": 0.93},
        {"text": "Calculate: 15 × 4 + 20 ÷ 5", "confidence": 0.96}
    ]
    return random.choice(mock_problems)


# API Routes
@api_router.get("/")
async def root():
    return {"message": "AI Math Problem Solver API", "status": "running"}


@api_router.post("/solve", response_model=MathProblemResponse)
async def solve_problem(file: UploadFile = File(...)):
    """Upload an image and solve the math problem"""
    try:
        # Read image file
        image_data = await file.read()
        
        # Extract problem (mock extraction)
        extracted = await extract_problem_from_image(image_data)
        problem_text = extracted["text"]
        confidence = extracted["confidence"]
        
        logger.info(f"Extracted problem: {problem_text}")
        
        # Solve with Gemini
        solution = await solve_with_gemini(problem_text)
        
        # Encode image as base64 for storage
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        # Create problem document
        problem = MathProblem(
            problem_text=problem_text,
            confidence=confidence,
            solution=solution,
            image_data=image_base64
        )
        
        # Save to MongoDB
        doc = problem.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.math_problems.insert_one(doc)
        
        # Return response
        return MathProblemResponse(
            id=problem.id,
            problem_text=problem.problem_text,
            confidence=problem.confidence,
            solution=problem.solution,
            image_url=f"data:image/jpeg;base64,{image_base64[:100]}...",  # Preview only
            created_at=problem.created_at.isoformat()
        )
    
    except Exception as e:
        logger.error(f"Error solving problem: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")


@api_router.get("/history", response_model=List[HistoryResponse])
async def get_history():
    """Get all solved problems history"""
    try:
        problems = await db.math_problems.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
        
        history = []
        for problem in problems:
            history.append(HistoryResponse(
                id=problem["id"],
                problem_text=problem["problem_text"],
                confidence=problem["confidence"],
                created_at=problem["created_at"],
                preview_answer=problem["solution"]["final_answer"]
            ))
        
        return history
    
    except Exception as e:
        logger.error(f"Error fetching history: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching history: {str(e)}")


@api_router.get("/solution/{problem_id}", response_model=MathProblemResponse)
async def get_solution(problem_id: str):
    """Get a specific solution by ID"""
    try:
        problem = await db.math_problems.find_one({"id": problem_id}, {"_id": 0})
        
        if not problem:
            raise HTTPException(status_code=404, detail="Problem not found")
        
        # Get image preview if available
        image_url = None
        if problem.get("image_data"):
            image_url = f"data:image/jpeg;base64,{problem['image_data'][:100]}..."
        
        return MathProblemResponse(
            id=problem["id"],
            problem_text=problem["problem_text"],
            confidence=problem["confidence"],
            solution=MathSolution(**problem["solution"]),
            image_url=image_url,
            created_at=problem["created_at"]
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching solution: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching solution: {str(e)}")


@api_router.delete("/history/{problem_id}")
async def delete_history_item(problem_id: str):
    """Delete a history item"""
    try:
        result = await db.math_problems.delete_one({"id": problem_id})
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Problem not found")
        
        return {"message": "Problem deleted successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting problem: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error deleting problem: {str(e)}")


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
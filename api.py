"""FastAPI REST Server for OpenEnv Cybercrime Investigation Environment"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from typing import Dict, Any, Optional
import os
import json
import logging
from datetime import datetime
from uuid import uuid4

from env import CyberCrimeInvestigatorEnv
from models import Action, Observation, Reward
from tasks import easy_task, medium_task, hard_task

# ============================================================================
# Configuration
# ============================================================================

app = FastAPI(
    title="Cybercrime Investigation Environment API",
    description="OpenEnv specification-compliant REST API",
    version="1.0.0"
)

# Configure logging with structured format
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Middleware to log all requests
@app.middleware("http")
async def log_requests(request, call_next):
    """Log all incoming requests"""
    logger.info(f"→ {request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"← {response.status_code} {request.method} {request.url.path}")
    return response

# Exception handlers
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions with logging"""
    logger.error(f"HTTP Error {exc.status_code}: {exc.detail} on {request.method} {request.url.path}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": str(exc.detail)},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    """Handle validation errors with helpful messages"""
    logger.error(f"Validation Error on {request.method} {request.url.path}: {exc}")
    return JSONResponse(
        status_code=422,
        content={"detail": str(exc)},
    )

# Environment setup
API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
HF_TOKEN = os.getenv("HF_TOKEN", "")

# Task registry
TASKS = {
    "easy": easy_task.task,
    "medium": medium_task.task,
    "hard": hard_task.task,
}

# Global environment instance (per-session)
env_instance = None
session_id = str(uuid4())

# ============================================================================
# Helper Functions
# ============================================================================

def serialize_to_dict(obj: Any) -> Dict[str, Any]:
    """Convert Pydantic models and other objects to JSON-serializable dicts."""
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    elif hasattr(obj, "__dict__"):
        return obj.__dict__
    elif isinstance(obj, dict):
        return obj
    else:
        return {"_type": str(type(obj)), "_value": str(obj)}

# ============================================================================
# Request/Response Models
# ============================================================================

class ResetRequest(BaseModel):
    """Reset request payload"""
    task: Optional[Dict[str, Any]] = None
    randomize: bool = True

class ResetResponse(BaseModel):
    """Reset response payload"""
    observation: Dict[str, Any]
    info: Dict[str, Any]

class StepRequest(BaseModel):
    """Step request payload"""
    action: Dict[str, Any]

class StepResponse(BaseModel):
    """Step response payload"""
    observation: Dict[str, Any]
    reward: Dict[str, Any]
    terminated: bool
    truncated: bool
    info: Dict[str, Any]

class StateRequest(BaseModel):
    """State request payload"""
    pass

class StateResponse(BaseModel):
    """State response payload"""
    observation: Dict[str, Any]
    info: Dict[str, Any]

# ============================================================================
# Health & Info Endpoints
# ============================================================================

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "cybercrime-openenv",
        "version": "1.0.0",
        "session_id": session_id,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }

@app.get("/info")
async def info():
    """API info endpoint"""
    return {
        "name": "cybercrime-openenv",
        "version": "1.0.0",
        "description": "OpenEnv cybercrime investigation environment",
        "api_version": "1.0",
        "tasks": list(TASKS.keys()),
        "model": MODEL_NAME,
        "api_base_url": API_BASE_URL,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }

# ============================================================================
# Environment Endpoints
# ============================================================================

@app.post("/reset", response_model=ResetResponse)
async def reset_post(request: Optional[ResetRequest] = None):
    """
    Reset the environment via POST
    
    Args:
        request: POST request body with task dict and randomize flag (optional)
    
    Returns:
        observation: Initial observation
        info: Additional info dict
    """
    if request is None:
        request = ResetRequest()
    
    # Use provided task or default to easy_task
    # Validate that task dict has required fields
    task_dict = request.task
    if not task_dict or not isinstance(task_dict, dict) or "initial_observation" not in task_dict:
        # Use default easy task
        task_dict = TASKS.get("easy", {})
    
    randomize = request.randomize
    
    return await _reset_impl(task_dict, randomize)

@app.get("/reset")
async def reset_get(task: str = "easy", randomize: bool = True):
    """
    Reset the environment via GET
    
    Args:
        task: Task name (easy, medium, hard)
        randomize: Whether to randomize
    
    Returns:
        observation: Initial observation
        info: Additional info dict
    """
    if task not in TASKS:
        raise HTTPException(status_code=400, detail=f"Task '{task}' not found. Available: {list(TASKS.keys())}")
    result = await _reset_impl(TASKS[task], randomize)
    return result.model_dump() if hasattr(result, 'model_dump') else result

async def _reset_impl(task_dict: Dict[str, Any], randomize: bool):
    """Implementation for reset - shared by GET and POST"""
    global env_instance
    
    try:
        # Create new environment if needed
        if env_instance is None:
            env_instance = CyberCrimeInvestigatorEnv()
        
        # Reset with provided task
        observation, info = env_instance.reset(
            task=task_dict,
            randomize=randomize
        )
        
        # Serialize to plain dicts
        obs_dict = serialize_to_dict(observation)
        info_dict = serialize_to_dict(info)
        
        # Log the reset action
        logger.info(
            f"[RESET] task_name={task_dict.get('name', 'unknown')} "
            f"randomize={randomize} "
            f"timestamp={datetime.utcnow().isoformat()}Z"
        )
        
        return ResetResponse(
            observation=obs_dict,
            info=info_dict
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Reset failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Reset failed: {str(e)}")

@app.post("/step", response_model=StepResponse)
async def step(request: StepRequest):
    """
    Step the environment with an action
    
    Args:
        action: Action dict or Action model instance
    
    Returns:
        observation: New observation
        reward: Reward dict with value and reason
        terminated: Whether episode is done
        truncated: Whether episode is truncated
        info: Additional info
    """
    global env_instance
    
    if env_instance is None:
        raise HTTPException(status_code=400, detail="Environment not initialized. Call /reset first.")
    
    try:
        # Convert action dict to Action model if needed
        if isinstance(request.action, dict):
            action = Action(**request.action)
        else:
            action = request.action
        
        # Step the environment
        observation, reward, terminated, truncated, info = env_instance.step(action)
        
        # Serialize to plain dicts
        obs_dict = serialize_to_dict(observation)
        reward_dict = serialize_to_dict(reward)
        info_dict = serialize_to_dict(info)
        
        # Log the step
        logger.info(
            f"[STEP] action_type={request.action.get('action_type', 'unknown')} "
            f"reward={reward_dict.get('value', 0)} "
            f"terminated={terminated} "
            f"timestamp={datetime.utcnow().isoformat()}Z"
        )
        
        return StepResponse(
            observation=obs_dict,
            reward=reward_dict,
            terminated=terminated,
            truncated=truncated,
            info=info_dict
        )
        
    except Exception as e:
        logger.error(f"Step failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Step failed: {str(e)}")

@app.post("/state", response_model=StateResponse)
async def state_post(request: StateRequest):
    """
    Get current environment state via POST
    """
    return await _state_impl()

@app.get("/state")
async def state_get():
    """
    Get current environment state via GET
    """
    result = await _state_impl()
    return result.model_dump() if hasattr(result, 'model_dump') else result

async def _state_impl():
    """Implementation for state - shared by GET and POST"""
    global env_instance
    
    if env_instance is None:
        raise HTTPException(status_code=400, detail="Environment not initialized. Call /reset first.")
    
    try:
        observation, info = env_instance.state()
        
        # Serialize to plain dicts
        obs_dict = serialize_to_dict(observation)
        info_dict = serialize_to_dict(info)
        
        return StateResponse(
            observation=obs_dict,
            info=info_dict
        )
        
    except Exception as e:
        logger.error(f"State failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"State failed: {str(e)}")

# ============================================================================
# Task Endpoints
# ============================================================================

@app.get("/tasks")
async def list_tasks():
    """List available tasks"""
    return {
        "tasks": list(TASKS.keys()),
        "count": len(TASKS),
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }

@app.get("/tasks/{task_name}")
async def get_task(task_name: str):
    """Get specific task details"""
    if task_name not in TASKS:
        raise HTTPException(status_code=404, detail=f"Task '{task_name}' not found")
    
    task = TASKS[task_name]
    return {
        "name": task_name,
        "description": task.get("description", ""),
        "difficulty": task.get("difficulty", "unknown"),
        "has_ground_truth": "ground_truth" in task,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }

# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/")
async def root():
    """Root API endpoint"""
    return {
        "service": "Cybercrime Investigation Environment API",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs",
        "endpoints": {
            "health": "GET /health",
            "info": "GET /info",
            "reset": "POST /reset",
            "step": "POST /step",
            "state": "POST /state",
            "tasks": "GET /tasks",
            "docs": "GET /docs"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }

# ============================================================================
# Startup/Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Startup event handler"""
    logger.info(f"[START] service=cybercrime-openenv session_id={session_id} timestamp={datetime.utcnow().isoformat()}Z")

@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown event handler"""
    logger.info(f"[END] service=cybercrime-openenv session_id={session_id} timestamp={datetime.utcnow().isoformat()}Z")

# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    # Get port from environment or use default
    port = int(os.getenv("PORT", "7860"))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Starting API server on {host}:{port}")
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )

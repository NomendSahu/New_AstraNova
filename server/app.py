"""
Server entry point for OpenEnv deployment
Re-exports the FastAPI application from the api module
"""
from api import app

__all__ = ["app", "main"]


def main():
    """Main entry point for multi-mode deployment."""
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")


if __name__ == "__main__":
    main()

"""
PDF Intelligence System - Main Package
"""
def __init__(self, config=None):
    if config is None:
        from app.config import LLMConfig
        config = LLMConfig()
    self.config = config
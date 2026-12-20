"""Clean-room Scubadive rebuild: computer-use agent with custom model support.

Public surface:
    Config        -- settings (models, engine, platform, limits)
    ModelRegistry -- user model definitions -> ChatModel instances
    Session       -- turns prompts into desktop commands, executes, feeds back
    parse_commands / validate_command -- the documented line-based command language
    Platform      -- desktop control backend (macOS / Linux / WSL / Windows)
"""

from .commands import Command, CommandError, parse_commands, validate_command
from .config import Config, ModelSpec
from .models import ChatMessage, ChatModel, ModelRegistry, ModelResponse
from .platforms import detect_platform, get_platform
from .platforms.base import MemoryPlatform, Platform
from .session import Session, SessionEvent
from .store import TaskStore

__all__ = [
    "ChatMessage",
    "ChatModel",
    "Command",
    "CommandError",
    "Config",
    "MemoryPlatform",
    "ModelRegistry",
    "ModelResponse",
    "ModelSpec",
    "Platform",
    "Session",
    "SessionEvent",
    "TaskStore",
    "detect_platform",
    "get_platform",
    "parse_commands",
    "validate_command",
]
__version__ = "0.2.0"

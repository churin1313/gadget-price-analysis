"""Compare live prices on Indian electronics retailers using TinyFish web agents."""

from .agent import make_client
from .models import Options, Result, Task
from .runner import run_tasks

__version__ = "0.1.0"
__all__ = ["Options", "Result", "Task", "make_client", "run_tasks", "__version__"]

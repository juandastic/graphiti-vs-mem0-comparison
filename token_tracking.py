"""Token tracking utilities for the comparison benchmark."""

from threading import Lock

from config import PROVIDER


class Mem0TokenTracker:
    """Monkey-patches Mem0's LLM to capture token usage from responses."""

    def __init__(self):
        self.input_tokens = 0
        self.output_tokens = 0
        self.call_count = 0
        self._lock = Lock()

    def _patch_gemini_client(self, client):
        """Patch a google-genai client's generate_content method."""
        original = client.models.generate_content
        tracker = self

        def patched(*args, **kwargs):
            response = original(*args, **kwargs)
            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                um = response.usage_metadata
                with tracker._lock:
                    tracker.input_tokens += getattr(um, 'prompt_token_count', 0) or 0
                    tracker.output_tokens += getattr(um, 'candidates_token_count', 0) or 0
                    tracker.call_count += 1
            return response

        client.models.generate_content = patched

    def _patch_openai_client(self, client):
        """Patch an OpenAI client's chat.completions.create method."""
        original = client.chat.completions.create
        tracker = self

        def patched(*args, **kwargs):
            response = original(*args, **kwargs)
            if hasattr(response, 'usage') and response.usage:
                with tracker._lock:
                    tracker.input_tokens += response.usage.prompt_tokens or 0
                    tracker.output_tokens += response.usage.completion_tokens or 0
                    tracker.call_count += 1
            return response

        client.chat.completions.create = patched

    def patch(self, memory):
        """Patch the Mem0 memory instance's LLM to track tokens."""
        llm = memory.llm

        if PROVIDER == "gemini":
            self._patch_gemini_client(llm.client)
            if hasattr(memory, 'graph') and memory.graph and hasattr(memory.graph, 'llm'):
                graph_llm = memory.graph.llm
                if hasattr(graph_llm, 'client'):
                    self._patch_gemini_client(graph_llm.client)
        else:
            self._patch_openai_client(llm.client)
            if hasattr(memory, 'graph') and memory.graph and hasattr(memory.graph, 'llm'):
                graph_llm = memory.graph.llm
                if hasattr(graph_llm, 'client'):
                    self._patch_openai_client(graph_llm.client)

    def get_summary(self) -> dict:
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.input_tokens + self.output_tokens,
            "llm_calls": self.call_count,
        }


def get_graphiti_token_summary(graphiti) -> dict:
    """Extract token usage from Graphiti's built-in tracker."""
    tracker = graphiti.llm_client.token_tracker
    total = tracker.get_total_usage()
    usage = tracker.get_usage()
    return {
        "input_tokens": total.input_tokens,
        "output_tokens": total.output_tokens,
        "total_tokens": total.total_tokens,
        "llm_calls": sum(u.call_count for u in usage.values()),
    }


def print_graphiti_token_detail(graphiti):
    """Print Graphiti's detailed per-prompt token breakdown."""
    graphiti.llm_client.token_tracker.print_summary()

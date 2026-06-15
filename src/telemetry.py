import time
import threading

class TelemetryTracker:
    """Thread-safe telemetry and logging for agent activity."""
    
    def __init__(self):
        self.logs = []
        self.token_usage = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "api_calls": 0
        }
        self.mcp_requests = []
        self.lock = threading.Lock()

    def log(self, message: str, level="INFO"):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{timestamp}] [{level}] {message}"
        with self.lock:
            self.logs.append(entry)
            print(entry)

    def log_token_usage(self, prompt_tokens: int, completion_tokens: int):
        with self.lock:
            self.token_usage["prompt_tokens"] += prompt_tokens
            self.token_usage["completion_tokens"] += completion_tokens
            self.token_usage["total_tokens"] += (prompt_tokens + completion_tokens)
            self.token_usage["api_calls"] += 1
            self.log(
                f"Token Usage: +{prompt_tokens} prompt, +{completion_tokens} completion. Total: {self.token_usage['total_tokens']}",
                "METRIC"
            )

    def log_mcp_request(self, method: str, params: dict, response: dict):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        entry = {
            "timestamp": timestamp,
            "method": method,
            "params": params,
            "response": response
        }
        with self.lock:
            self.mcp_requests.append(entry)
            self.log(f"MCP Tool: {method}", "MCP")

    def get_logs(self) -> str:
        with self.lock:
            return "\n".join(self.logs)

    def get_metrics(self) -> dict:
        with self.lock:
            return dict(self.token_usage)

    def get_mcp_logs(self) -> list:
        with self.lock:
            return list(self.mcp_requests)

    def clear(self):
        with self.lock:
            self.logs.clear()
            self.mcp_requests.clear()
            self.token_usage = {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "api_calls": 0
            }

telemetry = TelemetryTracker()

import pytest
from google.genai import errors, types

from kap_agent.config import Settings
from kap_agent.llm.base import Message, ToolResult, ToolSpec
from kap_agent.llm.gemini import GeminiClient

USER = [Message(role="user", text="hi")]
TOOL = ToolSpec(
    "run_sql", "run sql", {"type": "object", "properties": {"query": {"type": "string"}}}
)


def text_response(text="hello", prompt=10, out=3, thoughts=0):
    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(role="model", parts=[types.Part(text=text)]),
            )
        ],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=prompt, candidates_token_count=out, thoughts_token_count=thoughts
        ),
    )


def call_response(signature=b"sig"):
    part = types.Part(
        function_call=types.FunctionCall(name="run_sql", args={"query": "SELECT 1"}),
        thought_signature=signature,
    )
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=[part]))]
    )


def api_error(code, retry_delay=None):
    body = {"error": {"code": code, "message": "boom", "details": []}}
    if retry_delay:
        body["error"]["details"].append(
            {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": retry_delay}
        )
    cls = errors.ClientError if code < 500 else errors.ServerError
    return cls(code, body)


class FakeModels:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class FakeSDK:
    def __init__(self, outcomes):
        self.models = FakeModels(outcomes)


class CountingLimiter:
    def __init__(self):
        self.count = 0

    def acquire(self):
        self.count += 1


def make_client(tmp_path, outcomes, max_retries=3, **kwargs):
    settings = Settings(
        gemini_api_key="k",
        gemini_max_retries=max_retries,
        llm_cache_dir=tmp_path / "cache",
    )
    sdk = FakeSDK(outcomes)
    sleeps = []
    client = GeminiClient(
        settings,
        client=sdk,
        sleep=sleeps.append,
        jitter=lambda: 0.0,
        **kwargs,
    )
    return client, sdk, sleeps


def test_text_response_and_usage(tmp_path):
    client, _, _ = make_client(tmp_path, [text_response("merhaba", prompt=10, out=3, thoughts=4)])
    resp = client.generate(USER)
    assert resp.text == "merhaba"
    assert resp.tool_calls == ()
    assert (resp.usage.input_tokens, resp.usage.output_tokens) == (10, 7)


def test_tool_call_is_parsed_with_thought_signature(tmp_path):
    client, _, _ = make_client(tmp_path, [call_response(b"sig")])
    call = client.generate(USER, tools=[TOOL]).tool_calls[0]
    assert (call.name, call.args) == ("run_sql", {"query": "SELECT 1"})
    assert call.extra["thought_signature"]  # base64 text, JSON-safe


def test_signature_and_tool_results_are_sent_back(tmp_path):
    client, sdk, _ = make_client(tmp_path, [call_response(b"sig"), text_response("done")])
    first = client.generate(USER, tools=[TOOL])
    history = [
        *USER,
        Message(role="assistant", tool_calls=first.tool_calls),
        Message(role="tool", tool_results=(ToolResult("run_sql", [{"n": 1}]),)),
    ]
    client.generate(history, tools=[TOOL])

    contents = sdk.models.calls[1]["contents"]
    assert [c.role for c in contents] == ["user", "model", "user"]
    assert contents[1].parts[0].thought_signature == b"sig"
    assert contents[2].parts[0].function_response.response == {"result": [{"n": 1}]}


def test_tool_error_is_sent_as_error(tmp_path):
    client, sdk, _ = make_client(tmp_path, [text_response()])
    client.generate([Message(role="tool", tool_results=(ToolResult("t", "bad", is_error=True),))])
    sent = sdk.models.calls[0]["contents"][0].parts[0].function_response.response
    assert sent == {"error": "bad"}


def test_automatic_function_calling_is_disabled(tmp_path):
    client, sdk, _ = make_client(tmp_path, [text_response()])
    client.generate(USER, tools=[TOOL], system="be brief")
    config = sdk.models.calls[0]["config"]
    assert config.automatic_function_calling.disable is True
    assert config.system_instruction == "be brief"
    assert config.tools[0].function_declarations[0].name == "run_sql"


def test_second_identical_call_is_served_from_cache(tmp_path):
    client, sdk, _ = make_client(tmp_path, [text_response("once")])
    assert client.generate(USER).text == "once"
    assert client.generate(USER).text == "once"
    assert len(sdk.models.calls) == 1


def test_retries_429_with_exponential_backoff(tmp_path):
    outcomes = [api_error(429), api_error(429), text_response("ok")]
    client, sdk, sleeps = make_client(tmp_path, outcomes)
    assert client.generate(USER).text == "ok"
    assert sleeps == [1.0, 2.0]
    assert len(sdk.models.calls) == 3


def test_server_retry_hint_is_respected(tmp_path):
    client, _, sleeps = make_client(tmp_path, [api_error(429, "23s"), text_response()])
    client.generate(USER)
    assert sleeps == [23.0]


def test_long_retry_hint_means_daily_quota_and_gives_up(tmp_path):
    client, sdk, sleeps = make_client(tmp_path, [api_error(429, "3600s")])
    with pytest.raises(errors.ClientError):
        client.generate(USER)
    assert sleeps == [] and len(sdk.models.calls) == 1


def test_non_retryable_error_raises_immediately(tmp_path):
    client, sdk, sleeps = make_client(tmp_path, [api_error(400)])
    with pytest.raises(errors.ClientError):
        client.generate(USER)
    assert sleeps == [] and len(sdk.models.calls) == 1


def test_gives_up_after_max_retries(tmp_path):
    client, sdk, _ = make_client(tmp_path, [api_error(503)] * 3, max_retries=2)
    with pytest.raises(errors.ServerError):
        client.generate(USER)
    assert len(sdk.models.calls) == 3  # first try + 2 retries


def test_errors_are_not_cached(tmp_path):
    client, sdk, _ = make_client(tmp_path, [api_error(400), text_response("fine")])
    with pytest.raises(errors.ClientError):
        client.generate(USER)
    assert client.generate(USER).text == "fine"


def test_every_attempt_goes_through_the_rate_limiter(tmp_path):
    limiter = CountingLimiter()
    client, _, _ = make_client(tmp_path, [api_error(429), text_response()], limiter=limiter)
    client.generate(USER)
    assert limiter.count == 2


def test_real_requests_are_counted_but_cache_hits_are_not(tmp_path):
    client, _, _ = make_client(tmp_path, [text_response()])
    client.generate(USER)
    client.generate(USER)
    assert client._tracker.today_totals()["requests"] == 1


def test_missing_api_key_fails_only_when_calling(tmp_path):
    client = GeminiClient(Settings(llm_cache_dir=tmp_path / "c"))  # construction is fine
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        client.generate(USER)


def test_images_are_sent_as_png_parts(tmp_path):
    import base64

    raw = b"\x89PNG fake bytes"
    client, sdk, _ = make_client(tmp_path, [text_response()])
    client.generate(
        [Message(role="user", text="read this", images=(base64.b64encode(raw).decode(),))]
    )

    parts = sdk.models.calls[0]["contents"][0].parts
    assert parts[0].text == "read this"
    assert parts[1].inline_data.data == raw
    assert parts[1].inline_data.mime_type == "image/png"

"""Provider-neutral AI gateway for ASTRA's text-generation stages."""
import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

PROVIDERS = {
    "Gemini": {
        "env": "GEMINI_API_KEY",
        "default_model": "gemini-3.5-flash-lite",
        "models": ["gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-2.5-pro"],
        "kind": "gemini",
        "key_url": "https://aistudio.google.com/app/apikey",
    },
    "OpenAI / ChatGPT": {
        "env": "OPENAI_API_KEY",
        "default_model": "gpt-4.1-mini",
        "models": ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini", "gpt-4o"],
        "kind": "openai",
        "key_url": "https://platform.openai.com/api-keys",
    },
    "Claude (Anthropic)": {
        "env": "ANTHROPIC_API_KEY",
        "default_model": "claude-3-5-haiku-latest",
        "models": ["claude-3-5-haiku-latest", "claude-3-7-sonnet-latest", "claude-sonnet-4-20250514"],
        "kind": "anthropic",
        "key_url": "https://console.anthropic.com/settings/keys",
    },
    "DeepSeek": {
        "env": "DEEPSEEK_API_KEY",
        "default_model": "deepseek-chat",
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "kind": "openai",
        "base_url": "https://api.deepseek.com/v1/chat/completions",
        "key_url": "https://platform.deepseek.com/api_keys",
    },
    "Groq": {
        "env": "GROQ_API_KEY",
        "default_model": "llama-3.3-70b-versatile",
        "models": ["llama-3.3-70b-versatile", "qwen-qwq-32b", "deepseek-r1-distill-llama-70b"],
        "kind": "openai",
        "base_url": "https://api.groq.com/openai/v1/chat/completions",
        "key_url": "https://console.groq.com/keys",
    },
    "OpenRouter": {
        "env": "OPENROUTER_API_KEY",
        "default_model": "openai/gpt-4o-mini",
        "models": ["openai/gpt-4o-mini", "anthropic/claude-3.5-haiku", "google/gemini-2.5-flash", "deepseek/deepseek-chat"],
        "kind": "openai",
        "base_url": "https://openrouter.ai/api/v1/chat/completions",
        "key_url": "https://openrouter.ai/keys",
    },
    "Mistral": {
        "env": "MISTRAL_API_KEY",
        "default_model": "mistral-small-latest",
        "models": ["mistral-small-latest", "mistral-medium-latest", "mistral-large-latest"],
        "kind": "openai",
        "base_url": "https://api.mistral.ai/v1/chat/completions",
        "key_url": "https://console.mistral.ai/api-keys/",
    },
}

def generate(api_key, prompt, temperature=0.45, max_tokens=1800, provider="Gemini", model=None):
    """Call one selected provider using its official API; never silently switch vendors."""
    if provider not in PROVIDERS:
        raise ValueError("Unsupported AI provider: " + str(provider))
    config = PROVIDERS[provider]
    if not api_key:
        raise ValueError(f"{provider} API key missing. Add the key in ASTRA's AI connection settings.")
    model = model or os.getenv("ASTRA_AI_MODEL") or config["default_model"]
    if config["kind"] == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        response = requests.post(url, headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json={"contents":[{"role":"user","parts":[{"text":prompt}]}],
                  "generationConfig":{"temperature":temperature,"maxOutputTokens":max_tokens}}, timeout=90)
        payload = _response_json(response, provider)
        candidates = payload.get("candidates") or []
        parts = (candidates[0].get("content") or {}).get("parts",[]) if candidates else []
        answer = "\n".join(p.get("text","") for p in parts if p.get("text")).strip()
        if not answer:
            reason = (candidates[0].get("finishReason") if candidates else None) or payload.get("promptFeedback",{}).get("blockReason")
            raise RuntimeError(f"{provider} returned no text. Finish reason: {reason or 'unknown'}.")
        return answer
    if config["kind"] == "anthropic":
        response = requests.post("https://api.anthropic.com/v1/messages",
            headers={"x-api-key":api_key,"anthropic-version":"2023-06-01","content-type":"application/json"},
            json={"model":model,"max_tokens":max_tokens,"temperature":temperature,
                  "messages":[{"role":"user","content":prompt}]}, timeout=90)
        payload = _response_json(response, provider)
        answer = "\n".join(block.get("text","") for block in payload.get("content",[]) if block.get("type")=="text").strip()
        if not answer:
            raise RuntimeError(f"{provider} returned no text.")
        return answer
    url = config.get("base_url", "https://api.openai.com/v1/chat/completions")
    headers = {"Authorization":"Bearer "+api_key,"Content-Type":"application/json"}
    if provider == "OpenRouter":
        headers["HTTP-Referer"] = "https://github.com/lunarphantom0007-prog/astra-creator"
        headers["X-Title"] = "ASTRA Creator Studio"
    response = requests.post(url, headers=headers, json={
        "model":model,"messages":[{"role":"user","content":prompt}],
        "temperature":temperature,"max_tokens":max_tokens
    }, timeout=90)
    payload = _response_json(response, provider)
    choices = payload.get("choices") or []
    answer = str((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
    if not answer:
        raise RuntimeError(f"{provider} returned no text.")
    return answer



def discover_models(provider, api_key):
    """Fetch live model IDs from the provider's official model-list endpoint."""
    if provider not in PROVIDERS:
        raise ValueError("Unsupported AI provider: "+str(provider))
    if not api_key:
        raise ValueError("Add the "+provider+" API key before refreshing models.")
    endpoints={
        "Gemini":("https://generativelanguage.googleapis.com/v1beta/models",{"x-goog-api-key":api_key}),
        "OpenAI / ChatGPT":("https://api.openai.com/v1/models",{"Authorization":"Bearer "+api_key}),
        "Claude (Anthropic)":("https://api.anthropic.com/v1/models",{"x-api-key":api_key,"anthropic-version":"2023-06-01"}),
        "DeepSeek":("https://api.deepseek.com/models",{"Authorization":"Bearer "+api_key}),
        "Groq":("https://api.groq.com/openai/v1/models",{"Authorization":"Bearer "+api_key}),
        "OpenRouter":("https://openrouter.ai/api/v1/models",{"Authorization":"Bearer "+api_key}),
        "Mistral":("https://api.mistral.ai/v1/models",{"Authorization":"Bearer "+api_key}),
    }
    url,headers=endpoints[provider]
    response=requests.get(url,headers=headers,timeout=25)
    payload=_response_json(response,provider)
    entries=payload.get("models") or payload.get("data") or []
    found=[]
    for item in entries:
        if not isinstance(item,dict): continue
        model_id=str(item.get("name") or item.get("id") or "").strip()
        if model_id.startswith("models/"): model_id=model_id.split("/",1)[1]
        if not model_id: continue
        if provider=="Gemini":
            methods=item.get("supportedGenerationMethods") or []
            if methods and "generateContent" not in methods: continue
        if provider=="OpenAI / ChatGPT" and not any(x in model_id.lower() for x in ("gpt","chatgpt","o1","o3","o4")): continue
        found.append(model_id)
    if not found:
        raise RuntimeError(provider+" returned no usable text-generation models.")
    return sorted(set(found),key=lambda x:(x!=PROVIDERS[provider]["default_model"],x.lower()))

def generate_council(team_keys, prompt, temperature=0.45, max_tokens=1800, primary_provider="Gemini", primary_model=None, max_members=3):
    """Ask several independently-keyed providers in parallel; return labelled opinions.
    Provider quotas are respected: failures are reported, never bypassed or retried around limits.
    """
    members=[]
    for provider, key in (team_keys or {}).items():
        if provider in PROVIDERS and key:
            members.append((provider, key, PROVIDERS[provider]["default_model"]))
    if primary_provider in PROVIDERS and team_keys and team_keys.get(primary_provider):
        members=[m for m in members if m[0] != primary_provider]
        members.insert(0,(primary_provider,team_keys[primary_provider],primary_model or PROVIDERS[primary_provider]["default_model"]))
    members=members[:max(1,min(int(max_members),5))]
    if not members:
        raise ValueError("Connect at least one AI provider to start the AI council.")
    results=[]
    with ThreadPoolExecutor(max_workers=len(members)) as pool:
        futures={pool.submit(generate,key,prompt,temperature,max_tokens,provider,model):provider
                 for provider,key,model in members}
        for future in as_completed(futures):
            provider=futures[future]
            try:
                results.append((provider,future.result()))
            except Exception as exc:
                results.append((provider,"[UNAVAILABLE: "+str(exc)[:240]+"]"))
    successful=[(p,a) for p,a in results if not a.startswith("[UNAVAILABLE:")]
    if not successful:
        reasons="; ".join(f"{p}: {a}" for p,a in results)
        raise RuntimeError("All AI council members failed. "+reasons)
    order={p:i for i,(p,_,_) in enumerate(members)}
    successful.sort(key=lambda item:order.get(item[0],999))
    failed=[(p,a) for p,a in results if a.startswith("[UNAVAILABLE:")]
    report=["INDEPENDENT AI COUNCIL — separate provider responses. Compare them; do not treat agreement as proof."]
    for provider,answer in successful:
        report.append(f"\n--- {provider} ---\n{answer}")
    for provider,reason in failed:
        report.append(f"\n--- {provider} ---\n{reason}")
    return "\n".join(report)

def _response_json(response, provider):
    if response.status_code >= 400:
        try:
            body = response.json()
            error = body.get("error", {})
            message = error.get("message") if isinstance(error, dict) else str(error)
            message = message or body.get("message") or response.text
        except Exception:
            message = response.text
        raise RuntimeError(f"{provider} API ({response.status_code}): {str(message)[:500]}")
    try:
        return response.json()
    except ValueError as exc:
        raise RuntimeError(f"{provider} returned an invalid response.") from exc

# -*- coding: utf-8 -*-
"""
Module gọi LLM đa nhà cung cấp qua REST (không cần SDK) – dùng cho lớp AI tuỳ chọn của
công cụ Rà soát hợp đồng tư vấn. Phụ thuộc: requests.

Hàm chính:
  PROVIDERS              — cấu hình 4 nhà cung cấp
  call_llm(...)          — gọi 1 lần, trả text
  list_models(...)       — liệt kê model mà key dùng được (thay ô "model mặc định")
  test_connection(...)   — gọi thử ngắn để kiểm tra key+model
  ask_json(...)          — gọi + parse JSON (có bộ vá khi bị cắt cụt)
"""
import json
import re
import requests

DEFAULT_TIMEOUT = 300
MAX_OUTPUT_TOKENS = 32000

PROVIDERS = {
    "anthropic": {"label": "Anthropic (Claude)", "needs_base_url": False,
                  "note": "Khóa Anthropic bắt đầu bằng sk-ant-"},
    "gemini": {"label": "Google (Gemini)", "needs_base_url": False,
               "note": "Khóa miễn phí hay báo hết hạn mức; khi đó chọn mô hình có chữ flash-lite"},
    "openai": {"label": "OpenAI (ChatGPT)", "needs_base_url": False,
               "note": "Khóa OpenAI bắt đầu bằng sk-"},
    "openai_compat": {"label": "Dịch vụ khác (tương thích OpenAI)", "needs_base_url": True,
                      "note": "Ví dụ OpenRouter: https://openrouter.ai/api/v1"},
}

# >>> CHỈNH theo dự án <<<
SYSTEM_PROMPT = ("Bạn là trợ lý phân tích. Trả về DUY NHẤT một JSON hợp lệ theo schema yêu "
                 "cầu, không kèm giải thích, không rào ```.")


# --------------------------------------------------------------------------- #
def _hint(code, provider):
    c = str(code)
    if c in ("401", "403"):
        return ("Khóa truy cập sai, hoặc sai địa chỉ máy chủ (với loại Dịch vụ khác).")
    if c == "429":
        return ("Hết hạn mức. Đổi mô hình nhẹ hơn, chờ hạn mức mới hoặc nâng gói trả phí.")
    if c == "404":
        return "Mô hình đã bị gỡ hoặc sai địa chỉ máy chủ. Bấm lại 'Lấy danh sách mô hình'."
    return ""


def _call_anthropic(model, key, system, user, base_url=None):
    url = (base_url or "https://api.anthropic.com").rstrip("/") + "/v1/messages"
    r = requests.post(url, timeout=DEFAULT_TIMEOUT,
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": model, "max_tokens": 16000, "system": system,
              "messages": [{"role": "user", "content": user}]})
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json().get("content", []))


def _call_gemini(model, key, system, user, base_url=None):
    base = (base_url or "https://generativelanguage.googleapis.com").rstrip("/")
    r = requests.post(f"{base}/v1beta/models/{model}:generateContent",
        timeout=DEFAULT_TIMEOUT, headers={"content-type": "application/json", "x-goog-api-key": key},
        json={"systemInstruction": {"parts": [{"text": system}]},
              "contents": [{"role": "user", "parts": [{"text": user}]}],
              "generationConfig": {"temperature": 0.2, "maxOutputTokens": MAX_OUTPUT_TOKENS}})
    r.raise_for_status()
    data = r.json()
    cands = data.get("candidates", [])
    if not cands:
        fb = (data.get("promptFeedback") or {}).get("blockReason")
        raise RuntimeError("Gemini không trả nội dung" + (f" (chặn: {fb})" if fb else ""))
    parts = cands[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts)
    if not text:
        raise RuntimeError(f"Gemini rỗng (finishReason={cands[0].get('finishReason')}); "
                           "thử mô hình khác trong danh sách.")
    return text


def _call_openai(model, key, system, user, base_url=None):
    base = (base_url or "https://api.openai.com/v1").rstrip("/")
    r = requests.post(base + "/chat/completions", timeout=DEFAULT_TIMEOUT,
        headers={"Authorization": f"Bearer {key}", "content-type": "application/json",
                 "HTTP-Referer": "https://texo.vn", "X-Title": "TEXO Ra soat hop dong"},
        json={"model": model,
              "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
    r.raise_for_status()
    data = r.json()
    if "choices" not in data:
        raise RuntimeError(f"Phản hồi không hợp lệ: {str(data)[:200]}")
    return data["choices"][0]["message"]["content"]


def call_llm(provider, model, key, system, user, base_url=None):
    if provider == "anthropic":
        return _call_anthropic(model, key, system, user, base_url)
    if provider == "gemini":
        return _call_gemini(model, key, system, user, base_url)
    if provider == "openai":
        return _call_openai(model, key, system, user, base_url)
    if provider == "openai_compat":
        if not (base_url or "").strip():
            raise ValueError("Loại Dịch vụ khác bắt buộc điền địa chỉ máy chủ "
                             "(ví dụ https://openrouter.ai/api/v1).")
        return _call_openai(model, key, system, user, base_url)
    raise ValueError(f"Nhà cung cấp không hỗ trợ: {provider}")


def list_models(provider, key, base_url=None):
    """Trả (ok, [model...] | thông_báo_lỗi)."""
    try:
        if provider == "gemini":
            base = (base_url or "https://generativelanguage.googleapis.com").rstrip("/")
            r = requests.get(f"{base}/v1beta/models?pageSize=200", timeout=30,
                             headers={"x-goog-api-key": key}); r.raise_for_status()
            out = [m.get("name", "").split("/", 1)[-1] for m in r.json().get("models", [])
                   if "generateContent" in (m.get("supportedGenerationMethods") or [])]
            return True, sorted(set(x for x in out if x))
        if provider == "anthropic":
            base = (base_url or "https://api.anthropic.com").rstrip("/")
            r = requests.get(f"{base}/v1/models?limit=100", timeout=30,
                             headers={"x-api-key": key, "anthropic-version": "2023-06-01"}); r.raise_for_status()
            return True, [m.get("id") for m in r.json().get("data", []) if m.get("id")]
        if provider == "openai_compat" and not (base_url or "").strip():
            return False, "Cần điền địa chỉ máy chủ trước khi lấy danh sách mô hình."
        base = (base_url or "https://api.openai.com/v1").rstrip("/")
        r = requests.get(f"{base}/models", timeout=30, headers={"Authorization": f"Bearer {key}"}); r.raise_for_status()
        return True, sorted(m.get("id") for m in r.json().get("data", []) if m.get("id"))
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else "?"
        return False, f"HTTP {code}: {_hint(code, provider)}".strip()
    except Exception as e:
        return False, str(e)[:200]


def test_connection(provider, model, key, base_url=None):
    try:
        out = call_llm(provider, model, key, "Trả lời đúng một từ.", "Trả lời: OK", base_url)
        return True, (out or "").strip()[:60] or "OK"
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else "?"
        return False, f"HTTP {code}: {_hint(code, provider)}"
    except Exception as e:
        return False, str(e)[:200]


# ---- JSON: vá khi bị cắt cụt ----
def balance_json(s):
    i = s.find("{")
    if i != -1:
        s = s[i:]
    out, stack, in_str, esc = [], [], False, False
    for ch in s:
        if in_str:
            out.append(ch)
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
            continue
        if ch == '"': in_str = True; out.append(ch)
        elif ch in "{[": stack.append(ch); out.append(ch)
        elif ch in "}]":
            if stack: stack.pop()
            out.append(ch)
        else: out.append(ch)
    res = "".join(out)
    if in_str: res += '"'
    res = res.rstrip()
    while res and res[-1] in ",:": res = res[:-1].rstrip()
    for ch in reversed(stack): res += "}" if ch == "{" else "]"
    return res


def extract_json(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE).strip()
    for cand in (text,):
        try: return json.loads(cand)
        except Exception: pass
    a, b = text.find("{"), text.rfind("}")
    if a != -1 and b > a:
        try: return json.loads(text[a:b + 1])
        except Exception: pass
    try: return json.loads(balance_json(text))
    except Exception: pass
    # cắt lùi về phần tử hoàn chỉnh gần nhất rồi vá lại (vd bị cắt giữa tên khoá)
    cut = text
    for _ in range(200):
        k = cut.rfind("}", 0, len(cut) - 1)
        if k <= 0:
            break
        cut = cut[:k + 1]
        try: return json.loads(balance_json(cut))
        except Exception: continue
    return None


def ask_json(provider, model, key, user, base_url=None, system=SYSTEM_PROMPT):
    """Gọi LLM + parse JSON. Trả {ok, data|error, truncated}."""
    try:
        raw = call_llm(provider, model, key, system, user, base_url)
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else "?"
        return {"ok": False, "error": f"HTTP {code}: {_hint(code, provider)}"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}
    data = extract_json(raw)
    if not data:
        return {"ok": False, "error": "AI trả về không phải JSON hợp lệ.", "raw": raw[:4000]}
    return {"ok": True, "data": data, "truncated": not raw.strip().rstrip("`").rstrip().endswith("}")}


PREFERRED_HINTS = ["sonnet", "gemini-2.5-flash", "flash-latest", "gpt-4.1", "gpt-4o", "flash"]


def pick_default(models):
    """Chọn sẵn model phổ biến trong danh sách thật (người dùng vẫn đổi được)."""
    for h in PREFERRED_HINTS:
        for m in models:
            if h in m.lower() and "embed" not in m.lower() and "image" not in m.lower():
                return m
    return models[0] if models else None

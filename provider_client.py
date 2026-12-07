"""Explicit owner-operated text inference. No automatic fallback or paid calls."""
import argparse
import json
import urllib.request
import urllib.error
import sys
import vault

# Public documented endpoints only. Never forward credentials on redirects.
ENDPOINTS = {
    "gemini":"https://generativelanguage.googleapis.com/v1beta/openai",
    "openrouter":"https://openrouter.ai/api/v1",
    "nvidia":"https://integrate.api.nvidia.com/v1",
    "kilo":"https://ai-gateway.kilo.ai/api/v1",
    "opentyphoon":"https://api.opentyphoon.ai/v1",
    "requesty":"https://router.requesty.ai/v1",
    "sea-lion":"https://api.sea-lion.ai/v1",
    "aihubmix":"https://aihubmix.com/v1",
    "ollama":"https://ollama.com/v1",
    "pollinations":"https://gen.pollinations.ai/v1",
    "agnes":"https://apihub.agnes-ai.com/v1",
    "cohere":"https://api.cohere.ai/compatibility/v1",
    "mistral":"https://api.mistral.ai/openai/v1",
    "aionlabs":"https://api.aionlabs.ai/v1",
    "routeway":"https://api.routeway.ai/v1",
}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def endpoint(slug, account=None):
    if slug=="cloudflare":
        import re
        if not isinstance(account,str) or not re.fullmatch(r"[a-fA-F0-9]{32}",account):
            raise ValueError("Cloudflare account ID required")
        return "https://api.cloudflare.com/client/v4/accounts/"+account+"/ai/v1"
    if slug=="kiwi":
        if account!="llm.kiwi":
            raise ValueError("confirm the Kiwi service with --account llm.kiwi")
        return "https://api.llm.kiwi/v1"
    if slug not in ENDPOINTS:
        raise ValueError("provider endpoint requires verification")
    return ENDPOINTS[slug]

def chat(conn, slug, model, prompt, account=None, transport=None):
    url=endpoint(slug,account)+"/chat/completions"
    if not isinstance(model,str) or not 1<=len(model)<=200 or not isinstance(prompt,str) or not 1<=len(prompt)<=8000:
        raise ValueError("invalid model or prompt")
    key=vault.get(conn,"provider-"+slug)
    if slug=="kiwi" and (not key or not key.startswith("sk_kiwi_")):
        raise ValueError("credential does not match documented LLM.kiwi key format")
    if not key:
        raise ValueError("provider credential not configured")
    req=urllib.request.Request(url,data=json.dumps({"model":model,"messages":[{"role":"user","content":prompt}],"max_tokens":128,"stream":False}).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    send=transport or urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open
    try:
        with send(req,timeout=30) as response:
            body=response.read(1048577)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("provider HTTP "+str(exc.code)) from None
    except (urllib.error.URLError,TimeoutError,OSError):
        raise RuntimeError("provider transport failure") from None
    if len(body)>1048576:
        raise RuntimeError("response exceeds limit")
    try:
        data=json.loads(body)
        result=data["choices"][0]["message"]["content"]
        if not isinstance(result,str):
            raise ValueError()
        return result
    except (KeyError,IndexError,TypeError,ValueError):
        raise RuntimeError("unsupported provider response") from None

def main():
    import server
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("provider")
    p.add_argument("model")
    p.add_argument("--account")
    p.add_argument("--allow-external-call",action="store_true",required=True)
    args=p.parse_args()
    prompt=sys.stdin.read(8001)
    server.init()
    c=server.connect()
    try:
        print(chat(c,args.provider,args.model,prompt,args.account))
    finally:
        c.close()

if __name__=="__main__":
    main()

"""Owner-operated Slack publisher; credentials and destination stay on the host."""
import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error
from provider_client import NoRedirect

def publish(token, channel, message, transport=None):
    if not isinstance(token,str) or not token.startswith("xoxb-"):
        raise ValueError("Slack bot token required")
    if not isinstance(channel,str) or not re.fullmatch(r"[CG][A-Z0-9]{8,}",channel):
        raise ValueError("Slack channel ID required")
    if not isinstance(message,str) or not 1<=len(message)<=3000:
        raise ValueError("invalid message")
    body=json.dumps({"channel":channel,"text":message,"unfurl_links":False,"unfurl_media":False,"mrkdwn":False}).encode()
    req=urllib.request.Request("https://slack.com/api/chat.postMessage",data=body,headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},method="POST")
    send=transport or urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open
    try:
        with send(req,timeout=20) as response:
            raw=response.read(65537)
    except (urllib.error.URLError,TimeoutError,OSError):
        raise RuntimeError("Slack transport failure; delivery may be unknown") from None
    if len(raw)>65536:
        raise RuntimeError("Slack response too large")
    try:
        result=json.loads(raw)
        if result.get("ok") is not True:
            raise RuntimeError("Slack rejected message")
        return {"channel":result["channel"],"ts":result["ts"]}
    except (ValueError,KeyError,TypeError,AttributeError):
        raise RuntimeError("invalid Slack response") from None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--send",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(publish(os.environ.get("MOTES_SLACK_BOT_TOKEN"),os.environ.get("MOTES_SLACK_CHANNEL"),sys.stdin.read(3001))))

if __name__=="__main__":
    main()

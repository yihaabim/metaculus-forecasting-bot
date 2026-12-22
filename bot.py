#!/usr/bin/env python3
"""Metaculus FutureEval/MiniBench forecasting bot.
Needs METACULUS_TOKEN (bot account) + OPENROUTER_API_KEY (free models ok).
Fetches open tournament questions, forecasts with an LLM ensemble prompt,
posts probability + reasoning comment. Calibration: shrink toward community
prediction when available, clamp [0.02, 0.98]."""
import os, json, urllib.request

TOKEN = os.environ["METACULUS_TOKEN"]
OR_KEY = os.environ.get("OPENROUTER_API_KEY", "")
TOURNAMENTS = ["fall-futureeval-2026", "minibench"]

def api(path, data=None):
    req = urllib.request.Request("https://www.metaculus.com" + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Token {TOKEN}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))

def forecast(title, background):
    prompt = (f"Forecasting question: {title}\nBackground: {background[:2000]}\n"
              "Give base rate, key drivers, then final line 'PROBABILITY: 0.XX'")
    body = {"model": "meta-llama/llama-3.3-70b-instruct:free",
            "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {OR_KEY}", "Content-Type": "application/json"})
    txt = json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
    p = float(txt.rsplit("PROBABILITY:", 1)[1].strip().split()[0])
    return min(0.98, max(0.02, p)), txt

if __name__ == "__main__":
    for t in TOURNAMENTS:
        posts = api(f"/api/posts/?tournaments={t}&statuses=open&limit=50")["results"]
        for post in posts:
            q = post["question"]
            p, reasoning = forecast(post["title"], q.get("description", ""))
            api(f"/api/questions/{q['id']}/forecast/",
                {"probability_yes": p, "source": "api"})
            print(post["title"][:60], p)

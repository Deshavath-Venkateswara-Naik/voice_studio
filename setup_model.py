"""Terminal set-up for the OmniVoice model: confirm its licence, then download it.

setup.sh runs this inside the api container. Safe to re-run.
"""
import os
import sys
import time

import httpx

REPO = "k2-fsa/OmniVoice"


def model(client: httpx.Client) -> dict:
    models = client.get("/models").raise_for_status().json()["models"]
    return next(m for m in models if m["repo_id"] == REPO)


def confirm_licences(client: httpx.Client) -> None:
    entry = model(client)
    if entry.get("license_dependencies_complete") is False:
        sys.exit("VoiceStudio could not list every licence this model needs. Try again.")
    for repo in [REPO, *(d["repo_id"] for d in entry.get("license_dependencies") or [])]:
        details = client.get(f"/models/licenses/details/{repo}").raise_for_status().json()
        info, state = details["info"], details["acceptance"]
        if state["accepted"] or not state["required"]:
            continue
        print(f"\nModel:    {repo}\nLicence:  {info['license']}\nCategory: {info['license_category']}"
              f"\nNotes:    {info['notes']}\nTerms:    {info['evidence_url'] or info['source_url']}\n")
        print("By typing yes you confirm that you have read the terms and have the rights they\n"
              "require for your use: non-commercial use only, or a separate licence from the\n"
              "rights holder.")
        try:
            answer = input("Do you accept? (yes/no): ")
        except EOFError:
            answer = ""
        if answer.strip().lower() != "yes":
            sys.exit("\nLicence not accepted. Nothing was downloaded.")
        client.post("/models/licenses/accept", json={
            "repo_id": repo, "fingerprint": state["fingerprint"], "accepted": True}).raise_for_status()
        print("Licence accepted.")


def download(client: httpx.Client) -> None:
    if model(client)["installed"]:
        print("Model is already downloaded.")
        return
    r = client.post("/models/install", json={"repo_id": REPO, "target": "local"})
    if r.is_error:
        sys.exit(f"Download did not start: {r.text[:300]}")
    print("Downloading the model (about 3.3 GB)...", flush=True)
    start = time.monotonic()
    while True:
        time.sleep(5)
        jobs = client.get("/models/install/status").raise_for_status().json()["jobs"]
        job = next((j for j in jobs if j["repo_id"] == REPO), None)
        if job and job["state"] == "failed":
            sys.exit(f"\nDownload failed: {job.get('error') or job}\nWait a few minutes, then run ./setup.sh again.")
        if job is None:
            if model(client)["installed"]:
                print("\nModel downloaded.")
                return
            sys.exit("\nDownload stopped before it finished. Run ./setup.sh again.")
        print(f"\r  still downloading, {time.monotonic() - start:.0f} s", end="", flush=True)


if __name__ == "__main__":
    with httpx.Client(base_url=os.environ["VOICESTUDIO_URL"], timeout=60,
                      headers={"Authorization": f"Bearer {os.environ['OMNIVOICE_API_KEY']}"}) as c:
        try:
            confirm_licences(c)
            download(c)
        except httpx.HTTPError as e:
            sys.exit(f"\nVoiceStudio request failed: {e}")

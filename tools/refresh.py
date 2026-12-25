#!/usr/bin/env python3
"""Regenerate the public profile with anonymous, exact GitHub repository GETs."""
import json
import re
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from drawing import materialize

ROOT=Path(__file__).resolve().parents[1]
OWNER="DjKamma420"
OWNER_ID=320271127
SLUG=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,31}\Z")
SAFE_LANGUAGES={"JavaScript","Java","Python","TypeScript","Shell","HTML","CSS","Go","Rust","C","C++","C#","Kotlin","Lua","Swift","PHP","PowerShell","Dart","Ruby","Vue","Svelte","Assembly","TeX","Jupyter Notebook","R","Elixir","Haskell","Zig","Nix","SCSS","GLSL","Go Template"}
MAX_BYTES=131072


class RepositoryOmitted(ValueError):
    """Confirmed unavailable or no longer a matching public original repository."""


class RefreshUnavailable(RuntimeError):
    """Verification could not finish; no generated output was changed."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*_args):
        return None


def read_approval(path):
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,list) or len(data)>8:
        raise ValueError("The catalogue must contain at most eight explicit approvals.")
    names=set();ids=set()
    for c in data:
        if not isinstance(c,dict) or set(c)!={"id","name","caption","drawing"}:raise ValueError("Invalid catalogue fields.")
        if type(c["id"]) is not int or c["id"]<1 or c["id"] in ids:raise ValueError("Invalid/duplicate repository ID.")
        if not isinstance(c["name"],str) or not SLUG.fullmatch(c["name"]) or c["name"].casefold() in names:raise ValueError("Invalid/duplicate approved name.")
        if not isinstance(c["caption"],str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9 ,.'+&()/-]{0,47}",c["caption"]):raise ValueError("Caption must be short, public-safe plain text.")
        if c["drawing"] not in ("cube","grid"):raise ValueError("Unknown drawing.")
        ids.add(c["id"]);names.add(c["name"].casefold())
    return data


def fetch(approved):
    # Anonymous by design: no user token, credential files, cookies or authenticated routes.
    url=f"https://api.github.com/repos/{OWNER}/{approved['name']}"
    q=Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"crimson-higanbana-profile","X-GitHub-Api-Version":"2022-11-28"})
    try:
        with build_opener(NoRedirect()).open(q,timeout=12) as res:
            if res.status!=200 or res.geturl()!=url:raise ValueError("Unexpected response.")
            payload=res.read(MAX_BYTES+1)
            if len(payload)>MAX_BYTES:raise ValueError("Oversized metadata.")
            return json.loads(payload)
    except HTTPError as exc:
        # Anonymous definitive "gone/not found" and relocation: never follow.
        if exc.code in (301,302,303,307,308,404,410):
            raise RepositoryOmitted("Repository unavailable or renamed.") from None
        raise


def validated(c,d):
    full=f"{OWNER}/{c['name']}"
    if not isinstance(d,dict):raise ValueError("Invalid metadata.")
    if d.get("private") is True or d.get("visibility") in ("private","internal") or any(d.get(k) is True for k in ("archived","disabled","fork")):
        raise RepositoryOmitted("Not an active, original public repository.")
    if d.get("private") is not False or d.get("visibility")!="public" or any(d.get(k) is not False for k in ("archived","disabled","fork")):
        raise ValueError("Status not verifiable.")
    if type(d.get("id")) is not int or any(not isinstance(d.get(k),str) for k in ("name","full_name","html_url")):
        raise ValueError("Identity fields not verifiable.")
    if d["id"]!=c["id"] or d["name"]!=c["name"] or d["full_name"]!=full or d["html_url"]!="https://github.com/"+full:
        raise RepositoryOmitted("Repository identity changed.")
    o=d.get("owner")
    if not isinstance(o,dict) or not isinstance(o.get("login"),str) or type(o.get("id")) is not int:raise ValueError("Owner not verifiable.")
    if o["login"]!=OWNER or o["id"]!=OWNER_ID:raise RepositoryOmitted("Owner changed.")
    n=d.get("stargazers_count")
    if type(n) is not int or not 0<=n<=100_000_000:raise ValueError("Invalid star counter.")
    language=d.get("language");lang=language if isinstance(language,str) and language in SAFE_LANGUAGES else None
    t=d.get("pushed_at")
    if not isinstance(t,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",t):raise ValueError("Missing or invalid push timestamp.")
    dt=datetime.strptime(t,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if dt.year<2007 or dt>datetime.now(timezone.utc):raise ValueError("Impossible push timestamp.")
    return {**c,"stars":n,"language":lang,"pushed":dt}


def refresh(base=ROOT,reader=fetch):
    rows=[];skipped=0
    for c in read_approval(base/"projects.json"):
        try:rows.append(validated(c,reader(c)))
        except RepositoryOmitted:
            skipped+=1
        except (URLError,OSError,HTTPException,TimeoutError,KeyError,ValueError,TypeError,RecursionError):
            # A temporary outage, rate limit or incomplete schema is not a zero.
            # Do not publish a partial snapshot or a fresh date without a completed check.
            raise RefreshUnavailable("Could not verify every approved entry; no output refreshed.") from None
    # Match the allowlist order; never infer permission from popularity, freshness or search.
    materialize(rows,base)
    return rows,skipped


if __name__=="__main__":
    try:rows,skipped=refresh()
    except RefreshUnavailable as exc:
        print(f"::error::{exc}")
        raise SystemExit(1) from None
    print(f"Rendered {len(rows)} public project records; {skipped} omitted. No stale records reused.")
    if skipped: print("::warning::One or more records could not be verified and have been omitted.")

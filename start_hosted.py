"""Render entry point. OAuth secrets are supplied by deployment environment only."""
import os,sys,json
from pathlib import Path
names=["GYM_GOOGLE_CLIENT_ID","GYM_GOOGLE_CLIENT_SECRET","GYM_GOOGLE_COOKIE_SECRET"]
values=[os.getenv(k) for k in names]
if all(values):
    p=Path(".streamlit/secrets.toml")
    p.parent.mkdir(exist_ok=True)
    entries={"redirect_uri":os.getenv("GYM_GOOGLE_REDIRECT_URI","https://ai-gym-coach-9nt4.onrender.com/oauth2callback"),"cookie_secret":values[2],"client_id":values[0],"client_secret":values[1],"server_metadata_url":"https://accounts.google.com/.well-known/openid-configuration"}
    p.write_text("[auth]\n"+"\n".join(f"{k} = {json.dumps(v)}" for k,v in entries.items())+"\n",encoding="utf-8")
    os.chmod(p,0o600)
if all(values):
    from services.auth.oauth_compat import install
    install()
from streamlit.web.cli import main
sys.argv=["streamlit","run","main.py","--server.address=0.0.0.0","--server.port="+os.environ.get("PORT","10000"),"--server.headless=true"]
main()


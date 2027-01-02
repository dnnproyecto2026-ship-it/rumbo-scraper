"""Runs a scraper module pointed at the scraper base: python en_la_nueva.py modulo args...
On the Mac the base is the NEW project (the NUEVA_* keys of the repo's .env); on the server the env already points at it."""
import os, runpy, sys
from pathlib import Path
from dotenv import dotenv_values
R = Path(os.environ.get("RUMBO_R") or Path.home() / "rumbo-scraper")
env = dotenv_values(R / ".env")
if env.get("NUEVA_SUPABASE_URL"):
    os.environ["SUPABASE_URL"] = env["NUEVA_SUPABASE_URL"]
    os.environ["SUPABASE_SECRET_KEY"] = env["NUEVA_SUPABASE_SECRET_KEY"]
    os.environ["SUPABASE_SERVICE_ROLE_KEY"] = env["NUEVA_SUPABASE_SECRET_KEY"]
sys.path.insert(0, str(R))
os.chdir(R)
modulo = sys.argv[1]; sys.argv = [modulo] + sys.argv[2:]
runpy.run_module(modulo, run_name="__main__")

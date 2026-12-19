import os,secrets,uvicorn
from app.main import create_app
from app.core.auth import issue_family_token
from app.infrastructure.db.orm import Family,Supermarket
s=secrets.token_hex(32)
api=create_app("sqlite://",s,initialize_schema=True)
with api.state.sessions.begin() as db:
    f=Family(name="Synthetic QA"); db.add_all([f,Supermarket(name="QA",parser_key="synthetic")]); db.flush()
    token=issue_family_token(s,f.id)
with open(os.environ["QA_TOKEN_FILE"],"x") as out: out.write(token)
uvicorn.run(api,host="127.0.0.1",port=18742,access_log=False)

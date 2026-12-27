import asyncio,hashlib,secrets,time,json
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter,Request,Response,HTTPException,Depends
from pydantic import BaseModel,Field
from ..core.config import settings
from ..core.db import transaction
from ..schemas.profile import Profile

router=APIRouter(prefix="/api")
hasher=PasswordHasher()
def random_id():
    return secrets.token_urlsafe(32)

def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()

async def identify(key,table):
    if key:
        async with transaction(False) as db:
            row=await db.one(f"SELECT uid FROM {table} WHERE digest=:h AND expires>:t",h=digest(key),t=int(time.time()))
            if row:
                return row["uid"]
    raise HTTPException(401,"Sign in required")

async def user(request:Request):
    auth=request.headers.get("authorization","")
    if auth.lower().startswith("bearer "):
        return await identify(auth[7:],"mcp_tokens")
    return await identify(request.cookies.get("twiggy"),"sessions")

async def save(db,uid,p):
    data=p.model_dump()
    address={k:data.pop(k) for k in ("address","city","lat","lng")}
    for table,value in [("profiles",data),("addresses",address)]:
        await db.run(f"INSERT INTO {table} VALUES(:u,:d) ON CONFLICT(uid) DO UPDATE SET data=excluded.data",u=uid,d=json.dumps(value))

async def profile(db,uid):
    row=await db.one("""SELECT p.data AS profile,a.data AS address,u.email FROM users u
        JOIN profiles p ON u.id=p.uid JOIN addresses a ON a.uid=u.id WHERE u.id=:u""",u=uid)
    return dict(**json.loads(row["profile"]),**json.loads(row["address"]),email=row["email"])

async def provision(db,p,email=None,password=None):
    uid=random_id()
    if not await db.one("INSERT INTO users VALUES(:u,:e,:p) ON CONFLICT(email) DO NOTHING RETURNING id",u=uid,e=email or uid[:12]+"@demo.invalid",p=password):
        raise HTTPException(409,"Email already registered")
    await db.run("INSERT INTO carts(uid) VALUES(:u)",u=uid)
    await save(db,uid,p)
    return uid

async def issue(db,uid,table="mcp_tokens",ttl=86400):
    key=random_id()
    await db.run(f"INSERT INTO {table} VALUES(:h,:u,:t)",h=digest(key),u=uid,t=int(time.time())+ttl)
    return key

async def session(db,uid,response):
    ttl=604800
    response.set_cookie("twiggy",await issue(db,uid,"sessions",ttl),httponly=True,secure=settings.environment=="production",samesite="lax",max_age=ttl)
    return await profile(db,uid)

class Credentials(BaseModel):
    email: str=Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",max_length=254)
    password: str=Field(min_length=8,max_length=128)
    name: str=Field("Guest",min_length=1,max_length=60)

@router.post("/signup")
async def signup(c:Credentials,response:Response):
    if c.email.lower().endswith("@demo.invalid"):
        raise HTTPException(422,"Reserved demo email domain")
    password=await asyncio.to_thread(hasher.hash,c.password)
    async with transaction() as db:
        return await session(db,await provision(db,Profile(name=c.name),c.email.lower(),password),response)

@router.post("/login")
async def login(c:Credentials,response:Response):
    async with transaction(False) as db:
        row=await db.one("SELECT * FROM users WHERE email=:e",e=c.email.lower())
    try:
        if row and row["password"] and await asyncio.to_thread(hasher.verify,row["password"],c.password):
            async with transaction() as db:
                return await session(db,row["id"],response)
    except VerificationError:
        pass
    raise HTTPException(401,"Invalid email or password")

@router.post("/logout")
async def logout(request:Request,response:Response):
    async with transaction() as db:
        await db.run("DELETE FROM sessions WHERE digest=:h",h=digest(request.cookies.get("twiggy","")))
    response.delete_cookie("twiggy")
    return {"ok":True}

@router.post("/demo")
async def demo(response:Response):
    async with transaction() as db:
        return await session(db,await provision(db,Profile()),response)

@router.post("/eval/token")
async def evaluator(p:Profile):
    async with transaction() as db:
        return {"token":await issue(db,await provision(db,p))}

@router.get("/profile")
async def me(uid=Depends(user)):
    async with transaction(False) as db:
        return await profile(db,uid)

@router.put("/profile")
async def update(p:Profile,uid=Depends(user)):
    async with transaction() as db:
        await db.lock(uid)
        old=await profile(db,uid)
        if any(old[k]!=v for k,v in p.model_dump().items() if k!="favourites"):
            await db.run("UPDATE carts SET version=version+1 WHERE uid=:u",u=uid)
        await save(db,uid,p)
        return await profile(db,uid)

@router.post("/tokens")
async def token(uid=Depends(user)):
    async with transaction() as db:
        return {"token":await issue(db,uid)}

@router.delete("/tokens")
async def revoke(uid=Depends(user)):
    async with transaction() as db:
        await db.run("DELETE FROM mcp_tokens WHERE uid=:u",u=uid)
    return {"ok":True}


class ChangeEmail(BaseModel):
    email: str=Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",max_length=254)
    password: str=Field(min_length=8,max_length=128)

@router.put("/profile/email")
async def change_email(data:ChangeEmail,request:Request):
    uid=await identify(request.cookies.get("twiggy"),"sessions")
    async with transaction(False) as db:
        row=await db.one("SELECT password FROM users WHERE id=:u",u=uid)
    if not row["password"] or data.email.lower().endswith("@demo.invalid"):
        raise HTTPException(403,"Use a registered account and a non-demo email")
    try:
        await asyncio.to_thread(hasher.verify,row["password"],data.password)
    except VerificationError:
        raise HTTPException(403,"Incorrect password")
    async with transaction() as db:
        await db.lock(uid)
        email=data.email.lower()
        if await db.one("SELECT id FROM users WHERE email=:e AND id<>:u",e=email,u=uid):
            raise HTTPException(409,"Email already registered")
        await db.run("UPDATE users SET email=:e WHERE id=:u",e=email,u=uid)
        await db.run("DELETE FROM sessions WHERE uid=:u AND digest<>:h",u=uid,h=digest(request.cookies["twiggy"]))
        await db.run("DELETE FROM mcp_tokens WHERE uid=:u",u=uid)
        return await profile(db,uid)

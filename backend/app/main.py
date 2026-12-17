from contextlib import asynccontextmanager
import os
from fastapi import FastAPI
from sqlalchemy.orm.exc import StaleDataError
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .services.workers import BusyError
from fastapi.middleware.cors import CORSMiddleware
from .database import ensure_dev_schema
from .api import router

@asynccontextmanager
async def lifespan(app):
    ensure_dev_schema()
    yield

app = FastAPI(title='HireGuard', version='0.7.0', lifespan=lifespan)
allowed_origins = [origin.strip() for origin in os.getenv('HIREGUARD_ALLOWED_ORIGINS', 'http://localhost:3000').split(',') if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_methods=['GET', 'POST', 'DELETE'], allow_headers=['Content-Type'])

@app.middleware('http')
async def local_privacy(request, call_next):
    origin = request.headers.get('origin')
    if (request.method in {'POST','DELETE'} and origin and
            origin not in allowed_origins and origin != str(request.base_url).rstrip('/')):
        return JSONResponse({'detail':'Use the local HireGuard workspace.'},status_code=403)
    if request.method=='POST':
        upload = request.headers.get('content-type','').lower().startswith('multipart/')
        size = request.headers.get('content-length')
        if not size or not size.isdecimal() or len(size)>10 or request.headers.get('transfer-encoding'):
            return JSONResponse({'detail':'Send a request with a known size.'},status_code=411)
        if int(size) > (11 if upload else 5)*1024*1024:
            return JSONResponse({'detail':'Request exceeds the local size limit.'},status_code=413)
    response = await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['X-Content-Type-Options']='nosniff'
    return response


hosts = ['localhost', '127.0.0.1', 'testserver']
if os.getenv('HIREGUARD_DOCKER_PROXY') == '1':
    hosts.append('backend')
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    # Never echo submitted values in validation responses.
    return JSONResponse(status_code=422,content={'detail':'Check the submitted fields, types and lengths.'})


@app.exception_handler(BusyError)
async def overloaded(request, exc):
    return JSONResponse(status_code=503,content={'detail':'Analysis is busy. Retry in a few seconds.'},
                        headers={'Retry-After':'3'})



@app.exception_handler(StaleDataError)
async def outdated_record(request, exc):
    return JSONResponse(status_code=409, content={'detail':'This case changed. Reload before retrying.'})

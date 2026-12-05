from fastapi import FastAPI

from app import config # noqa: F401
from app.routes import health, me, widgets, delivery, submissions, testhooks, dashboard

app = FastAPI(title="Widget & Lead-Capture Platform")

app.include_router(health.router)   
app.include_router(me.router)
app.include_router(widgets.router)
app.include_router(delivery.router)
app.include_router(submissions.router)
app.include_router(testhooks.router)
app.include_router(dashboard.router)